-- HQ 맵 지역별 화면 효과 (ZoneLighting 위에 더해짐)
--  초원·로비: 떠다니는 꽃가루 빛, 햇살(SunRays), 먼 곳 살짝 흐림
--  얼음 보스방: 반짝이는 서리 입자, 차가운 햇살
--  화산 보스방: 위로 솟는 불씨 + 떨어지는 재, 강한 블룸
--  v5.1: 얼음 호수 눈발, 떠 있는 바위 둥실거림, 분기공 연기 기둥, 용암 폭포·웅덩이 불씨
--  v5.2: 세계수 둘레 떠오르는 금빛 빛 입자 + 햇살 강화, 얼음 보스방 폭포 물안개·물보라
--  v5.2 패치(세계수 신성 연출): 옛 네온 막대 빛줄기 대신 부드러운 Beam 빛줄기·빛 웅덩이·빛 먼지, 줄기 후광과 심장 맥동,
--                              하늘 빛기둥, 빛 꽃잎, 바닥 문양 빛 물결·룬 회전 (아래 "세계수 신성 연출" 참고)
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local player = Players.LocalPlayer

local ICE = Vector2.new(-437.611, -486.017)
local VOL = Vector2.new(510.531, -510.531)
local LOBBY = Vector2.new(0, 845)

local function fx(cls, name)
	local e = Lighting:FindFirstChild(name)
	if not e then e = Instance.new(cls); e.Name = name; e.Parent = Lighting end
	return e
end
local rays = fx("SunRaysEffect", "HQ_SunRays")
local dof = fx("DepthOfFieldEffect", "HQ_DOF")
dof.FocusDistance = 70; dof.InFocusRadius = 90; dof.NearIntensity = 0

local anchor = Instance.new("Part")
anchor.Name = "HQ_ZoneFX"; anchor.Anchored = true; anchor.CanCollide = false; anchor.CanQuery = false
anchor.CanTouch = false; anchor.CastShadow = false; anchor.Transparency = 1; anchor.Size = Vector3.new(160, 40, 160)
anchor.Parent = workspace.CurrentCamera

local function emitter(props)
	local e = Instance.new("ParticleEmitter")
	for k, v in props do e[k] = v end
	e.Parent = anchor
	return e
end
local SPARK = "rbxasset://textures/particles/sparkles_main.dds"
local motes = emitter({ Texture = SPARK, Rate = 0, Lifetime = NumberRange.new(6, 10), Speed = NumberRange.new(0.5, 2),
	SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.2, 0.35), NumberSequenceKeypoint.new(1, 0) }),
	Color = ColorSequence.new(Color3.fromRGB(255, 246, 196)), LightEmission = 0.8, Transparency = NumberSequence.new(0.25),
	Acceleration = Vector3.new(0.6, 0.4, 0.3), RotSpeed = NumberRange.new(-30, 30) })
local frost = emitter({ Texture = SPARK, Rate = 0, Lifetime = NumberRange.new(5, 8), Speed = NumberRange.new(0.3, 1.2),
	SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.3, 0.3), NumberSequenceKeypoint.new(1, 0) }),
	Color = ColorSequence.new(Color3.fromRGB(170, 225, 255)), LightEmission = 1, Transparency = NumberSequence.new(0.2) })
local embers = emitter({ Texture = SPARK, Rate = 0, Lifetime = NumberRange.new(3, 6), Speed = NumberRange.new(3, 7),
	EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(25, 25),
	Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) }),
	Color = ColorSequence.new(Color3.fromRGB(255, 170, 70), Color3.fromRGB(255, 70, 20)), LightEmission = 1,
	Acceleration = Vector3.new(1.5, 2, 0.5) })
local snow = emitter({ Texture = SPARK, Rate = 0, Lifetime = NumberRange.new(5, 8), Speed = NumberRange.new(4, 7),
	EmissionDirection = Enum.NormalId.Bottom, SpreadAngle = Vector2.new(20, 20),
	Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.22), NumberSequenceKeypoint.new(1, 0.16) }),
	Color = ColorSequence.new(Color3.fromRGB(240, 248, 255)), LightEmission = 0.3, Transparency = NumberSequence.new(0.1),
	Acceleration = Vector3.new(1.2, -1, 0.6), RotSpeed = NumberRange.new(-60, 60) })
local holyMotes = emitter({ Texture = SPARK, Rate = 0, Lifetime = NumberRange.new(6, 11), Speed = NumberRange.new(0.4, 1.4),
	SpreadAngle = Vector2.new(180, 180), Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.3, 0.42), NumberSequenceKeypoint.new(1, 0) }),
	Color = ColorSequence.new(Color3.fromRGB(255, 240, 175), Color3.fromRGB(255, 250, 225)), LightEmission = 1, Transparency = NumberSequence.new(0.15),
	Acceleration = Vector3.new(0.2, 0.7, 0.1), RotSpeed = NumberRange.new(-40, 40) })
local ash = emitter({ Rate = 0, Lifetime = NumberRange.new(6, 9), Speed = NumberRange.new(1, 3),
	EmissionDirection = Enum.NormalId.Bottom, SpreadAngle = Vector2.new(40, 40),
	Size = NumberSequence.new(0.18), Color = ColorSequence.new(Color3.fromRGB(70, 60, 60)), Transparency = NumberSequence.new(0.3),
	Acceleration = Vector3.new(0.5, -1, 0.3) })

