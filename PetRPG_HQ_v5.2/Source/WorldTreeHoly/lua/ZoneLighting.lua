-- 지역 분위기 조명 (HTML 미리보기의 MOODS를 로블록스 조명으로 옮김)
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CFG = require(ReplicatedStorage:WaitForChild("PetRPG"):WaitForChild("WorldConfig"))
local player = Players.LocalPlayer

local MOODS = {
	sunset = { sunDir = { -0.85, 0.2, 0.3 }, sun = { 1.0, 0.68, 0.48 }, sky = { 0.55, 0.45, 0.45 }, gnd = { 0.3, 0.2, 0.18 }, hor = { 1.0, 0.66, 0.45 }, zen = { 0.32, 0.33, 0.55 }, fogD = 1 / 1500, stars = 0, expo = 1.15, tint = { 1.06, 0.98, 0.9 }, sat = 0.12, bloomK = 0.6 },
	ice = { sunDir = { 0.3, 0.7, -0.5 }, sun = { 0.12, 0.16, 0.28 }, sky = { 0.24, 0.32, 0.52 }, gnd = { 0.07, 0.09, 0.16 }, hor = { 0.1, 0.15, 0.3 }, zen = { 0.01, 0.02, 0.07 }, fogD = 1 / 900, stars = 1, expo = 0.95, tint = { 0.88, 0.97, 1.12 }, sat = 0.08, bloomK = 0.55 },
	arena = { sunDir = { 0.3, 0.7, -0.5 }, sun = { 0.3, 0.2, 0.35 }, sky = { 0.5, 0.32, 0.58 }, gnd = { 0.2, 0.1, 0.24 }, hor = { 0.32, 0.13, 0.34 }, zen = { 0.05, 0.02, 0.1 }, fogD = 1 / 700, stars = 1, expo = 0.85, tint = { 1.06, 0.92, 1.1 }, sat = 0.15, bloomK = 0.55 },
	forest = { sunDir = { 0.3, 0.9, 0.2 }, sun = { 0.5, 0.62, 0.52 }, sky = { 0.45, 0.62, 0.55 }, gnd = { 0.18, 0.28, 0.24 }, hor = { 0.62, 0.82, 0.76 }, zen = { 0.45, 0.7, 0.68 }, fogD = 1 / 420, stars = 0, expo = 1.05, tint = { 0.93, 1.05, 0.98 }, sat = 0.05, bloomK = 0.5 },
	lake = { sunDir = { -0.4, 0.3, -0.6 }, sun = { 0.45, 0.22, 0.6 }, sky = { 0.5, 0.3, 0.7 }, gnd = { 0.15, 0.06, 0.25 }, hor = { 0.72, 0.25, 0.92 }, zen = { 0.22, 0.05, 0.42 }, fogD = 1 / 700, stars = 0.5, expo = 1.0, tint = { 1.05, 0.9, 1.12 }, sat = 0.15, bloomK = 0.6 },
	salt = { sunDir = { 0.6, 0.45, 0.2 }, sun = { 1.0, 0.75, 0.85 }, sky = { 0.85, 0.6, 0.7 }, gnd = { 0.4, 0.25, 0.3 }, hor = { 1.0, 0.72, 0.82 }, zen = { 0.95, 0.62, 0.78 }, fogD = 1 / 360, stars = 0, expo = 1.0, tint = { 1.08, 0.96, 1.0 }, sat = 0.1, bloomK = 0.6 },
	volcano = { sunDir = { 0.7, 0.25, -0.3 }, sun = { 0.95, 0.5, 0.42 }, sky = { 0.42, 0.22, 0.26 }, gnd = { 0.2, 0.07, 0.08 }, hor = { 0.7, 0.26, 0.3 }, zen = { 0.22, 0.06, 0.1 }, fogD = 1 / 760, stars = 0, expo = 1.0, tint = { 1.06, 0.95, 0.92 }, sat = 0.12, bloomK = 0.85 },
	sanctum = { sunDir = { -0.35, 0.92, 0.25 }, sun = { 1.02, 0.97, 0.86 }, sky = { 0.56, 0.64, 0.8 }, gnd = { 0.3, 0.3, 0.26 }, hor = { 0.9, 0.94, 1.0 }, zen = { 0.3, 0.52, 0.92 }, fogD = 1 / 1700, stars = 0, expo = 0.96, tint = { 1.03, 1.02, 0.98 }, sat = 0.16, bloomK = 0.8 },
	lavaArena = { sunDir = { 0.3, 0.6, -0.4 }, sun = { 0.4, 0.16, 0.1 }, sky = { 0.4, 0.16, 0.15 }, gnd = { 0.2, 0.05, 0.05 }, hor = { 0.34, 0.08, 0.09 }, zen = { 0.02, 0.01, 0.05 }, fogD = 1 / 1100, stars = 1, expo = 0.95, tint = { 1.05, 0.93, 0.9 }, sat = 0.2, bloomK = 0.9 },
	cave = { sunDir = { 0.3, 0.7, 0.2 }, sun = { 0.2, 0.32, 0.15 }, sky = { 0.25, 0.42, 0.28 }, gnd = { 0.07, 0.12, 0.06 }, hor = { 0.42, 0.82, 0.2 }, zen = { 0.07, 0.18, 0.04 }, fogD = 1 / 600, stars = 0.6, expo = 1.0, tint = { 0.95, 1.1, 0.92 }, sat = 0.1, bloomK = 0.6 },
}
local KEYS = { "sunDir", "sun", "sky", "gnd", "hor", "zen", "fogD", "stars", "expo", "tint", "sat", "bloomK" }

