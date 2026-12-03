--[[
	묵영보 — 결정 포즈 (ModuleScript, 클라이언트 전용)
	위치: ReplicatedStorage > MukYeongBo > Pose

	대쉬 중의 돌진 자세와 도착 뒤의 결정 자세를 캐릭터 관절(Motor6D)에 직접 건다.
	애니메이션 에셋 없이 동작하고, R6 / R15 를 모두 지원한다(관절이 잇는 파츠 이름으로 찾는다).

	동작 방식 (공식 문서의 Motor6D.Transform 설명을 따른다)
	  - Transform 은 애니메이션이 관절을 움직일 때 쓰는 내부 CFrame 이고, 직접 넣을 때는 RunService.PreSimulation 에서 넣는다.
	    Animator 는 매 프레임 PreAnimation 뒤 ~ PreSimulation 앞에 이 값을 덮어쓰므로,
	    PreSimulation 에서 다시 넣은 값이 그 프레임의 최종 자세가 된다.
	  - 그래서 매 프레임 '애니메이션이 넣은 값'과 '포즈 값'을 세기(weight)만큼 섞어 넣는다. 풀 때는 세기를 부드럽게 0으로 내린다.
	  - Transform 은 복제되지 않는다. 각 클라이언트가 자기 화면에서만 건다(이펙트와 같다).

	자세는 '부모 파츠 기준 회전'으로 적는다(캐릭터 기준: +X 오른쪽, +Y 위, -Z 앞).
	  rx > 0 : 아래로 늘어진 팔다리가 앞으로 올라간다 / 몸통은 뒤로 젖혀진다
	  rz > 0 : 아래로 늘어진 팔다리가 오른쪽(+X)으로 벌어진다
	관절마다 C0 의 방향이 달라서(R6 는 관절 축이 돌아가 있다) Transform = C0회전⁻¹ × 원하는 회전 × C0회전 으로 바꿔 넣는다.
	전제: Part1.CFrame = Part0.CFrame × C0 × Transform × C1⁻¹. 이 식은 공식 문서에 적혀 있지 않아 엔진에서 확인이 필요하다.
	자세가 이상하게 보이면 Config.Pose.Enabled = false 로 끄면 된다.

	Motor6D 가 없는 캐릭터(새 아바타 관절 방식)는 조용히 건너뛴다.
]]

local RunService = game:GetService("RunService")

local Config = require(script.Parent.Config)

local Pose = {}

-- 관절이 움직이는 파츠(Part1) 이름 → 자세 칸
local SLOT_BY_PART: { [string]: string } = {
	LowerTorso = "Root", -- R15
	Torso = "Root", -- R6
	Head = "Head",
	RightUpperArm = "RightArm",
	["Right Arm"] = "RightArm",
	LeftUpperArm = "LeftArm",
	["Left Arm"] = "LeftArm",
	RightUpperLeg = "RightLeg",
	["Right Leg"] = "RightLeg",
	LeftUpperLeg = "LeftLeg",
	["Left Leg"] = "LeftLeg",
}

type SlotPose = { rx: number, rz: number?, drop: number? }

-- 각도는 라디안, drop 은 스터드(몸을 낮추는 양).
-- 다리 각도는 '숙인 몸통 기준'이다: 실제 다리 각도 = 몸통 기울기 + 다리 각도.
local POSES: { [string]: { [string]: SlotPose } } = {
	-- 돌진: 몸을 깊이 숙이고 두 팔을 뒤로 뻗는다
	Dash = {
		Root = { rx = -0.45, drop = 0.25 },
		Head = { rx = 0.35 },
		RightArm = { rx = -1.15, rz = 0.25 },
		LeftArm = { rx = -1.15, rz = -0.25 },
		RightLeg = { rx = 1.1 },
		LeftLeg = { rx = -0.25 },
	},
	-- 결정: 낮게 내디딘 자세. 왼팔은 앞으로, 오른팔은 뒤·바깥으로 뻗는다(베고 지나간 뒤)
	Land = {
		Root = { rx = -0.32, drop = 0.45 },
		Head = { rx = 0.28 },
		RightArm = { rx = -1.0, rz = 0.75 },
		LeftArm = { rx = 0.75, rz = -0.15 },
		RightLeg = { rx = -0.35 },
		LeftLeg = { rx = 1.1 },
	},
}

type Joint = { motor: Motor6D, slot: string, target: CFrame, original: CFrame, last: CFrame? }
type State = {
	character: Model,
	humanoid: Humanoid,
	owner: any,
	joints: { Joint },
	fadeStart: number?,
	fadeDuration: number,
	cancelArmed: boolean,
}

local states: { [Model]: State } = {}
local connection: RBXScriptConnection? = nil