-- 로비 분수 물줄기 (분수 위치는 배치 데이터와 같음: 로비 가운데, 바닥 높이 1)
local fountain = Instance.new("Folder")
fountain.Name = "HQ_FountainFX"
local function waterEmitter(pos, dir, rate, speed, size, life, spread)
	local p = Instance.new("Part")
	p.Anchored = true; p.CanCollide = false; p.CanQuery = false; p.CanTouch = false; p.CastShadow = false
	p.Transparency = 1; p.Size = Vector3.new(0.5, 0.5, 0.5)
	if math.abs(dir.Unit.Y) > 0.99 then
		p.CFrame = CFrame.new(pos)
	else
		p.CFrame = CFrame.lookAt(pos, pos + dir) * CFrame.Angles(-math.pi / 2, 0, 0)
	end
	local e = Instance.new("ParticleEmitter")
	e.Texture = SPARK
	e.Rate = rate; e.Speed = NumberRange.new(speed * 0.85, speed * 1.1); e.Lifetime = NumberRange.new(life * 0.8, life)
	e.SpreadAngle = Vector2.new(spread, spread); e.Acceleration = Vector3.new(0, -workspace.Gravity * 0.12, 0)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size), NumberSequenceKeypoint.new(1, size * 1.8) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1) })
	e.Color = ColorSequence.new(Color3.fromRGB(215, 245, 255)); e.LightEmission = 0.35
	e.EmissionDirection = Enum.NormalId.Top
	e.Parent = p
	p.Parent = fountain
	return e
end
local FC = Vector3.new(LOBBY.X, 1, LOBBY.Y)
local jets = {}
table.insert(jets, waterEmitter(FC + Vector3.new(0, 12.2, 0), Vector3.new(0, 1, 0), 60, 14, 0.45, 1.6, 12))
for i = 0, 3 do
	local a = i * math.pi / 2 + math.pi / 4
	local d = Vector3.new(math.cos(a), 0, math.sin(a))
	table.insert(jets, waterEmitter(FC + d * 2.9 + Vector3.new(0, 3.3, 0), d + Vector3.new(0, 0.25, 0), 35, 9, 0.35, 0.9, 4))
end
table.insert(jets, waterEmitter(FC + Vector3.new(0, 9.4, 0), Vector3.new(0, 1, 0), 25, 3, 0.6, 1.2, 70))
fountain.Parent = workspace

local function sm(e0, e1, x) local t = math.clamp((x - e0) / (e1 - e0), 0, 1) return t * t * (3 - 2 * t) end
local w = { ice = 0, vol = 0, plains = 1, holy = 0 }
RunService.RenderStepped:Connect(function(dt)
	local cam = workspace.CurrentCamera
	if not cam then return end
	local ch = player.Character
	local hrp = ch and ch:FindFirstChild("HumanoidRootPart")
	local pos = hrp and hrp.Position or cam.Focus.Position
	local p2 = Vector2.new(pos.X, pos.Z)
	local k = math.min(dt * 1.5, 1)
	w.ice += (sm(360, 300, (p2 - ICE).Magnitude) - w.ice) * k
	w.vol += (sm(420, 330, (p2 - VOL).Magnitude) - w.vol) * k
	w.plains = math.max(0, 1 - w.ice - w.vol)
	w.holy += (sm(265, 185, p2.Magnitude) - w.holy) * k          -- 세계수 둘레
	anchor.CFrame = CFrame.new(cam.CFrame.Position + Vector3.new(0, 6, 0))
	local nearLobby = (p2 - LOBBY).Magnitude < 260
	for _, e in jets do e.Enabled = nearLobby end
	motes.Rate = 14 * w.plains * (1 - w.holy)
	holyMotes.Rate = 38 * w.holy
	frost.Rate = 40 * w.ice
	snow.Rate = 160 * w.ice
	embers.Rate = 45 * w.vol
	ash.Rate = 30 * w.vol
	rays.Intensity = 0.07 * w.plains + 0.04 * w.ice + 0.02 * w.vol + 0.15 * w.holy
	rays.Spread = 0.55 + 0.2 * w.holy
	dof.FarIntensity = 0.09 * w.plains + 0.05 * w.ice + 0.12 * w.vol
end)