-- 미리보기와 같은 보정 (그늘은 어둡게, 햇빛은 강하게)
for _, m in MOODS do
	for i = 1, 3 do
		m.sky[i] *= 0.62
		m.gnd[i] *= 0.55
		m.sun[i] *= 1.45
	end
	m.expo *= 0.92
	m.sat += 0.12
end

-- 지역별 로블록스 조명 값 (직접 조절하기 쉬운 숫자들)
-- clock=시간, bright=햇빛 세기, amb=그늘 밝기, out=바깥 그늘 밝기, sun=햇빛 색, expo=노출
-- fog=대기 색, decay=먼 하늘 색, dens=대기 짙기, haze=뿌연 정도, glare=해 주변 번짐
-- tint=화면 색조, sat=채도, cbr=화면 밝기, con=대비, bloom=빛 번짐
local PRESETS = {
	-- 기본(로비·세계수·초원): 맑은 한낮, 그늘도 밝게
	sanctum = { clock = 13.5, bright = 3.2, amb = { 0.62, 0.62, 0.6 }, out = { 0.66, 0.7, 0.76 }, sun = { 1, 0.97, 0.9 }, expo = 0.35,
		fog = { 0.78, 0.85, 0.95 }, decay = { 0.45, 0.6, 0.85 }, dens = 0.18, haze = 1, glare = 0.2,
		tint = { 1, 1, 0.98 }, sat = 0.15, cbr = 0.04, con = 0.04, bloom = 0.5 },
	-- 얼음 수정 지대: 푸른 황혼 (v3.0 그대로)
	ice = { clock = 18.4, bright = 3.6, amb = { 0.66, 0.7, 0.93 }, out = { 0.7, 0.78, 1 }, sun = { 0.65, 0.78, 1 }, expo = 0.15,
		fog = { 0.36, 0.46, 0.76 }, decay = { 0.14, 0.12, 0.38 }, dens = 0.32, haze = 1.6, glare = 0.3,
		tint = { 0.93, 0.96, 1 }, sat = 0.2, cbr = 0.02, con = 0.08, bloom = 0.7 },
	-- 얼음 보스방: 보랏빛 성운 분위기 — v4.3: 노출·그늘을 올려 조금 밝게 (색·안개 색·하늘은 그대로)
	arena = { clock = 22.6, bright = 2.4, amb = { 0.5, 0.62, 0.98 }, out = { 0.52, 0.66, 1 }, sun = { 0.62, 0.78, 1 }, expo = 0.55,
		fog = { 0.2, 0.33, 0.66 }, decay = { 0.05, 0.1, 0.32 }, dens = 0.3, haze = 1.4, glare = 0.25,
		tint = { 0.9, 0.97, 1.08 }, sat = 0.28, cbr = 0.03, con = 0.12, bloom = 1.05 },
	-- v5.2 세계수: 그늘 없이 밝고 따뜻한 신성한 빛
	-- v5.2 패치: 밝기는 지키면서 하얗게 뜨지 않게 노출을 조금 낮추고(빛줄기가 묻히지 않게), 금빛 대기·햇무리·대비를 올림.
	--            빛 번짐은 더 넓고 부드럽게 (bsz = 번짐 크기, bth = 번지기 시작하는 밝기)
	holy = { clock = 13.5, bright = 3.6, amb = { 0.85, 0.81, 0.69 }, out = { 0.9, 0.87, 0.77 }, sun = { 1, 0.94, 0.8 }, expo = 0.5,
		fog = { 1, 0.93, 0.76 }, decay = { 0.86, 0.84, 0.8 }, dens = 0.14, haze = 1.3, glare = 0.9,
		tint = { 1.05, 1.02, 0.93 }, sat = 0.24, cbr = 0.045, con = 0.07, bloom = 1.15, bsz = 44, bth = 1.3 },
	-- 붉은 화산 협곡: 붉은 안개, 밝은 대낮
	volcano = { clock = 14.5, bright = 3.6, amb = { 0.78, 0.62, 0.56 }, out = { 0.82, 0.64, 0.56 }, sun = { 1, 0.78, 0.62 }, expo = 0.55,
		fog = { 0.7, 0.32, 0.26 }, decay = { 0.45, 0.15, 0.15 }, dens = 0.3, haze = 1.5, glare = 0.4,
		tint = { 1, 0.95, 0.91 }, sat = 0.15, cbr = 0.04, con = 0.1, bloom = 0.8 },
	-- 화산 보스방: 검은 밤하늘 유지, 지형 색은 그대로, 화면 노출(셰이더)로만 조금 밝게
	lavaArena = { clock = 18.3, bright = 5.4, amb = { 1, 0.78, 0.68 }, out = { 1, 0.74, 0.64 }, sun = { 1, 0.54, 0.38 }, expo = 1.35,
		fog = { 0.3, 0.06, 0.05 }, decay = { 0.08, 0.01, 0.02 }, dens = 0.36, haze = 2.1, glare = 0.4,
		tint = { 1, 0.95, 0.91 }, sat = 0.2, cbr = 0.035, con = 0.07, bloom = 0.9 },
}
local PKEYS = { "clock", "bright", "amb", "out", "sun", "expo", "fog", "decay", "dens", "haze", "glare", "tint", "sat", "cbr", "con", "bloom", "bsz", "bth" }
for _, P in PRESETS do      -- 빛 번짐 크기·문턱을 따로 정하지 않은 지역은 예전 값 그대로
	P.bsz = P.bsz or 28
	P.bth = P.bth or 1.6
