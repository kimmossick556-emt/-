--[[
	묵영보 — 캐릭터 외형 숨김/복원 (ModuleScript)
	위치: ReplicatedStorage > MukYeongBo > Appearance

	- 보이는 요소(파츠, 얼굴 데칼, 액세서리, 들고 있는 도구, 이름표)를 숨기고 원래 값을 저장한다.
	- 원래 투명했던 파츠(예: HumanoidRootPart)는 저장도 변경도 하지 않으므로 그대로 유지된다.
	- 숨김은 각 클라이언트에서만 일어난다(서버 값은 건드리지 않는다).
	- 연속 대쉬: 이미 숨겨진 상태에서 다시 Hide가 오면 저장값은 그대로 두고 '주인(owner)'만 바꾼다.
	  이전 대쉬가 뒤늦게 Restore를 불러도 주인이 아니므로 무시된다.
	- 숨기는 도중 추가된 것(장비 착용)은 같이 숨기고, 캐릭터에서 빠져나가는 것(도구 해제)은 즉시 원래대로 돌린다.
	- 캐릭터가 사라지거나 MaxHideSeconds가 지나면 강제로 복원한다.
]]

local Config = require(script.Parent.Config)

local Appearance = {}

type Entry = { prop: string, original: any, hidden: any }
type State = {
	owner: any,
	serial: number,
	saved: { [Instance]: Entry },
	connections: { RBXScriptConnection },
	humanoid: Humanoid?,
	displayType: Enum.HumanoidDisplayDistanceType?,
}

local states: { [Model]: State } = {}

local EFFECT_CLASSES = { "ParticleEmitter", "Beam", "Trail", "Fire", "Smoke", "Sparkles", "Light", "Highlight" }

-- 이 인스턴스를 숨길 때 바꿀 속성과 숨김 값
local function classify(instance: Instance): (string?, any)
	if instance:IsA("BasePart") then
		return "Transparency", 1
	elseif instance:IsA("Decal") then -- Texture 포함
		return "Transparency", 1
	elseif instance:IsA("BillboardGui") or instance:IsA("SurfaceGui") then
		if Config.Appearance.HideNameTags then
			return "Enabled", false
		end
	elseif Config.Appearance.HideAttachedEffects then
		for _, className in EFFECT_CLASSES do
			if instance:IsA(className) then
				return "Enabled", false
			end
		end
	end
	return nil, nil
end

local function hideInstance(state: State, instance: Instance)
	if state.saved[instance] then
		return
	end
	local prop, hiddenValue = classify(instance)
	if not prop then
		return
	end
	local target: any = instance
	local current = target[prop]
	if current == hiddenValue then
		return -- 원래부터 숨겨져 있던 것은 건드리지 않는다
	end
	if prop == "Transparency" and current >= 0.999 then
		return
	end
	state.saved[instance] = { prop = prop, original = current, hidden = hiddenValue }
	target[prop] = hiddenValue
end

local function restoreInstance(state: State, instance: Instance)
	local entry = state.saved[instance]
	if not entry then
		return
	end
	state.saved[instance] = nil
	pcall(function()
		local target: any = instance
		-- 그 사이 다른 스크립트가 값을 바꿨다면(우리 숨김 값이 아니면) 덮어쓰지 않는다
		if target[entry.prop] == entry.hidden then
			target[entry.prop] = entry.original
		end
	end)
end

local function restoreAll(character: Model, state: State)
	states[character] = nil
	for _, connection in state.connections do
		connection:Disconnect()
	end
	table.clear(state.connections)
	local pending = {}
	for instance in state.saved do
		table.insert(pending, instance)
	end
	for _, instance in pending do
		restoreInstance(state, instance)
	end
	local humanoid = state.humanoid
	if humanoid and state.displayType then
		pcall(function()
			if humanoid.DisplayDistanceType == Enum.HumanoidDisplayDistanceType.None then
				humanoid.DisplayDistanceType = state.displayType
			end
		end)
	end
end

local function armWatchdog(character: Model, state: State, maxSeconds: number)
	state.serial += 1
	local serial = state.serial
	task.delay(maxSeconds, function()
		if states[character] == state and state.serial == serial then
			restoreAll(character, state)
		end
	end)
end

-- 캐릭터를 숨긴다. owner는 이 숨김의 주인(대쉬 세션). maxSeconds 뒤에는 무조건 복원된다.
function Appearance.Hide(character: Model, owner: any, maxSeconds: number?)
	local limit = maxSeconds or Config.Appearance.MaxHideSeconds
	local existing = states[character]
	if existing then
		-- 연속 대쉬: 저장값을 다시 읽으면 '숨김 값'을 원본으로 착각하게 되므로 주인만 넘긴다
		existing.owner = owner
		armWatchdog(character, existing, limit)
		return
	end

	local state: State = {
		owner = owner,
		serial = 0,
		saved = {},
		connections = {},
		humanoid = nil,
		displayType = nil,
	}
	states[character] = state

	for _, descendant in character:GetDescendants() do
		hideInstance(state, descendant)
	end

	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid and Config.Appearance.HideNameTags then
		if humanoid.DisplayDistanceType ~= Enum.HumanoidDisplayDistanceType.None then
			state.humanoid = humanoid
			state.displayType = humanoid.DisplayDistanceType
			humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		end
	end

	table.insert(state.connections, character.DescendantAdded:Connect(function(descendant)
		if states[character] == state then
			hideInstance(state, descendant)
		end
	end))
	table.insert(state.connections, character.DescendantRemoving:Connect(function(descendant)
		restoreInstance(state, descendant)
	end))
	table.insert(state.connections, character.AncestryChanged:Connect(function()
		if not character:IsDescendantOf(game) and states[character] == state then
			restoreAll(character, state)
		end
	end))

	armWatchdog(character, state, limit)
end

-- owner가 현재 주인일 때만 복원한다. 복원했으면 true
function Appearance.Restore(character: Model, owner: any): boolean
	local state = states[character]
	if not state or state.owner ~= owner then
		return false
	end
	restoreAll(character, state)
	return true
end

-- 주인과 상관없이 즉시 복원한다(사망·오류 등)
function Appearance.ForceRestore(character: Model)
	local state = states[character]
	if state then
		restoreAll(character, state)
	end
end

function Appearance.IsHidden(character: Model): boolean
	return states[character] ~= nil
end

function Appearance.IsOwner(character: Model, owner: any): boolean
	local state = states[character]
	return state ~= nil and state.owner == owner
end

-- 숨기기 전의 원래 투명도(숨겨진 상태가 아니면 현재 값)
function Appearance.GetOriginalTransparency(character: Model, part: BasePart): number
	local state = states[character]
	if state then
		local entry = state.saved[part]
		if entry and entry.prop == "Transparency" then
			return entry.original
		end
	end
	return part.Transparency
end

return Appearance