-- ------------------------------------------------------------------ v5.1 배치 오브젝트에 붙는 효과
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local FIRE = "rbxasset://textures/particles/fire_main.dds"
local floaters = {}
local done = setmetatable({}, { __mode = "k" })   -- LOD 폴더가 다시 붙을 때 효과가 겹치거나 기준 위치가 밀리지 않게
local partHooks = {}   -- 부품 이름 → 그 부품이 처음 보였을 때 부를 함수 (세계수 신성 연출이 문양·심장 부품을 받아 감)
local function attachFX(d)
	if done[d] then return end
	done[d] = true
	local n = d.Name
	local hook = partHooks[n]
	if hook then hook(d) end
	if n:sub(1, 14) == "VO2_FloatRock_" then
		-- 같은 바위의 모든 부품이 같이 움직이도록 배치 때 정해 둔 위상을 씀
		local ph = d:GetAttribute("BobPhase") or 0
		table.insert(floaters, { p = d, cf = d.CFrame, ph = ph, amp = 1.8, sp = 0.5 + (ph % 1) * 0.25 })
	elseif n == "IC3_Waterfall_Foam_LOD0" then
		local m = Instance.new("ParticleEmitter")
		m.Texture = SMOKE; m.Rate = 9; m.Lifetime = NumberRange.new(3, 6); m.Speed = NumberRange.new(1.5, 3.5)
		m.EmissionDirection = Enum.NormalId.Top; m.SpreadAngle = Vector2.new(70, 70)
		m.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 4), NumberSequenceKeypoint.new(1, 13) })
		m.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1) })
		m.Color = ColorSequence.new(Color3.fromRGB(215, 235, 255)); m.LightEmission = 0.3
		m.Acceleration = Vector3.new(0.4, 0.6, 0.2); m.Rotation = NumberRange.new(0, 360); m.RotSpeed = NumberRange.new(-15, 15)
		m.Parent = d
		local s2 = Instance.new("ParticleEmitter")
		s2.Texture = SPARK; s2.Rate = 30; s2.Lifetime = NumberRange.new(0.8, 1.6); s2.Speed = NumberRange.new(4, 9)
		s2.EmissionDirection = Enum.NormalId.Top; s2.SpreadAngle = Vector2.new(55, 55); s2.LightEmission = 0.6
		s2.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 0.05) })
		s2.Color = ColorSequence.new(Color3.fromRGB(230, 245, 255)); s2.Acceleration = Vector3.new(0, -24, 0)
		s2.Parent = d
	elseif n == "VO2_Fumarole_Glow_LOD0" then
		local e = Instance.new("ParticleEmitter")
		e.Texture = SMOKE; e.Rate = 7; e.Lifetime = NumberRange.new(5, 8); e.Speed = NumberRange.new(4, 7)
		e.EmissionDirection = Enum.NormalId.Top; e.SpreadAngle = Vector2.new(12, 12)
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 2.5), NumberSequenceKeypoint.new(1, 11) })
		e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.45), NumberSequenceKeypoint.new(1, 1) })
		e.Color = ColorSequence.new(Color3.fromRGB(90, 80, 78), Color3.fromRGB(150, 140, 135))
		e.Acceleration = Vector3.new(1.2, 0.8, 0.5); e.RotSpeed = NumberRange.new(-20, 20); e.Rotation = NumberRange.new(0, 360)
		e.Parent = d
		local f = Instance.new("ParticleEmitter")
		f.Texture = SPARK; f.Rate = 14; f.Lifetime = NumberRange.new(1.2, 2.4); f.Speed = NumberRange.new(5, 9)
		f.EmissionDirection = Enum.NormalId.Top; f.SpreadAngle = Vector2.new(18, 18); f.LightEmission = 1
		f.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(1, 0) })
		f.Color = ColorSequence.new(Color3.fromRGB(255, 190, 90), Color3.fromRGB(255, 80, 20))
		f.Parent = d
	elseif n == "VO2_Lavafall_Lava_LOD0" or n:match("^VO2_LavaPool_%a_Lava_LOD0$") then
		local e = Instance.new("ParticleEmitter")
		e.Texture = SPARK; e.Rate = (n:sub(5, 12) == "Lavafall") and 26 or 10; e.Lifetime = NumberRange.new(1.5, 3)
		e.Speed = NumberRange.new(2, 6); e.EmissionDirection = Enum.NormalId.Top; e.SpreadAngle = Vector2.new(40, 40)
		e.LightEmission = 1; e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) })
		e.Color = ColorSequence.new(Color3.fromRGB(255, 200, 100), Color3.fromRGB(255, 70, 20))
		e.Acceleration = Vector3.new(0.6, 3, 0.3)
		e.Parent = d
		local h = Instance.new("ParticleEmitter")
		h.Texture = FIRE; h.Rate = 4; h.Lifetime = NumberRange.new(1, 2); h.Speed = NumberRange.new(1, 2)
		h.EmissionDirection = Enum.NormalId.Top; h.LightEmission = 0.6
		h.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 3), NumberSequenceKeypoint.new(1, 6) })
		h.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.7), NumberSequenceKeypoint.new(1, 1) })
		h.Color = ColorSequence.new(Color3.fromRGB(255, 120, 40))
		h.Parent = d
	end
end
-- ====================================================================== v5.2 패치: 세계수 신성 연출
--  옛 네온 막대 빛줄기를 없애고, 로블록스에서 부드럽게 그려지는 것들로 다시 만든 '신성한 빛'.
--   1) 빛줄기      : 잎 사이로 해 방향에서 내려오는 Beam 다발 (넓은 빛 덩어리 + 밝은 속심 + 옅은 빛 가닥), 천천히 일렁임
--   2) 빛 웅덩이   : 빛줄기가 닿는 바닥마다 SpotLight(진짜 조명) + 바닥 빛 번짐 + 나뭇잎 사이 햇빛 얼룩
--   3) 빛 먼지     : 빛줄기 속에서만 반짝이며 떠다니는 알갱이
--   4) 줄기        : 줄기를 감싼 후광, 심장 구멍의 빛(숨쉬듯 밝아졌다 어두워짐) + 빛살, 민트빛 결의 맥동
--   5) 하늘        : 수관 전체의 빛 번짐 + 수관 위로 솟는 빛기둥 (멀리서도 세계수가 보이는 표식)
--   6) 성소        : 떠오르는 빛 방울, 윗단 둘레에서 피어오르는 빛, 떨어지는 빛 꽃잎, 수반 물 반짝임·물결 고리
--   7) 바닥 문양   : 룬 고리 두 개가 서로 반대로 천천히 돌고, 나무에서 바깥으로 빛 물결이 번져 나감
--  텍스처는 SetupHQMap 이 WT_HolyLight.glb 의 FXTex_* 에서 찾아 ReplicatedStorage.PetRPG_HQ_FX 속성에 적어 둔 것을 씀
--  (없으면 기본 텍스처와 겹친 Beam 으로 대신 그림). 전부 이 플레이어 화면에만 있는 로컬 효과라 서버 부담 없음.
local HOLY = {
	enabled = true,
	intensity = 1.0,          -- 전체 빛 세기 배율 (너무 밝으면 0.7, 더 강하게는 1.3)
	rotatedBeamTex = false,   -- 빛줄기가 길이 방향으로 부드럽지 않고 가로 띠처럼 보이면 true (90도 돌린 텍스처 사용)
	skyPillar = true,         -- 수관 위 하늘로 솟는 빛기둥
	heartRays = true,         -- 줄기 심장에서 퍼지는 빛살
	petals = true,            -- 떨어지는 빛 꽃잎
	runeSpin = 1.0,           -- 룬 고리 회전 빠르기 배율 (0 = 멈춤)
	sigilDim = 0.0,           -- 바닥 문양 밝기 조절: 너무 밝으면 올리고(~0.5), 더 밝게 하려면 내림(~-0.25). 문양에 더하는 투명도
}
-- 빛줄기가 닿는 자리: { x, z, 바닥 높이(nil = 잔디밭, 지형에서 찾음), 폭, 세기, 등급(1 = 낮은 품질에서도 그림) }
-- (가지·공중섬에 가리지 않고 바닥이 평평한 자리만 골랐음. 문양의 매듭·별 꼭짓점·수반 위에 맞춤)
local HOLY_SHAFTS = {
	{ 0, 45.5, 23.7, 9, 1.0, 1 },          -- 앞 계단 꼭대기 (심장 구멍 앞)
	{ -31.4, 26.4, 23.7, 7, 0.75, 2 },     -- 윗단
	{ -40.4, -7.1, 23.7, 8, 0.8, 1 },
	{ 29.7, 29.7, 23.7, 7, 0.7, 2 },
	{ 3.6, -40.8, 23.7, 7, 0.6, 3 },
	{ 0, 79.2, 13.7, 12, 1.0, 1 },         -- 아랫단: 들어오는 길 위 (별 꼭짓점)
	{ 27.6, 66.5, 15.1, 11, 1.0, 1 },      -- 수반 (남쪽)
	{ -27.6, -66.5, 15.1, 11, 0.85, 2 },   -- 수반 (북쪽)
	{ -25.9, 62.4, 13.7, 10, 0.8, 2 },     -- 문양 매듭
	{ 62.4, 25.9, 13.7, 10, 0.7, 2 },
	{ -62.4, -25.9, 13.7, 10, 0.85, 1 },
	{ 56, 56, 13.7, 11, 0.75, 2 },         -- 별 꼭짓점
	{ -56, 56, 13.7, 11, 0.9, 1 },
	{ -56, -56, 13.7, 11, 0.7, 3 },
	{ -79.2, 0, 13.7, 11, 0.8, 2 },
	{ 79.2, 0, 13.7, 11, 0.6, 3 },
	{ 0, -79.2, 13.7, 11, 0.7, 3 },
	{ -30, 132, nil, 18, 0.9, 1 },         -- 잔디밭 (도착 지점 양옆)
	{ 38, 146, nil, 20, 0.9, 1 },
	{ 118, 96, nil, 18, 0.7, 2 },
	{ -104, 118, nil, 18, 0.7, 3 },
	{ -146, 44, nil, 22, 0.8, 1 },
	{ 150, 30, nil, 22, 0.7, 2 },
	{ 20, -150, nil, 22, 0.75, 2 },
	{ 122, -92, nil, 20, 0.6, 3 },
	{ 6, 186, nil, 24, 0.7, 2 },
}
local SIGIL = {   -- 바닥 문양 부품: r = 나무에서의 거리(빛 물결이 지나가는 순서), spin = 회전(라디안/초)
	WT_HolyLight_SigilUpper_LOD0 = { r = 40, spin = 0 },
	WT_HolyLight_RunesUpper_LOD0 = { r = 43, spin = -0.03 },
	WT_HolyLight_SigilInner_LOD0 = { r = 56, spin = 0 },
	WT_HolyLight_SigilStar_LOD0 = { r = 75, spin = 0 },
	WT_HolyLight_RunesLower_LOD0 = { r = 91, spin = 0.02 },
	WT_HolyLight_SigilOuter_LOD0 = { r = 94, spin = 0 },
}
local holyParts = {}   -- 배치된 부품 (문양·심장·결): 이름 → { p, cf, tr, col }
if HOLY.enabled then
	local function watch(nm)
		partHooks[nm] = function(d) holyParts[nm] = { p = d, cf = d.CFrame, tr = d.Transparency, col = d.Color, ang = 0 } end
	end
	for nm in SIGIL do watch(nm) end
	watch("WT_TreeBase_Heart_LOD0")
	watch("WT_TreeBase_Veins_LOD0")