end

local function rgb(r, g, b) return { r / 255, g / 255, b / 255 } end
local SKYDEF = {
	ice = {
		{ kind = "planet", az = 0, el = 30, size = 150, color = rgb(120, 180, 255), tr = 0.1 },
		{ kind = "planet", az = -42, el = 48, size = 26, color = rgb(200, 230, 255), tr = 0.05 },
		{ kind = "nebula", az = 35, el = 62, size = 110, color = rgb(150, 130, 255), tr = 0.82 },
		{ kind = "comet", az = 60, el = 40, size = 90, color = rgb(235, 245, 255), tr = 0.1 },
	},
	lake = {
		{ kind = "crescent", az = 330, el = 36, size = 70, color = rgb(250, 235, 255), tr = 0, tilt = 30 },
		{ kind = "crescent", az = 20, el = 58, size = 22, color = rgb(250, 235, 255), tr = 0, tilt = 10 },
	},
	forest = {
		{ kind = "crescent", az = 262, el = 28, size = 55, color = rgb(235, 255, 245), tr = 0.45, tilt = -20 },
		{ kind = "crescent", az = 245, el = 42, size = 18, color = rgb(235, 255, 245), tr = 0.45, tilt = 0 },
	},
	salt = {
		{ kind = "sun", az = 120, el = 22, size = 55, color = rgb(255, 228, 238), tr = 0.15 },
		{ kind = "sun", az = 70, el = 34, size = 14, color = rgb(255, 255, 255), tr = 0 },
	},
	volcano = {
		{ kind = "sun", az = 55, el = 18, size = 60, color = rgb(255, 50, 70), tr = 0.05 },
		{ kind = "sun", az = 15, el = 40, size = 6, color = rgb(255, 230, 120), tr = 0 },
	},
	cave = {
		{ kind = "crescent", az = 205, el = 26, size = 60, color = rgb(235, 255, 170), tr = 0, tilt = 35 },
		{ kind = "crescent", az = 220, el = 15, size = 20, color = rgb(235, 255, 170), tr = 0, tilt = 20 },
	},
}

