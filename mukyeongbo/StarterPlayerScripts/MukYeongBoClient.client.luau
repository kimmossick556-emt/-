--[[
	묵영보 — 클라이언트 (LocalScript)
	위치: StarterPlayer > StarterPlayerScripts > MukYeongBoClient

	하는 일
	  1) 입력(키 / 모바일 버튼 / 게임패드)을 받아 내 대쉬를 즉시 시작한다:
	       도착점 예측 → 서버에 요청 → 이펙트 재생 → 실제 이동
	  2) 서버가 보낸 다른 플레이어의 대쉬 신호를 받아 이펙트를 재생한다.

	캐릭터의 실제 이동은 매 프레임 부드럽게 처리한다(끊기는 것은 이펙트뿐).
]]

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local folder = ReplicatedStorage:WaitForChild("MukYeongBo")
local Config = require(folder:WaitForChild("Config"))
local DashSolver = require(folder:WaitForChild("DashSolver"))
local DashVFX = require(folder:WaitForChild("DashVFX"))
local remote = folder:WaitForChild("DashRemote") :: RemoteEvent

local ACTION_NAME = "MukYeongBoDash"

local player = Players.LocalPlayer
local cooldownUntil = 0
local dashing = false
local moveToken = 0

DashVFX.Preload()

------------------------------------------------------------------------------
-- 실제 이동 (부드럽게, 물리 기반이라 벽을 뚫지 않는다)
------------------------------------------------------------------------------
-- hold: 도착 뒤 제자리에 붙잡아 두는 시간(초). 히트스톱 동안 숨겨진 몸이 걸어 나가지 않게 한다
local function runMovement(character: Model, humanoid: Humanoid, root: BasePart, startPos: Vector3, endPos: Vector3, grounded: boolean, duration: number, hold: number)
	moveToken += 1
	local token = moveToken

	local delta = endPos - startPos
	local flat = Vector3.new(delta.X, 0, delta.Z)
	local distance = flat.Magnitude
	if distance < 0.5 then
		-- 벽에 바짝 붙어 있음: 제자리에서 연출만 한다
		task.delay(duration + hold, function()
			if moveToken == token then
				dashing = false
			end
		end)
		return
	end
	local direction = flat.Unit

	local attachment = Instance.new("Attachment")
	attachment.Name = "MukYeongBoDashAttachment"
	attachment.Parent = root

	local velocity = Instance.new("LinearVelocity")
	velocity.Name = "MukYeongBoDashVelocity"
	velocity.Attachment0 = attachment
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.ForceLimitsEnabled = false
	-- 공중에서는 높이를 유지한 채 직선으로(경공), 땅에서는 수평 속도만 잡아 경사·계단을 따라간다
	local hover = (not grounded) and Config.Dash.AirHover
	if hover then
		velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Vector
	else
		velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
		velocity.PrimaryTangentAxis = Vector3.xAxis
		velocity.SecondaryTangentAxis = Vector3.zAxis
	end

	-- 위치 곡선 1-(1-x)^p : 처음에 빠르고 끝에서 멈춘다
	local power = math.max(1, Config.Dash.EaseOutPower)
	local function targetDistance(seconds: number): number
		return distance * (1 - (1 - math.clamp(seconds / duration, 0, 1)) ^ power)
	end
	local maxSpeed = distance / duration * power * 2

	-- '다음 프레임 끝에 있어야 할 거리 - 지금까지 명령한 거리'로 속도를 정한다.
	-- 곡선의 순간 기울기를 그대로 쓰면 프레임마다 조금씩 더 나가 도착점을 지나치기 때문이다.
	-- (실제 위치가 아니라 명령한 거리를 기준으로 하므로, 벽에 막혔다고 속도가 치솟지 않는다)
	local commanded = 0
	local currentSpeed = 0
	local function setSpeed(speed: number)
		currentSpeed = math.clamp(speed, 0, maxSpeed)
		if hover then
			velocity.VectorVelocity = direction * currentSpeed
		else
			velocity.PlaneVelocity = Vector2.new(direction.X * currentSpeed, direction.Z * currentSpeed)
		end
	end
	local firstFrame = 1 / 60
	setSpeed(targetDistance(firstFrame) / firstFrame)
	velocity.Parent = root

	local elapsed = 0
	local holding = false
	local lockedRotation = false
	local connection: RBXScriptConnection? = nil
	local function finish()
		if connection then
			connection:Disconnect()
			connection = nil
		end
		if lockedRotation and humanoid.Parent then
			humanoid.AutoRotate = true
		end
		velocity:Destroy()
		attachment:Destroy()
		if root.Parent and humanoid.Health > 0 then
			-- 남은 수평 속도를 지워 도착점에서 미끄러지지 않게 한다
			local current = root.AssemblyLinearVelocity
			root.AssemblyLinearVelocity = Vector3.new(0, current.Y, 0)
		end
		if moveToken == token then
			dashing = false
		end
	end

	connection = RunService.Heartbeat:Connect(function(dt)
		elapsed += dt
		commanded += currentSpeed * dt
		if elapsed >= duration + hold or humanoid.Health <= 0 or not root.Parent or not character.Parent then
			finish()
			return
		end
		if elapsed >= duration then
			-- 히트스톱: 속도를 0으로 묶어 제자리에 세워 둔다(공중 대쉬면 그 높이에 떠 있다)
			if not holding then
				holding = true
				setSpeed(0)
				if humanoid.AutoRotate then
					humanoid.AutoRotate = false -- 반전 컷과 본체의 방향이 어긋나지 않게 잠깐 회전도 막는다
					lockedRotation = true
				end
			end
			return
		end
		local nextFrame = math.clamp(dt, 1 / 240, 1 / 15)
		setSpeed((targetDistance(elapsed + nextFrame) - commanded) / nextFrame)
	end)
