--[[
	묵영보 — 대쉬 방향/도착점 계산 (ModuleScript)
	위치: ReplicatedStorage > MukYeongBo > DashSolver

	클라이언트(즉시 재생용 예측)와 서버(다른 플레이어에게 보낼 값)가 같은 계산을 쓴다.
	벽 앞에서는 레이캐스트로 도착점을 당기고, 땅 위에서는 경사·계단을 따라간다.
]]

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Config = require(script.Parent.Config)

local DashSolver = {}

DashSolver.FX_FOLDER_NAME = "MukYeongBoFX"

local DOWN = Vector3.new(0, -1, 0)

-- 캐릭터들과 이펙트 폴더를 무시하는 레이캐스트 설정
function DashSolver.BuildRaycastParams(): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = true
	params.RespectCanCollide = true
	local ignore: { Instance } = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character then
			table.insert(ignore, character)
		end
	end
	local fxFolder = Workspace:FindFirstChild(DashSolver.FX_FOLDER_NAME)
	if fxFolder then
		table.insert(ignore, fxFolder)
	end
	params.FilterDescendantsInstances = ignore
	return params
end

-- 수평 단위 벡터로 만든다. 길이가 거의 0이면 nil
function DashSolver.FlattenDirection(vector: Vector3): Vector3?
	local flat = Vector3.new(vector.X, 0, vector.Z)
	if flat.Magnitude < 1e-3 then
		return nil
	end
	return flat.Unit
end

-- 루트 파트 중심에서 발바닥까지의 높이 (R6 / R15 자동 대응)
function DashSolver.GetGroundOffset(humanoid: Humanoid, root: BasePart): number
	if humanoid.RigType == Enum.HumanoidRigType.R15 then
		return root.Size.Y * 0.5 + humanoid.HipHeight
	end
	-- R6: 다리 길이 2스터드, HipHeight는 보통 0
	return root.Size.Y * 0.5 + 2 + humanoid.HipHeight
end

-- 대쉬 방향(수평 단위 벡터)
function DashSolver.GetDirection(humanoid: Humanoid, root: BasePart, camera: Camera?): Vector3
	local mode = Config.Dash.DirectionMode
	local facing = DashSolver.FlattenDirection(root.CFrame.LookVector)
	local direction: Vector3? = nil
	if mode == "Camera" and camera then
		direction = DashSolver.FlattenDirection(camera.CFrame.LookVector)
	elseif mode == "Facing" then
		direction = facing
	else
		direction = DashSolver.FlattenDirection(humanoid.MoveDirection)
	end
	return direction or facing or Vector3.new(0, 0, -1)
end

--[[
	도착점을 구한다.
	  startPos     : 루트 파트 위치
	  direction    : 수평 단위 벡터
	  groundOffset : 루트 파트 중심에서 발바닥까지 높이
	돌려주는 값: 도착 위치(루트 파트 기준), 시작할 때 땅에 서 있었는지
]]
function DashSolver.Solve(startPos: Vector3, direction: Vector3, groundOffset: number, params: RaycastParams?): (Vector3, boolean)
	local cfg = Config.Dash
	local rayParams = params or DashSolver.BuildRaycastParams()
	local distance = math.max(0, cfg.Distance)
	local margin = math.max(0, cfg.WallMargin)

	local groundHit = Workspace:Raycast(startPos, DOWN * (groundOffset + cfg.GroundSnapTolerance), rayParams)
	local grounded = groundHit ~= nil
	local hipOffset = if groundHit then startPos.Y - groundHit.Position.Y else groundOffset

	local steps = math.max(1, math.ceil(distance / math.max(0.5, cfg.StepLength)))
	local stepLength = distance / steps
	-- 벽 검사 높이(루트 파트 기준): 허리, 머리, 그리고 땅에 서 있을 때는 '넘을 수 있는 높이 바로 위'
	-- 마지막 것은 허리보다 낮은 울타리·턱을 잡아낸다
	local heights = { 0, cfg.HeadCheckHeight }
	local lowHeight = cfg.StepUpHeight + 0.2 - hipOffset
	if grounded and lowHeight < -0.3 then
		table.insert(heights, lowHeight)
	end
	local position = startPos

	for _ = 1, steps do
		-- 전방 벽 검사(허리 높이 + 머리 높이). 올라갈 수 있는 경사면은 벽으로 치지 않는다
		local nearest: number? = nil
		for _, height in heights do
			local hit = Workspace:Raycast(position + Vector3.new(0, height, 0), direction * (stepLength + margin), rayParams)
			if hit and hit.Normal.Y < cfg.WalkableNormalY then
				if not nearest or hit.Distance < nearest then
					nearest = hit.Distance
				end
			end
		end

		local advance = stepLength
		local blocked = false
		if nearest and nearest - margin < stepLength then
			advance = math.max(0, nearest - margin)
			blocked = true
		end

		local nextPosition = position + direction * advance
		if grounded and advance > 0 then
			-- 지면 따라가기: 조금 위에서 아래로 쏴서 바닥 높이를 찾는다. 낭떠러지면 높이를 유지한다
			local probe = nextPosition + Vector3.new(0, cfg.StepUpHeight, 0)
			local floorHit = Workspace:Raycast(probe, DOWN * (cfg.StepUpHeight + hipOffset + cfg.StepDownHeight), rayParams)
			if floorHit then
				local rise = floorHit.Position.Y - (position.Y - hipOffset)
				if rise > cfg.StepUpHeight then
					-- 한 번에 올라설 수 없는 턱: 실제 캐릭터도 여기서 막히므로 더 나아가지 않는다
					break
				end
				if floorHit.Normal.Y >= cfg.WalkableNormalY then
					nextPosition = Vector3.new(nextPosition.X, floorHit.Position.Y + hipOffset, nextPosition.Z)
				end
			end
		end

		position = nextPosition
		if blocked then
			break
		end
	end

	return position, grounded
end

return DashSolver