-- 조명 효과 준비
local function getFx(className)
	local e = Lighting:FindFirstChildOfClass(className)
	if not e then
		e = Instance.new(className)
		e.Parent = Lighting
	end
	return e
end
local atm = getFx("Atmosphere")
local cc = getFx("ColorCorrectionEffect")
local bloom = getFx("BloomEffect")
local sky = getFx("Sky")
pcall(function()
	sky.StarCount = 3000
	sky.CelestialBodiesShown = true
end)

local function c3(v)
	return Color3.new(math.clamp(v[1], 0, 1), math.clamp(v[2], 0, 1), math.clamp(v[3], 0, 1))
end
local function norm3(v)
	local mx = math.max(v[1], v[2], v[3], 1e-4)
	return { v[1] / mx, v[2] / mx, v[3] / mx }, mx
end
local function lerpV(a, b, t)
	if type(a) == "table" then
		return { a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t }
	end
	return a + (b - a) * t
end
local function smoothstep(e0, e1, x)
	local t = math.clamp((x - e0) / (e1 - e0), 0, 1)
	return t * t * (3 - 2 * t)
end

-- 하늘 장식 (행성·달·태양): 카메라를 따라다니는 네온 공
local SKY_DIST = 320
local skyFolder = Instance.new("Folder")
skyFolder.Name = "PetRPG_SkyDecor"
local skyParts = {}
local function addSky(mood, def, d, r, u, tr, col)
	local p = Instance.new("Part")
	p.Shape = Enum.PartType.Ball
	p.Material = Enum.Material.Neon
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Size = Vector3.new(d, d, d)
	p.Color = c3(col or def.color)
	p.Transparency = 1
	p.Parent = skyFolder
	table.insert(skyParts, { mood = mood, def = def, r = r, u = u, tr = tr, part = p })
end
for mood, defs in SKYDEF do
	for _, def in defs do
		local R = def.size / 2
		if def.kind == "planet" or def.kind == "sun" then
			addSky(mood, def, def.size, 0, 0, def.tr)
			addSky(mood, def, def.size * 1.18, 0, 0, 0.85)
		elseif def.kind == "crescent" then
			local tilt = math.rad(def.tilt or 0)
			for i = 0, 16 do
				local t = i / 16
				local th = math.rad(-75 + 150 * t) + tilt
				local thick = math.sin(t * math.pi)
				addSky(mood, def, R * (0.08 + 0.5 * thick), math.cos(th) * R * (0.92 - 0.25 * thick), math.sin(th) * R * (0.92 - 0.25 * thick), def.tr)
			end
		elseif def.kind == "nebula" then
			local cols = { def.color, rgb(255, 150, 210), rgb(120, 170, 255) }
			for i = 1, 9 do
				local a = i / 9 * math.pi * 2
				local rr = R * (0.2 + 0.5 * ((i * 37) % 10) / 10)
				addSky(mood, def, def.size * (0.35 + 0.08 * (i % 4)), math.cos(a) * rr, math.sin(a) * rr * 0.6, def.tr, cols[(i % 3) + 1])
			end
			addSky(mood, def, def.size * 0.18, 0, 0, 0.3, { 1, 1, 1 })
		elseif def.kind == "comet" then
			for i = 0, 14 do
				local t = i / 14
				addSky(mood, def, def.size * 0.06 * (1 - t * 0.8), -t * R * 1.6, -t * R * 0.5, def.tr + t * 0.7)
			end
		end
	end
