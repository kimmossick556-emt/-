--[[
	묵영보 — 서버 (Script)
	위치: ServerScriptService > MukYeongBoServer

	하는 일
	  1) RemoteEvent(ReplicatedStorage.MukYeongBo.DashRemote)를 만든다.
	  2) 클라이언트의 대쉬 요청을 받아 쿨다운을 판정한다(쿨다운의 최종 권한은 서버).
	  3) 통과하면 도착점을 서버에서 다시 계산해 모든 클라이언트에 재생 신호를 보낸다.
	       remote:FireAllClients("Play", 대쉬한 플레이어, 시작 위치, 끝 위치)
	     대쉬한 본인은 입력 즉시 이미 재생했으므로 자기 신호는 무시한다.

	게임 판정(피해, 무적 등)은 건드리지 않는다. 이동 자체는 클라이언트(캐릭터의 네트워크 소유자)가 수행한다.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local folder = ReplicatedStorage:WaitForChild("MukYeongBo")
local Config = require(folder:WaitForChild("Config"))
local DashSolver = require(folder:WaitForChild("DashSolver"))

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

local lastDash: { [Player]: number } = {}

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

	-- 쿨다운(서버 판정). 지연으로 조금 일찍 도착한 정상 입력은 CooldownGrace만큼 봐준다
	local now = os.clock()
	local cooldown = Config.Dash.Cooldown
	local last = lastDash[player]
	if last and now - last < cooldown - Config.Dash.CooldownGrace then
		remote:FireClient(player, "Reject", cooldown - (now - last))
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
end)

Players.PlayerRemoving:Connect(function(player)
	lastDash[player] = nil
end)