local function targetFor(motor: Motor6D, pose: SlotPose): CFrame
	local strength = math.clamp(tonumber(Config.Pose.Strength) or 1, 0, 1.5)
	local wanted = CFrame.new(0, -(pose.drop or 0) * strength, 0)
		* CFrame.Angles(pose.rx * strength, 0, 0)
		* CFrame.Angles(0, 0, (pose.rz or 0) * strength)
	local c0 = motor.C0.Rotation
	return c0:Inverse() * wanted * c0
end

local function clear(state: State)
	for _, joint in state.joints do
		local motor = joint.motor
		-- 애니메이션이 덮어쓰지 않는 관절이면 우리가 넣은 값이 남아 있으므로 원래 값으로 되돌린다
		if motor.Parent and joint.last and motor.Transform == joint.last then
			motor.Transform = joint.original
		end
	end
	if states[state.character] == state then
		states[state.character] = nil
	end
end

local function update()
	for character, state in states do
		local humanoid = state.humanoid
		if not character.Parent or not humanoid.Parent or humanoid.Health <= 0 then
			clear(state)
			continue
		end
		if state.cancelArmed and not state.fadeStart and Config.Pose.CancelOnMove and humanoid.MoveDirection.Magnitude > 0.1 then
			state.fadeStart = os.clock()
			state.fadeDuration = math.max(0.05, Config.Pose.BlendOut)
		end
		local weight = 1
		if state.fadeStart then
			local x = (os.clock() - state.fadeStart) / state.fadeDuration
			if x >= 1 then
				clear(state)
				continue
			end
			weight = 1 - x * x * (3 - 2 * x)
		end
		for _, joint in state.joints do
			local motor = joint.motor
			if motor.Parent then
				local current = motor.Transform
				-- 지난 프레임에 우리가 넣은 값 그대로라면 애니메이션이 이 관절을 움직이지 않는 것이다
				local base = if joint.last and current == joint.last then joint.original else current
				local value = base:Lerp(joint.target, weight)
				motor.Transform = value
				joint.last = value
			end
		end
	end
	if next(states) == nil and connection then
		connection:Disconnect()
		connection = nil
	end
end

-- 캐릭터에 자세를 건다. name = "Dash" | "Land". owner 는 자세의 주인(대쉬 세션)이다.
function Pose.Set(character: Model, name: string, owner: any)
	local pose = POSES[name]
	if not Config.Pose.Enabled or not pose or not RunService:IsClient() then
		return
	end
	local state = states[character]
	if not state then
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if not humanoid then
			return
		end
		local joints: { Joint } = {}
		for _, descendant in character:GetDescendants() do
			if descendant:IsA("Motor6D") and descendant.Part1 then
				local slot = SLOT_BY_PART[descendant.Part1.Name]
				if slot then
					table.insert(joints, {
						motor = descendant,
						slot = slot,
						target = CFrame.identity,
						original = descendant.Transform,
						last = nil,
					})
				end
			end
		end
		if #joints == 0 then
			return -- Motor6D 가 없는 캐릭터: 자세 없이 진행한다
		end
		state = {
			character = character,
			humanoid = humanoid,
			owner = owner,
			joints = joints,
			fadeStart = nil,
			fadeDuration = 0.1,
			cancelArmed = false,
		}
		states[character] = state
	end
	state.owner = owner
	state.fadeStart = nil
	state.cancelArmed = false
	for _, joint in state.joints do
		local slotPose = pose[joint.slot]
		joint.target = if slotPose then targetFor(joint.motor, slotPose) else CFrame.identity
	end
	if not connection then
		connection = RunService.PreSimulation:Connect(update)
	end
end

-- 이제부터 이동 입력이 들어오면 자세를 바로 풀어도 된다(본체가 등장한 뒤에 부른다)
function Pose.ArmCancel(character: Model, owner: any)
	local state = states[character]
	if state and state.owner == owner then
		state.cancelArmed = true
	end
end

-- 자세를 푼다. owner 가 주인일 때만 듣는다. fadeSeconds 가 0 이하면 즉시, 아니면 그 시간 동안 부드럽게 푼다.
function Pose.Release(character: Model, owner: any, fadeSeconds: number)
	local state = states[character]
	if not state or state.owner ~= owner then
		return
	end
	if fadeSeconds <= 0 then
		clear(state)
	elseif not state.fadeStart then
		state.fadeStart = os.clock()
		state.fadeDuration = math.max(0.03, fadeSeconds)
	end
end

-- 자세가 걸려 있는 캐릭터 수(디버그/테스트용)
function Pose.GetCount(): number
	local count = 0
	for _ in states do
		count += 1
	end
	return count
end

return Pose