end

------------------------------------------------------------------------------
-- 내 대쉬
------------------------------------------------------------------------------
local function tryDash()
	if not Config.Dash.EnableBuiltInDash or dashing then
		return
	end
	local now = os.clock()
	if now < cooldownUntil then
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
		return -- 앉아 있거나 묶여 있을 때는 대쉬하지 않는다
	end

	local direction = DashSolver.GetDirection(humanoid, root, Workspace.CurrentCamera)
	local startPos = root.Position
	local endPos, grounded = DashSolver.Solve(startPos, direction, DashSolver.GetGroundOffset(humanoid, root))

	dashing = true
	cooldownUntil = now + Config.Dash.Cooldown

	-- 서버에 알리고(쿨다운 판정 + 다른 플레이어에게 전달), 기다리지 않고 바로 재생한다
	remote:FireServer(startPos, direction)

	-- 이펙트에서 오류가 나도 이동과 '대쉬 중' 상태가 꼬이지 않게 따로 감싼다
	local played, playError = pcall(DashVFX.Play, character, startPos, endPos, { isLocal = true, direction = direction })
	if not played then
		warn("[MukYeongBo] 이펙트 재생 실패:", playError)
		pcall(DashVFX.Cancel, character)
	end

	local moved, moveError = pcall(runMovement, character, humanoid, root, startPos, endPos, grounded, DashVFX.GetMoveDuration(), DashVFX.GetHoldDuration())
	if not moved then
		warn("[MukYeongBo] 이동 처리 실패:", moveError)
		dashing = false
	end
end

------------------------------------------------------------------------------
-- 서버 신호
------------------------------------------------------------------------------
remote.OnClientEvent:Connect(function(kind: any, a: any, b: any, c: any)
	if kind == "Play" then
		-- a = 대쉬한 플레이어, b = 시작 위치, c = 끝 위치
		if a == player then
			return -- 내 대쉬는 입력 즉시 이미 재생했다
		end
		if typeof(a) ~= "Instance" or not a:IsA("Player") then
			return
		end
		if typeof(b) ~= "Vector3" or typeof(c) ~= "Vector3" then
			return
		end
		local character = a.Character
		if character then
			local played, playError = pcall(DashVFX.Play, character, b, c, { isLocal = false })
			if not played then
				warn("[MukYeongBo] 이펙트 재생 실패:", playError)
				pcall(DashVFX.Cancel, character)
			end
		end
	elseif kind == "Reject" then
		-- 서버가 쿨다운으로 거절: 내 쿨다운 시계를 서버에 맞춘다
		local remaining = tonumber(a) or 0
		cooldownUntil = math.max(cooldownUntil, os.clock() + math.clamp(remaining, 0, 60))
	end
end)

player.CharacterAdded:Connect(function()
	-- 리스폰: 이전 캐릭터의 이동 처리를 무효로 하고 상태를 초기화한다
	moveToken += 1
	dashing = false
end)

-- 외형이 다 불러와지면 잔상 틀을 미리 만들어 첫 대쉬의 끊김을 줄인다
player.CharacterAppearanceLoaded:Connect(function(character)
	task.defer(function()
		if player.Character == character then
			DashVFX.Prewarm(character)
		end
	end)
end)

------------------------------------------------------------------------------
-- 입력 (키보드 / 게임패드 / 모바일 버튼)
------------------------------------------------------------------------------
if Config.Dash.EnableBuiltInDash then
	local function onAction(_actionName: string, inputState: Enum.UserInputState, _inputObject: InputObject)
		if inputState == Enum.UserInputState.Begin then
			tryDash()
		end
		return Enum.ContextActionResult.Sink
	end

	local inputs = {}
	if Config.Input.Key then
		table.insert(inputs, Config.Input.Key)
	end
	if Config.Input.GamepadKey then
		table.insert(inputs, Config.Input.GamepadKey)
	end

	-- 세 번째 인자가 true면 터치 기기에서 화면 버튼이 자동으로 생긴다
	ContextActionService:BindAction(ACTION_NAME, onAction, Config.Input.MobileButton == true, table.unpack(inputs))
	if Config.Input.MobileButton then
		ContextActionService:SetTitle(ACTION_NAME, Config.Input.MobileButtonTitle or "")
		if Config.Input.MobileButtonPosition then
			ContextActionService:SetPosition(ACTION_NAME, Config.Input.MobileButtonPosition)
		end
	end
end