end
skyFolder.Parent = workspace.CurrentCamera

local zones = {}
for _, z in CFG.moodZones do
	table.insert(zones, { mood = z.mood, cx = z.cx, cz = z.cz, radius = z.radius, sx = z.sx, sz = z.sz, w = 0 })
end
local arenas = {}
for _, a in CFG.arenas do
	table.insert(arenas, { mood = a.mood, cx = a.cx, cz = a.cz, r = a.r, w = 0 })
end

local snap = true
player.CharacterAdded:Connect(function() snap = true end)

RunService.RenderStepped:Connect(function(dt)
	local cam = workspace.CurrentCamera
	if not cam then return end
	local ch = player.Character
	local hrp = ch and ch:FindFirstChild("HumanoidRootPart")
	local pos = hrp and hrp.Position or cam.Focus.Position
	local k = if snap then 1 else math.min(dt * 1.5, 1)
	snap = false
	for _, z in zones do
		local d = math.sqrt(((pos.X - z.cx) / z.sx) ^ 2 + ((pos.Z - z.cz) / z.sz) ^ 2)
		z.w += (smoothstep(z.radius * 1.05, z.radius * 0.72, d) - z.w) * k
	end
	for _, a in arenas do
		local d = math.sqrt((pos.X - a.cx) ^ 2 + (pos.Z - a.cz) ^ 2)
		a.w += (smoothstep(a.r + 60, a.r, d) - a.w) * k
	end
	-- 지역 가중치로 프리셋 섞기 (기본 = sanctum)
	local L = {}
	for _, key in PKEYS do L[key] = PRESETS.sanctum[key] end
	local moodW = {}
	for _, z in zones do
		moodW[z.mood] = math.max(moodW[z.mood] or 0, z.w)
		local P = PRESETS[z.mood]
		if P and z.w > 0.001 then
			for _, key in PKEYS do L[key] = lerpV(L[key], P[key], z.w) end
		end
	end
	for _, a in arenas do
		local P = PRESETS[a.mood]
		if P and a.w > 0.001 then
			for _, key in PKEYS do L[key] = lerpV(L[key], P[key], a.w) end
		end
	end

	Lighting.ClockTime = L.clock
	Lighting.Brightness = L.bright
	Lighting.Ambient = c3(L.amb)
	Lighting.OutdoorAmbient = c3(L.out)
	Lighting.ColorShift_Top = c3(L.sun)
	Lighting.ExposureCompensation = L.expo
	atm.Color = c3(L.fog)
	atm.Decay = c3(L.decay)
	atm.Density = L.dens
	atm.Haze = L.haze
	atm.Glare = L.glare
	atm.Offset = 0.12
	cc.TintColor = c3(L.tint)
	cc.Saturation = L.sat
	cc.Brightness = L.cbr
	cc.Contrast = L.con
	bloom.Intensity = L.bloom
	bloom.Size = L.bsz
	bloom.Threshold = L.bth

	-- 하늘 장식 위치
	local eye = cam.CFrame.Position
	for _, sp in skyParts do
		local w = moodW[sp.mood] or 0
		local alpha = (1 - sp.tr) * w
		if alpha <= 0.01 then
			if sp.part.Transparency ~= 1 then sp.part.Transparency = 1 end
		else
			local a, e = math.rad(sp.def.az), math.rad(sp.def.el)
			local fw = Vector3.new(math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e))
			local rt = Vector3.new(-fw.Z, 0, fw.X)
			rt = if rt.Magnitude > 0 then rt.Unit else Vector3.xAxis
			local up = rt:Cross(fw)
			sp.part.CFrame = CFrame.new(eye + fw * SKY_DIST + rt * sp.r + up * sp.u)
			sp.part.Transparency = 1 - alpha
		end
	end
end)
