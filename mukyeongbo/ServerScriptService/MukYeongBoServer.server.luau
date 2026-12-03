--[[
	묵영보 — 서버 (Script)
	위치: ServerScriptService > MukYeongBoServer

	하는 일
	  1) RemoteEvent(ReplicatedStorage.MukYeongBo.DashRemote)를 만든다.
	  2) 클라이언트의 대쉬 요청을 받아 쿨다운을 판정한다(쿨다운의 최종 권한은 서버).
	  3) 통과하면 도착점을 서버에서 다시 계산해 모든 클라이언트에 재생 신호를 보낸다.
	       remote:FireAllClients("Play", 대쉬한 플레이어, 시작 위치, 끝 위치)
	     대쉬한 본인은 입력 즉시 이미 재생했으므로 자기 신호는 무시한다.
	  4) 신호만 보내고 실제로는 움직이지 않는 일이 반복되면 잠시 대쉬를 막는다(Config.Dash.AbuseCheck).

	게임 판정(피해, 무적 등)은 건드리지 않는다. 이동 자체는 클라이언트(캐릭터의 네트워크 소유자)가 수행한다.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local folder = ReplicatedStorage:WaitForChild("MukYeongBo")
local Config = require(folder:WaitForChild("Config"))
local DashSolver = require(folder:WaitForChild("DashSolver"))
local StepClock = require(folder:WaitForChild("StepClock"))

local REMOTE_NAME = "DashRemote"

local remote: RemoteEvent
local existing = folder:FindFirstChild(REMOTE_NAME)
if existing and existing:IsA("RemoteEvent") then
	remote = existing
else
	remote = Instance.new("RemoteEvent")
	remote.Name = REMOTE_NAME
	remote.Parent = folder
end

local REJECT_INTERVAL = 0.25 -- 거절 응답은 플레이어당 이 간격으로만 보낸다(연타로 응답을 쏟아내게 하지 못하도록)
local ABUSE_MIN_EXPECTED = 6 -- 예상 이동 거리가 이보다 짧으면(벽 앞 등) 악용 판정을 하지 않는다
local ABUSE_CHECK_DELAY = 0.35 -- 이동이 끝난 뒤 위치 동기화를 기다리는 여유(초)

local lastDash: { [Player]: number } = {}
local lastReject: { [Player]: number } = {}
local strikes: { [Player]: number } = {}
local lockedUntil: { [Player]: number } = {}

local function reject(player: Player, now: number, remaining: number)
	local last = lastReject[player]
	if last and now - last < REJECT_INTERVAL then
		return
	end
	lastReject[player] = now
	remote:FireClient(player, "Reject", remaining)
end

-- 대쉬가 끝났을 시점에 실제로 움직였는지 확인한다
local function scheduleAbuseCheck(player: Player, character: Model, root: BasePart, from: Vector3, expected: number)
	local cfg = Config.Dash
	if not cfg.AbuseCheck or expected < ABUSE_MIN_EXPECTED then
		return
	end
	local delaySeconds = StepClock.BuildTimeline().moveDuration / StepClock.GetTimeScale() + ABUSE_CHECK_DELAY
	task.delay(delaySeconds, function()
		if player.Parent == nil or player.Character ~= character or not root.Parent then
			return -- 나갔거나 죽어서 캐릭터가 바뀜: 판정하지 않는다
		end
		local delta = root.Position - from
		local moved = Vector3.new(delta.X, 0, delta.Z).Magnitude
		if moved >= expected * cfg.AbuseMinMoveRatio then
			strikes[player] = nil
			return
		end
		local count = (strikes[player] or 0) + 1
		if count >= math.max(1, cfg.AbuseStrikes) then
			strikes[player] = nil
			lockedUntil[player] = os.clock() + cfg.AbuseLockout
		else
			strikes[player] = count
		end
	end)
end

-- 클라이언트가 보낸 값은 믿지 않는다: 타입·NaN·터무니없는 크기를 걸러낸다
local function isSaneVector(value: any): boolean
	if typeof(value) ~= "Vector3" then
		return false
	end
	if value.X ~= value.X or value.Y ~= value.Y or value.Z ~= value.Z then
		return false -- NaN
	end
	return math.abs(value.X) < 1e6 and math.abs(value.Y) < 1e6 and math.abs(value.Z) < 1e6
end

remote.OnServerEvent:Connect(function(player: Player, startPos: any, direction: any)
	if not Config.Dash.EnableBuiltInDash then
		return
	end
	if not isSaneVector(startPos) or not isSaneVector(direction) then
		return
	end

	local character = player.Character
	if not character then
		return
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root or not root:IsA("BasePart") or humanoid.Health <= 0 then
		return
	end
	if humanoid.Sit or humanoid.PlatformStand or root.Anchored then
		return -- 클라이언트와 같은 조건: 앉아 있거나 묶여 있으면 대쉬하지 않는다
	end

	local now = os.clock()

	-- 악용으로 잠긴 상태
	local locked = lockedUntil[player]
	if locked then
		if now < locked then
			reject(player, now, locked - now)
			return
		end
		lockedUntil[player] = nil
	end

	-- 쿨다운(서버 판정). 지연으로 조금 일찍 도착한 정상 입력은 CooldownGrace만큼 봐준다
	local cooldown = Config.Dash.Cooldown
	local last = lastDash[player]
	if last and now - last < cooldown - Config.Dash.CooldownGrace then
		reject(player, now, cooldown - (now - last))
		return
	end

	local flat = DashSolver.FlattenDirection(direction)
	if not flat then
		return
	end

	-- 시작 위치가 서버가 아는 위치와 너무 다르면 서버 위치를 쓴다
	local origin: Vector3 = startPos
	if (origin - root.Position).Magnitude > Config.Dash.ServerStartTolerance then
		origin = root.Position
	end

	lastDash[player] = now
	local endPos = DashSolver.Solve(origin, flat, DashSolver.GetGroundOffset(humanoid, root))
	remote:FireAllClients("Play", player, origin, endPos)

	local travel = endPos - origin
	scheduleAbuseCheck(player, character, root, root.Position, Vector3.new(travel.X, 0, travel.Z).Magnitude)
end)

Players.PlayerRemoving:Connect(function(player)
	lastDash[player] = nil
	lastReject[player] = nil
	strikes[player] = nil
	lockedUntil[player] = nil
end)