end

local function buildHoly()
	local ReplicatedStorage = game:GetService("ReplicatedStorage")
	-- 그래픽 품질 단계: 3 = 높음(자동 포함), 2 = 중간, 1 = 낮음·모바일
	local tier = 3
	do
		local ok, q = pcall(function() return UserSettings().GameSettings.SavedQualityLevel.Value end)
		q = ok and q or 0
		if q >= 1 and q <= 3 then tier = 1 elseif q >= 4 and q <= 6 then tier = 2 end
		local UIS = game:GetService("UserInputService")
		if UIS.TouchEnabled and not UIS.KeyboardEnabled then tier = 1 end     -- 휴대폰·태블릿: 겹쳐 그리는 빛을 최소로
	end
	local K = HOLY.intensity

	-- ---------------------------------------------------------------- 텍스처
	local fxStore = ReplicatedStorage:WaitForChild("PetRPG_HQ_FX", 8)
	local function fxTex(name)
		local v = fxStore and fxStore:GetAttribute(name)
		if type(v) == "string" and v ~= "" then return v end
		return ""
	end
	local TEX_SOFT = fxTex(HOLY.rotatedBeamTex and "ShaftSoftR" or "ShaftSoft")
	local TEX_STREAK = fxTex(HOLY.rotatedBeamTex and "ShaftStreakR" or "ShaftStreak")
	local TEX_UPRIGHT = fxTex("ShaftSoftR")   -- 세로로 긴 빛 (입자용: 입자는 그림이 똑바로 서서 그려짐)
	local TEX_GLOW, TEX_SPARK, TEX_PETAL = fxTex("Glow"), fxTex("Spark"), fxTex("Petal")
	local TEX_DAPPLE, TEX_RING = fxTex("Dapple"), fxTex("Ring")
	if TEX_STREAK == "" then TEX_STREAK = TEX_SOFT end
	if TEX_SOFT == "" then
		warn("[HQ 세계수] 이펙트 텍스처를 찾지 못해 기본 모양으로 그립니다 (WT_HolyLight.glb 를 '텍스처 가져오기'를 켜고 넣은 뒤 SetupHQMap 을 다시 실행하세요)")
	end

	local GOLD = Color3.fromRGB(255, 230, 156)
	local PALE = Color3.fromRGB(255, 244, 208)
	local WHITE = Color3.fromRGB(255, 252, 238)
	local MINT = Color3.fromRGB(214, 255, 204)

	-- ---------------------------------------------------------------- 만드는 도구
	local root = Instance.new("Folder")
	root.Name = "HQ_HolyFX"
	local function hostPart(cf, size)
		local p = Instance.new("Part")
		p.Name = "FX"; p.Anchored = true; p.CanCollide = false; p.CanQuery = false; p.CanTouch = false
		p.CastShadow = false; p.Transparency = 1; p.Size = size or Vector3.new(1, 1, 1); p.CFrame = cf
		p.Parent = root
		return p
	end
	local host = hostPart(CFrame.new(0, 0, 0))   -- Beam 양 끝(Attachment)을 다는 곳. 원점이라 Position = 월드 좌표
	local function nseq(...)                      -- nseq(시각, 값, 시각, 값, ...)
		local a = { ... }
		local k = {}
		for i = 1, #a, 2 do table.insert(k, NumberSequenceKeypoint.new(a[i], a[i + 1])) end
		return NumberSequence.new(k)
	end
	local canBright = true
	local function beam(p0, p1, w0, w1, tex, c0, c1, tSeq, bright, segs)
		local a0 = Instance.new("Attachment"); a0.Position = p0; a0.Parent = host
		local a1 = Instance.new("Attachment"); a1.Position = p1; a1.Parent = host
		local b = Instance.new("Beam")
		b.Attachment0 = a0; b.Attachment1 = a1
		b.FaceCamera = true; b.Segments = segs or 6
		b.Width0 = w0; b.Width1 = w1
		b.Color = ColorSequence.new(c0, c1)
		b.Transparency = tSeq
		b.LightEmission = 1; b.LightInfluence = 0
		b.Texture = tex; b.TextureMode = Enum.TextureMode.Stretch; b.TextureLength = 1; b.TextureSpeed = 0
		if canBright then canBright = pcall(function() b.Brightness = bright * K end) end
		b.Parent = host
		return b
	end
	-- 부드러운 빛 띠: alpha = 가장 밝은 곳의 세기(0..1). 텍스처가 없으면 폭이 다른 띠를 겹쳐서 가장자리를 흐림
	local function softBeam(p0, p1, w0, w1, tex, c0, c1, alpha, fadeTop, bright, segs, endK)
		local out = {}
		endK = endK or 0.9      -- 끝(Attachment1 쪽)에 남기는 세기 비율. 0 이면 끝으로 갈수록 사라짐
		if tex ~= "" then
			out[1] = beam(p0, p1, w0, w1, tex, c0, c1, nseq(0, 1, fadeTop, 1 - alpha, 1, 1 - alpha * endK), bright, segs)
		else
			for _, f in { 1, 0.62, 0.3 } do
				table.insert(out, beam(p0, p1, w0 * f, w1 * f, "", c0, c1,
					nseq(0, 1, fadeTop, 1 - alpha * 0.4, 0.82, 1 - alpha * 0.4, 1, 1), bright, segs))
			end
		end
		return out
	end
	local anim = {}       -- 일렁이는 빛: { o = Beam 또는 Light, base = 기준 밝기, sp = 빠르기, ph = 위상, amp = 흔들림 크기 }
	local function sway(list, base, sp, ph, amp)
		for _, o in list do table.insert(anim, { o = o, base = base * K, sp = sp, ph = ph, amp = amp }) end
	end
	local emitters = {}   -- 가까울 때만 켜는 입자
	local prefill = {}    -- 처음부터 떠 있어야 하는 입자 (바닥 빛 번짐 등)
	local function emitter(parent, props, fill)
		local e = Instance.new("ParticleEmitter")
		e.LightEmission = 1; e.LightInfluence = 0
		for k, v in props do
			if k == "Orientation" or k == "Squash" or k == "Brightness" then
				pcall(function() e[k] = v end)     -- 오래된 클라이언트에 없는 속성은 건너뜀
			else
				e[k] = v
			end
		end
		e.Parent = parent
		table.insert(emitters, e)
		if fill then table.insert(prefill, { e, fill }) end
		return e
	end
	local rng = Random.new(5203)

	-- ---------------------------------------------------------------- 1~3) 빛줄기 + 빛 웅덩이 + 빛 먼지
	-- 해 방향: 세계수 구역의 시각(13.5시) 기준. 빛줄기는 아주 먼 한 점(해)을 향해 살짝 모이게 해서 부챗살처럼 보임
	local SUN = Vector3.new(-0.33, 0.91, 0.24).Unit
	pcall(function()
		if math.abs(Lighting.ClockTime - 13.5) < 0.25 then
			local d = Lighting:GetSunDirection()
			if d.Y > 0.6 then SUN = d.Unit end
		end
	end)
	local SRC = SUN * 1500
	local function canopyUnder(x, z)        -- 잎 지붕 아랫면 높이 (줄기 쪽일수록 높은 돔 모양)
		return 150 + 95 * sm(88, 30, math.sqrt(x * x + z * z))
	end
	local terrainOnly = RaycastParams.new()
	terrainOnly.FilterType = Enum.RaycastFilterType.Include
	terrainOnly.FilterDescendantsInstances = { workspace.Terrain }

	local function buildShaft(i, s)
		local x, z, y, wid, k = s[1], s[2], s[3], s[4], s[5]
		local onStone = y ~= nil
		if not y then
			y = 0
			local hit = workspace:Raycast(Vector3.new(x, 80, z), Vector3.new(0, -160, 0), terrainOnly)
			if hit and math.abs(hit.Position.Y) < 12 then y = hit.Position.Y end
		end
		local foot = Vector3.new(x, y, z)
		local dir = (SRC - foot).Unit
		local top = foot
		for _ = 1, 90 do
			top += dir * 3
			if top.Y > canopyUnder(top.X, top.Z) + 16 then break end
		end
		local len = (top - foot).Magnitude
		local bottom = foot - dir * (len * 0.09)      -- 바닥 밑으로 조금 더 내려서 끝이 바닥에 자연스럽게 잘리게
		local ph = i * 7.31
		-- 넓고 옅은 빛 덩어리
		sway(softBeam(top, bottom, wid * 0.72, wid * 1.1, TEX_SOFT, PALE, GOLD, 0.19 * k, 0.14, 1.2, 8), 1.2, 0.11, ph, 0.30)
		-- 밝은 속심 (낮은 품질에서는 주인공 빛줄기에만)
		if tier >= 2 or s[6] == 1 then
			sway(softBeam(top, bottom, wid * 0.36, wid * 0.56, TEX_STREAK, WHITE, PALE, 0.22 * k, 0.18, 1.3, 8), 1.3, 0.16, ph + 3.1, 0.38)
		end
		-- 옅은 빛 가닥 (빛줄기 안에서 서로 다른 깊이에 있어 걸으면 겹침이 달라짐)
		local u = dir:Cross(Vector3.yAxis).Unit
		local v = dir:Cross(u).Unit
		local nThin = (tier >= 3) and ((s[6] == 1) and 3 or 2) or ((tier == 2) and 1 or 0)
		if TEX_SOFT == "" then nThin = 0 end
		for j = 1, nThin do
			local a = rng:NextNumber(0, math.pi * 2)
			local off = (u * math.cos(a) + v * math.sin(a)) * (wid * rng:NextNumber(0.1, 0.3))
			local tw = wid * rng:NextNumber(0.14, 0.26)
			sway(softBeam(top + off * 0.8, bottom + off, tw * 0.7, tw, TEX_SOFT, WHITE, PALE, rng:NextNumber(0.09, 0.15) * k, 0.2, 1.4, 6),
				1.4, 0.22 + 0.05 * j, ph + j * 11.7, 0.5)
		end
		-- 빛 웅덩이: 진짜 조명 (바닥·캐릭터·풀이 실제로 밝아짐)
		if tier >= 2 then
			local lp = hostPart(CFrame.lookAt(foot + dir * 44, foot))
			local sl = Instance.new("SpotLight")
			sl.Face = Enum.NormalId.Front; sl.Range = 60
			sl.Angle = math.clamp(math.deg(math.atan(wid * 0.8 / 44)) * 2, 14, 70)
			sl.Brightness = 2.4 * k * K; sl.Color = Color3.fromRGB(255, 236, 186); sl.Shadows = false
			sl.Parent = lp
			sway({ sl }, 2.4 * k, 0.11, ph, 0.30)
		end
		-- 바닥 빛 번짐 + 나뭇잎 사이 햇빛 얼룩 (바닥에 누운 입자)
		if TEX_GLOW ~= "" then
			local gp = hostPart(CFrame.new(foot + Vector3.new(0, onStone and 0.3 or 0.6, 0)), Vector3.new(0.2, 0.2, 0.2))
			local function flat(tex, size, alpha, rate, life, rot)
				emitter(gp, { Texture = tex, Rate = rate, Lifetime = NumberRange.new(life * 0.85, life), Speed = NumberRange.new(0.01),
					EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(0, 0), Size = NumberSequence.new(size),
					Transparency = nseq(0, 1, 0.25, 1 - alpha, 0.75, 1 - alpha, 1, 1), Color = ColorSequence.new(PALE),
					Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-rot, rot), LockedToPart = true,
					Orientation = Enum.ParticleOrientation.VelocityPerpendicular, Brightness = 1.4 * K }, 1)
			end
			flat(TEX_GLOW, wid * 2.1, 0.42 * k, 0.4, 6, 0)
			if tier >= 2 and TEX_DAPPLE ~= "" and onStone then flat(TEX_DAPPLE, wid * 2.4, 0.3 * k, 0.28, 9, 4) end     -- 햇빛 얼룩은 돌바닥에만
		end
		-- 빛줄기 속 빛 먼지
		if tier >= 2 then
			local dl = len * 0.5
			local dp = hostPart(CFrame.lookAt(foot + dir * (dl * 0.5 + 3), foot + dir * (dl + 6)) * CFrame.Angles(-math.pi / 2, 0, 0),
				Vector3.new(wid * 0.7, dl, wid * 0.7))
			emitter(dp, { Texture = (TEX_SPARK ~= "") and TEX_SPARK or SPARK, Rate = ((tier >= 3) and 0.5 or 0.25) * wid * k,
				Lifetime = NumberRange.new(6, 10), Speed = NumberRange.new(0.15, 0.7),
				EmissionDirection = Enum.NormalId.Bottom, SpreadAngle = Vector2.new(35, 35),
				Size = nseq(0, 0, 0.15, 1.2, 0.4, 0.6, 0.65, 1.3, 1, 0), Transparency = nseq(0, 1, 0.12, 0.1, 0.85, 0.2, 1, 1),
				Color = ColorSequence.new(WHITE, GOLD), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-50, 50),
				Acceleration = Vector3.new(0.12, 0.05, 0.08), Brightness = 2.2 * K })
		end
	end
	for i, s in HOLY_SHAFTS do
		if s[6] <= tier then buildShaft(i, s) end
	end

	-- ---------------------------------------------------------------- 4~5) 줄기 후광 · 심장 · 수관 빛 번짐 · 하늘 빛기둥
	-- 줄기를 감싼 후광: 줄기 뒤에 숨는 가운데는 안 보이고, 줄기 실루엣 바깥으로 빛이 번져 보임
	sway(softBeam(Vector3.new(0, 236, 0), Vector3.new(0, 14, 0), 156, 108, TEX_SOFT, PALE, GOLD, 0.2, 0.3, 1.1, 8), 1.1, 0.07, 1.7, 0.18)
	if tier >= 2 then
		sway(softBeam(Vector3.new(0, 160, 0), Vector3.new(0, 18, 0), 92, 76, TEX_SOFT, WHITE, PALE, 0.16, 0.3, 1.1, 8), 1.1, 0.09, 4.4, 0.2)
	end
	-- 수관 전체가 은은하게 빛남 (멀리서 보면 나무 둘레의 빛 번짐)
	if TEX_GLOW ~= "" then
		sway(softBeam(Vector3.new(0, 450, 0), Vector3.new(0, -10, 0), 460, 460, TEX_GLOW, PALE, GOLD, 0.17, 0.02, 1.0, 4), 1.0, 0.05, 9.2, 0.12)
	end
	-- 수관 위 하늘로 솟는 빛기둥
	if HOLY.skyPillar then
		sway(softBeam(Vector3.new(0, 1200, 0), Vector3.new(0, 236, 0), 250, 110, TEX_SOFT, PALE, GOLD, 0.26, 0.5, 1.1, 8), 1.1, 0.06, 2.3, 0.16)
		sway(softBeam(Vector3.new(0, 1000, 0), Vector3.new(0, 240, 0), 96, 46, TEX_SOFT, WHITE, PALE, 0.34, 0.55, 1.3, 8), 1.3, 0.1, 6.1, 0.22)
	end
	-- 심장 구멍 (순간이동 지점 쪽 = +Z 를 향함)
	local heartPos = Vector3.new(1.68, 44.27, 7.96)
	if holyParts.WT_TreeBase_Heart_LOD0 then heartPos = holyParts.WT_TreeBase_Heart_LOD0.p.Position end
	local hf = heartPos + Vector3.new(0, 0, 6)
	local heartGlow = {}
	if TEX_GLOW ~= "" then
		heartGlow = softBeam(hf + Vector3.new(0, 20, 0), hf - Vector3.new(0, 20, 0), 40, 40, TEX_GLOW, WHITE, PALE, 0.5, 0.02, 1.6, 2)
	end
	local heartLight = Instance.new("PointLight")
	heartLight.Range = 46; heartLight.Brightness = 1.5 * K; heartLight.Color = Color3.fromRGB(255, 240, 196); heartLight.Shadows = false
	heartLight.Parent = hostPart(CFrame.new(hf + Vector3.new(0, 0, 4)))
	local heartRays = {}
	if HOLY.heartRays and tier >= 2 and TEX_SOFT ~= "" then
		for i = 1, 12 do
			local a = (i + rng:NextNumber(-0.3, 0.3)) / 12 * math.pi * 2
			local tilt = math.rad(rng:NextNumber(30, 66))
			local d = Vector3.new(math.sin(tilt) * math.cos(a), math.sin(tilt) * math.sin(a), math.cos(tilt))
			local L = rng:NextNumber(20, 44)
			for _, b in softBeam(hf, hf + d * L, 1.9, 0.25, TEX_SOFT, WHITE, GOLD, rng:NextNumber(0.2, 0.36), 0.08, 1.5, 3, 0) do
				table.insert(heartRays, { o = b, base = 1.5 * K, ph = i * 2.4 })
			end
		end
	end

	-- ---------------------------------------------------------------- 6) 성소: 빛 방울 · 피어오르는 빛 · 빛 꽃잎 · 수반
	local ORB = (TEX_GLOW ~= "") and TEX_GLOW or SPARK
	emitter(hostPart(CFrame.new(0, 16, 0), Vector3.new(196, 3, 196)), { Texture = ORB, Rate = ({ 3, 6, 11 })[tier],
		Lifetime = NumberRange.new(9, 15), Speed = NumberRange.new(1.2, 2.8), EmissionDirection = Enum.NormalId.Top,
		SpreadAngle = Vector2.new(14, 14), Size = nseq(0, 0, 0.12, 1.5, 0.6, 1.1, 1, 0), Transparency = nseq(0, 1, 0.1, 0.25, 0.7, 0.4, 1, 1),
		Color = ColorSequence.new(GOLD, WHITE), Acceleration = Vector3.new(0.25, 0.12, 0.12), Drag = 0.15, Brightness = 1.8 * K })
	if tier >= 3 and TEX_UPRIGHT ~= "" then     -- 윗단 문양 둘레에서 피어오르는 빛
		for i = 0, 11 do
			local a = (i + 0.5) / 12 * math.pi * 2
			emitter(hostPart(CFrame.new(math.cos(a) * 45.5, 24.2, math.sin(a) * 45.5), Vector3.new(7, 0.4, 7)), { Texture = TEX_UPRIGHT, Rate = 0.5,
				Lifetime = NumberRange.new(3, 5), Speed = NumberRange.new(2, 4), EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(4, 4),
				Size = nseq(0, 2.5, 0.5, 5, 1, 6), Transparency = nseq(0, 1, 0.3, 0.8, 0.7, 0.86, 1, 1), Color = ColorSequence.new(PALE, GOLD),
				Squash = NumberSequence.new(1.2), Orientation = Enum.ParticleOrientation.FacingCameraWorldUp, Brightness = 1.2 * K })
		end
	end
	if HOLY.petals and TEX_PETAL ~= "" then     -- 잎 지붕에서 천천히 떨어지는 빛 꽃잎
		emitter(hostPart(CFrame.new(0, 150, 0), Vector3.new(300, 6, 300)), { Texture = TEX_PETAL, Rate = ({ 3, 6, 12 })[tier],
			Lifetime = NumberRange.new(17, 23), Speed = NumberRange.new(5, 8), EmissionDirection = Enum.NormalId.Bottom,
			SpreadAngle = Vector2.new(22, 22), Size = nseq(0, 0, 0.06, 1.25, 0.9, 1.1, 1, 0.5), Transparency = nseq(0, 1, 0.06, 0.12, 0.85, 0.2, 1, 1),
			Color = ColorSequence.new(PALE, GOLD), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-110, 110),
			Acceleration = Vector3.new(0.35, 0.1, 0.18), Drag = 0.05, Brightness = 1.6 * K })
	end
	for _, c in { Vector3.new(27.6, 15.2, 66.5), Vector3.new(-27.6, 15.2, -66.5) } do     -- 뿌리가 잠긴 수반 두 곳
		emitter(hostPart(CFrame.new(c), Vector3.new(15, 0.2, 15)), { Texture = (TEX_SPARK ~= "") and TEX_SPARK or SPARK, Rate = (tier >= 2) and 5 or 2,
			Lifetime = NumberRange.new(0.6, 1.4), Speed = NumberRange.new(0), Size = nseq(0, 0, 0.3, 1.3, 1, 0),
			Color = ColorSequence.new(WHITE), Rotation = NumberRange.new(0, 360), Brightness = 2 * K })
		if TEX_RING ~= "" and tier >= 2 then
			emitter(hostPart(CFrame.new(c + Vector3.new(0, 0.1, 0)), Vector3.new(5, 0.2, 5)), { Texture = TEX_RING, Rate = 0.5,
				Lifetime = NumberRange.new(4), Speed = NumberRange.new(0.01), EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(0, 0),
				Size = nseq(0, 1.5, 1, 15), Transparency = nseq(0, 0.45, 1, 1), Color = ColorSequence.new(PALE), LockedToPart = true,
				Orientation = Enum.ParticleOrientation.VelocityPerpendicular, Brightness = 1.3 * K })
		end
	end
	-- 화면을 따라다니는 금빛 빛 입자도 새 반짝임 텍스처로
	if TEX_SPARK ~= "" then
		holyMotes.Texture = TEX_SPARK
		holyMotes.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.25, 1.1), NumberSequenceKeypoint.new(0.5, 0.5),
			NumberSequenceKeypoint.new(0.75, 1.2), NumberSequenceKeypoint.new(1, 0) })
	end

	root.Parent = workspace
	for _, pf in prefill do pf[1]:Emit(pf[2]) end

	-- ---------------------------------------------------------------- 7) 움직임: 일렁임 · 심장 맥동 · 문양 빛 물결과 룬 회전
	local HOT = Color3.fromRGB(255, 252, 232)
	local t0 = os.clock()
	local acc, wasNear = 0, true
	RunService.RenderStepped:Connect(function(dt)
		acc += dt
		if acc < 1 / 30 then return end
		local step = acc
		acc = 0
		local cam = workspace.CurrentCamera
		if not cam then return end
		local cp = cam.CFrame.Position
		local dist = math.sqrt(cp.X * cp.X + cp.Z * cp.Z)
		local near = dist < 700
		if near ~= wasNear then           -- 입자는 가까울 때만 (멀리서는 보이지 않음)
			wasNear = near
			for _, e in emitters do e.Enabled = near end
		end
		if dist > 1800 then return end
		local t = os.clock() - t0
		-- 빛줄기·후광: 나뭇잎이 흔들리듯 저마다 천천히 밝아졌다 어두워짐
		local breath = 1 + 0.06 * math.sin(t * 0.7)
		for _, a in anim do
			local f = math.clamp(1 + a.amp * 1.8 * math.noise(t * a.sp, a.ph), 0.25, 1.9) * breath
			if a.o:IsA("Beam") then
				if canBright then a.o.Brightness = a.base * f end
			else
				a.o.Brightness = a.base * f
			end
		end
		-- 심장: 느린 숨 + 그 위에 얹힌 잔떨림
		local pulse = 0.5 + 0.5 * math.sin(t * 1.15)
		local beat = pulse * pulse
		heartLight.Brightness = (1.0 + 1.3 * beat) * K
		if canBright then
			for _, b in heartGlow do b.Brightness = (1.1 + 0.9 * beat) * K end
			for _, r in heartRays do
				r.o.Brightness = r.base * (0.35 + 0.65 * beat) * (0.75 + 0.5 * math.noise(t * 0.6, r.ph))
			end
		end
		local hp = holyParts.WT_TreeBase_Heart_LOD0
		if hp and hp.p.Parent then
			if hp.light == nil then
				hp.light = hp.p:FindFirstChildOfClass("PointLight") or false
				hp.lb = hp.light and hp.light.Brightness or 0
			end
			if hp.light then hp.light.Brightness = hp.lb * (0.8 + 0.5 * beat) end
			hp.p.Color = hp.col:Lerp(HOT, 0.5 * beat)
		end
		local vp = holyParts.WT_TreeBase_Veins_LOD0     -- 심장에서 나온 빛이 결을 타고 번지듯 한 박자 늦게
		if vp and vp.p.Parent then
			local late = 0.5 + 0.5 * math.sin(t * 1.15 - 1.1)
			vp.p.Transparency = math.clamp(vp.tr + 0.34 * (1 - late * late), 0, 0.9)
			vp.p.Color = vp.col:Lerp(MINT, 0.4 * late)
		end
		-- 바닥 문양: 나무에서 바깥으로 번져 나가는 빛 물결 + 룬 고리 회전
		for nm, cfg in SIGIL do
			local s = holyParts[nm]
			if s and s.p.Parent then
				local w1 = 0.5 + 0.5 * math.sin(t * 0.75 - cfg.r * 0.07)
				w1 = w1 * w1 * w1
				s.p.Transparency = math.clamp(s.tr + HOLY.sigilDim + 0.34 * (1 - w1), 0, 0.95)
				s.p.Color = s.col:Lerp(HOT, 0.55 * w1)
				if cfg.spin ~= 0 and HOLY.runeSpin ~= 0 then
					s.ang += step * cfg.spin * HOLY.runeSpin
					s.p.CFrame = s.cf * CFrame.Angles(0, s.ang, 0)
				end
			end
		end
	end)
end
if HOLY.enabled then
	task.spawn(function()
		if not game:IsLoaded() then game.Loaded:Wait() end
		local ok, err = pcall(buildHoly)
		if not ok then warn("[HQ 세계수] 신성 연출을 만들지 못했습니다: " .. tostring(err)) end
	end)
end
task.spawn(function()
	local hq = workspace:WaitForChild("PetRPG_HQ", 60)
	if not hq then return end
	for _, d in hq:GetDescendants() do
		if d:IsA("BasePart") then attachFX(d) end
	end
	hq.DescendantAdded:Connect(function(d) if d:IsA("BasePart") then attachFX(d) end end)
end)
local fParts, fCFs = {}, {}
RunService.Heartbeat:Connect(function()
	if #floaters == 0 then return end
	local t = os.clock()
	table.clear(fParts); table.clear(fCFs)
	for i, f in floaters do
		local y = math.sin(t * f.sp + f.ph) * f.amp
		fParts[i] = f.p
		fCFs[i] = f.cf + Vector3.new(0, y, 0)
	end
	workspace:BulkMoveTo(fParts, fCFs, Enum.BulkMoveMode.FireCFrameChanged)
end)
