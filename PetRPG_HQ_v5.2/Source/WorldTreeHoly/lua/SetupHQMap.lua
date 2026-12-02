-- 펫 RPG 월드 v5 (HQ 맵) 설치 도구 — 스튜디오 명령줄에서 한 번 실행:
--   require(game.ServerStorage.PetRPG.Tools.SetupHQMap)()
--
-- 하는 일
--  1) 3D 가져오기로 넣은 GLB 오브젝트들(이름: <에셋>_<부품>_LOD0/1/2)을 찾아 템플릿 보관함으로 옮김
--  2) 템플릿 설정: 고정, 충돌 방식, 그림자, 반투명(잎·유리·얼음), 네온(빛나는 부품), 불빛
--     + 이펙트 텍스처(FXTex_* 부품)를 ReplicatedStorage.PetRPG_HQ_FX 속성에 적어 둠 (HQ_ZoneFX 의 세계수 빛줄기·입자가 씀)
--  3) TR_* 재질 견본의 PBR 텍스처로 지형 MaterialVariant(지역별 바닥 셰이더)를 만들고 지형 재질에 덮어씀
--  4) 지형이 비어 있으면 지형을 만듦
--  5) 배치 데이터대로 모든 오브젝트를 놓음 (LOD0 = Workspace, LOD1/LOD2 = ReplicatedStorage → 플레이어 쪽 LOD 스크립트가 거리마다 바꿈)
--  끝나면 저장(Ctrl+S)하세요. 여러 번 실행해도 됩니다 (이전 배치를 지우고 다시 놓음).

local ServerStorage = game:GetService("ServerStorage")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MaterialService = game:GetService("MaterialService")
local Lighting = game:GetService("Lighting")

local CELL = 128

return function(opts)
	opts = opts or {}
	local Root = ServerStorage:WaitForChild("PetRPG")
	local HQ = Root:WaitForChild("HQ")
	local Manifest = require(HQ:WaitForChild("Manifest"))
	local t0 = os.clock()
	local warns = {}
	local function W(s) table.insert(warns, s); warn("[HQ] " .. s) end

	-- ------------------------------------------------------------ 1) 템플릿 찾기
	local tplRoot = ServerStorage:FindFirstChild("PetRPG_HQ_Templates") or Instance.new("Folder")
	tplRoot.Name = "PetRPG_HQ_Templates"
	tplRoot.Parent = ServerStorage
	local found = {}
	for _, d in tplRoot:GetDescendants() do
		if d:IsA("MeshPart") then found[d.Name] = d end
	end
	local emptied = {}
	local function scan(root)
		for _, d in root:GetDescendants() do
			if d:IsA("MeshPart") and not d:IsDescendantOf(tplRoot) then
				local nm = d.Name:gsub("%.%d+$", "")
				if nm:match("_LOD%d$") and Manifest.parts[nm] then
					if not found[nm] then
						found[nm] = d
						local m = d:FindFirstAncestorOfClass("Model")
						if m then emptied[m] = true end
						d.Name = nm
						local asset = Manifest.parts[nm]
						local f = tplRoot:FindFirstChild(asset) or Instance.new("Folder")
						f.Name = asset; f.Parent = tplRoot
						d.Parent = f
					end
				end
			end
		end
	end
	scan(workspace)
	scan(ServerStorage)
	scan(ReplicatedStorage)
	for m in emptied do
		local left = false
		for _, d in m:GetDescendants() do if d:IsA("BasePart") then left = true break end end
		if not left then m:Destroy() end
	end
	-- 목록에서 빠진 옛 템플릿 정리 (예: 옛 세계수 빛줄기 WT_HolyLight 의 Rays / RaysCore / Circle)
	local nStale = 0
	for _, d in tplRoot:GetDescendants() do
		if d:IsA("MeshPart") and not Manifest.parts[d.Name] then
			found[d.Name] = nil
			d:Destroy()
			nStale += 1
		end
	end

	-- ------------------------------------------------------------ 2) 템플릿 설정
	local FID = { box = Enum.CollisionFidelity.Box, hull = Enum.CollisionFidelity.Hull,
		default = Enum.CollisionFidelity.Default, precise = Enum.CollisionFidelity.PreciseConvexDecomposition }
	local nTpl, nMissing, noPBR = 0, 0, 0
	for aname, A in Manifest.assets do
		for _, P in A.parts do
			for li = 1, #P.lods do
				local nm = aname .. "_" .. P.n .. "_LOD" .. (li - 1)
				local t = found[nm]
				if not t then
					nMissing += 1
					if li == 1 then W("템플릿 없음: " .. nm .. " (" .. aname .. ".glb 를 3D 가져오기로 넣었는지 확인)") end
				else
					nTpl += 1
					t.Anchored = true
					t.CastShadow = P.sh
					local sa = t:FindFirstChildOfClass("SurfaceAppearance")
					if P.k == "neon" then
						if sa then sa:Destroy() end
						pcall(function() t.TextureID = "" end)
						t.Material = Enum.Material.Neon
						t.Color = Color3.new(P.neon[1], P.neon[2], P.neon[3])
						t.Transparency = P.tr or 0
					else
						if not sa then
							noPBR += 1
						elseif P.a then
							pcall(function() sa.AlphaMode = Enum.AlphaMode.Transparency end)
						end
						t.Material = Enum.Material.SmoothPlastic
						t.Color = Color3.new(1, 1, 1)
					end
					if P.a then pcall(function() t.DoubleSided = true end) end
					if P.c == "none" then
						t.CanCollide = false; t.CanQuery = false; t.CanTouch = false
					else
						t.CanCollide = (li == 1); t.CanTouch = false
						if li == 1 then pcall(function() t.CollisionFidelity = FID[P.c] or Enum.CollisionFidelity.Hull end)
						else pcall(function() t.CollisionFidelity = Enum.CollisionFidelity.Box end) end
					end
					pcall(function()
						t.RenderFidelity = (li == 1) and Enum.RenderFidelity.Automatic or Enum.RenderFidelity.Performance
					end)
				end
			end
		end
	end
	if noPBR > 0 then
		W(("SurfaceAppearance 가 없는 템플릿 %d개: 3D 가져오기 창에서 '텍스처 가져오기'를 켜고 GLB 로 다시 넣으세요"):format(noPBR))
	end

	-- ------------------------------------------------------------ 2a) 이펙트 텍스처 (FXTex_* 부품) -> ReplicatedStorage.PetRPG_HQ_FX 속성
	-- 3D 가져오기 때 같이 올라간 텍스처의 주소를 적어 두면 HQ_ZoneFX 가 Beam·입자 텍스처로 씀. 이 부품들은 맵에 배치하지 않음.
	-- (직접 올린 이미지를 쓰고 싶으면 이 폴더의 속성 값을 rbxassetid://... 로 바꾸면 됨)
	local fxStore = ReplicatedStorage:FindFirstChild("PetRPG_HQ_FX")
	if not fxStore then
		fxStore = Instance.new("Folder")
		fxStore.Name = "PetRPG_HQ_FX"
		fxStore.Parent = ReplicatedStorage
	end
	local function contentId(inst, prop, contentProp)
		local id
		pcall(function() id = inst[prop] end)
		if type(id) == "string" and id ~= "" then return id end
		pcall(function() id = inst[contentProp].Uri end)
		if type(id) == "string" and id ~= "" then return id end
		return nil
	end
	local nFX, nFXMissing = 0, 0
	for aname, A in Manifest.assets do
		for _, P in A.parts do
			if P.n:sub(1, 6) == "FXTex_" then
				local t = found[aname .. "_" .. P.n .. "_LOD0"]
				local sa = t and t:FindFirstChildOfClass("SurfaceAppearance")
				local id = (sa and contentId(sa, "ColorMap", "ColorMapContent")) or (t and contentId(t, "TextureID", "TextureContent"))
				if id then
					fxStore:SetAttribute(P.n:sub(7), id)
					nFX += 1
				else
					nFXMissing += 1
				end
			end
		end
	end
	if nFXMissing > 0 then
		W(("이펙트 텍스처 %d개를 찾지 못함: WT_HolyLight.glb 를 '텍스처 가져오기'를 켜고 다시 넣으세요 (없어도 기본 모양으로는 동작)"):format(nFXMissing))
	end

	-- ------------------------------------------------------------ 2b) 인터랙티브 잔디 템플릿 (GR_Tuft_*) -> ReplicatedStorage
	local oldG = ReplicatedStorage:FindFirstChild("PetRPG_HQ_Grass"); if oldG then oldG:Destroy() end
	local grassStore = Instance.new("Folder"); grassStore.Name = "PetRPG_HQ_Grass"
	local nGrass = 0
	for aname, A in Manifest.assets do
		if aname:sub(1, 8) == "GR_Tuft_" then
			local P = A.parts[1]
			local t = P and found[aname .. "_" .. P.n .. "_LOD0"]
			if t then
				local g = t:Clone()
				g.Name = aname
				g.Anchored = true; g.CanCollide = false; g.CanQuery = false; g.CanTouch = false; g.CastShadow = false
				pcall(function() g.DoubleSided = false end) -- 잎은 이미 양면 삼각형
				local L = P.lods[1]
				g.Size = Vector3.new(L.s[1], L.s[2], L.s[3])
				g:SetAttribute("CenterOffset", Vector3.new(L.c[1], L.c[2], L.c[3]))
				g.Parent = grassStore
				nGrass += 1
			else
				W("잔디 템플릿 없음: " .. aname .. ".glb")
			end
		end
	end
	grassStore.Parent = ReplicatedStorage
	pcall(function() workspace.GlobalWind = Vector3.new(7, 0, 3.5) end)   -- 풀·지형 잔디·입자에 같은 바람

	-- ------------------------------------------------------------ 3) 지역 바닥 셰이더 (지형 MaterialVariant)
	local nMV = 0
	for aname, A in Manifest.assets do
		if A.terrain then
			local t = found[aname .. "_Swatch_LOD0"]
			local sa = t and t:FindFirstChildOfClass("SurfaceAppearance")
			if sa then
				local mvName = "PetHQ_" .. A.terrain.base
				local old = MaterialService:FindFirstChild(mvName)
				if old then old:Destroy() end
				local mv = Instance.new("MaterialVariant")
				mv.Name = mvName
				mv.BaseMaterial = Enum.Material[A.terrain.base]
				local ok = pcall(function()
					mv.ColorMap = sa.ColorMap; mv.NormalMap = sa.NormalMap
					mv.RoughnessMap = sa.RoughnessMap; mv.MetalnessMap = sa.MetalnessMap
				end)
				if not ok then
					pcall(function()
						mv.ColorMapContent = sa.ColorMapContent; mv.NormalMapContent = sa.NormalMapContent
						mv.RoughnessMapContent = sa.RoughnessMapContent; mv.MetalnessMapContent = sa.MetalnessMapContent
					end)
				end
				mv.StudsPerTile = A.terrain.studsPerTile
				pcall(function() mv.MaterialPattern = Enum.MaterialPattern[A.terrain.pattern] end)
				mv.Parent = MaterialService
				local okO = pcall(function() MaterialService:SetBaseMaterialOverride(Enum.Material[A.terrain.base], mvName) end)
				if not okO then pcall(function() MaterialService[A.terrain.base .. "Name"] = mvName end) end
				nMV += 1
			elseif A.terrain then
				W("지형 재질 견본 없음: " .. aname .. ".glb")
			end
		end
	end

	-- ------------------------------------------------------------ 4) 지형
	local okT, hasGround = pcall(function()
		local mats, occ = workspace.Terrain:ReadVoxels(Region3.new(Vector3.new(0, -4, 300), Vector3.new(4, 0, 304)), 4)
		return occ[1][1][1] > 0
	end)
	if not (okT and hasGround) then
		print("[HQ] 지형이 비어 있어서 먼저 지형을 만듭니다 (수십 초)...")
		require(Root:WaitForChild("TerrainBuilder")).Build()
	end

	-- ------------------------------------------------------------ 5) 배치
	local old = workspace:FindFirstChild("PetRPG_HQ"); if old then old:Destroy() end
	local oldL = ReplicatedStorage:FindFirstChild("PetRPG_HQ_LOD"); if oldL then oldL:Destroy() end
	local mapRoot = Instance.new("Folder"); mapRoot.Name = "PetRPG_HQ"
	local cells = Instance.new("Folder"); cells.Name = "Cells"; cells.Parent = mapRoot
	local store = Instance.new("Folder"); store.Name = "PetRPG_HQ_LOD"

	local rp = RaycastParams.new()
	rp.FilterType = Enum.RaycastFilterType.Include
	rp.FilterDescendantsInstances = { workspace.Terrain }

	local cellFolders = {}
	local function cellFor(x, z, A)
		local cx, cz = math.floor(x / CELL), math.floor(z / CELL)
		local key = ("%d_%d_%d_%d_%d_%s"):format(cx, cz, A.lod[1], A.lod[2], A.lod[3], A.cull and "c" or "n")
		local c = cellFolders[key]
		if not c then
			local f = Instance.new("Folder"); f.Name = key
			f:SetAttribute("CX", (cx + 0.5) * CELL); f:SetAttribute("CZ", (cz + 0.5) * CELL)
			f:SetAttribute("D0", A.lod[1]); f:SetAttribute("D1", A.lod[2]); f:SetAttribute("D2", A.lod[3])
			f:SetAttribute("Cull", A.cull and true or false)
			local l0 = Instance.new("Folder"); l0.Name = "LOD0"; l0.Parent = f
			local s = Instance.new("Folder"); s.Name = key
			local l1 = Instance.new("Folder"); l1.Name = "LOD1"; l1.Parent = s
			local l2 = Instance.new("Folder"); l2.Name = "LOD2"; l2.Parent = s
			f.Parent = cells; s.Parent = store
			c = { l0, l1, l2 }
			cellFolders[key] = c
		end
		return c
	end

	local placed, parts, skipped = 0, 0, 0
	local chunks = HQ:WaitForChild("Placements"):GetChildren()
	table.sort(chunks, function(a, b) return a.Name < b.Name end)
	for _, mod in chunks do
		for _, p in require(mod) do
			local aname, x, y, z, yaw, s, sink, snap, tx, tz = p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], p[10]
			local A = Manifest.assets[aname]
			if not A or A.terrain then
				skipped += 1
			else
				if snap == 1 then
					local hit = workspace:Raycast(Vector3.new(x, y + 60, z), Vector3.new(0, -160, 0), rp)
					if hit and math.abs(hit.Position.Y - y) < 14 then y = hit.Position.Y end
				end
				local cf = CFrame.new(x, y - sink, z) * CFrame.Angles(0, math.rad(yaw), 0)
				if tx then cf = cf * CFrame.Angles(math.rad(tx), 0, math.rad(tz)) end
				local c = cellFor(x, z, A)
				for _, P in A.parts do
					for li = 1, #P.lods do
						local t = found[aname .. "_" .. P.n .. "_LOD" .. (li - 1)]
						if t and P.n:sub(1, 6) ~= "FXTex_" then      -- 이펙트 텍스처 운반용 부품은 배치하지 않음
							local L = P.lods[li]
							local m = t:Clone()
							m.Size = Vector3.new(L.s[1], L.s[2], L.s[3]) * s
							m.CFrame = cf * CFrame.new(L.c[1] * s, L.c[2] * s, L.c[3] * s)
							if aname:sub(1, 14) == "VO2_FloatRock_" then
								m:SetAttribute("BobPhase", (x * 0.37 + z * 0.11) % 6.283)   -- 바위·빛 부품이 함께 둥실
							end
							if li == 1 and P.light then
								local pl = Instance.new("PointLight")
								pl.Range = P.light.range * math.min(s, 1.5); pl.Brightness = P.light.brightness
								pl.Color = Color3.new(P.light.color[1], P.light.color[2], P.light.color[3])
								pl.Shadows = false; pl.Parent = m
							end
							m.Parent = c[li]
							parts += 1
						end
					end
				end
				placed += 1
				if placed % 400 == 0 then task.wait() end
			end
		end
	end
	mapRoot.Parent = workspace
	store.Parent = ReplicatedStorage

	-- v5.2 세계수 신성한 빛: 잎 지붕 그림자가 없어진 밑을 따뜻한 빛으로 채움 (줄기·윗단·아랫단·잔디밭, 심장 구멍 앞)
	local oldH = workspace:FindFirstChild("PetRPG_WorldTreeLight"); if oldH then oldH:Destroy() end
	local holy = Instance.new("Folder"); holy.Name = "PetRPG_WorldTreeLight"
	local function holyLight(pos, range, bright)
		local p = Instance.new("Part")
		p.Name = "HolyLight"; p.Anchored = true; p.CanCollide = false; p.CanQuery = false; p.CanTouch = false
		p.CastShadow = false; p.Transparency = 1; p.Size = Vector3.new(1, 1, 1); p.Position = pos
		local l = Instance.new("PointLight")
		l.Range = range; l.Brightness = bright; l.Color = Color3.fromRGB(255, 240, 200); l.Shadows = false
		l.Parent = p
		p.Parent = holy
	end
	for i = 0, 7 do
		local a = i * math.pi / 4 + math.pi / 8
		holyLight(Vector3.new(math.cos(a) * 36, 34, math.sin(a) * 36), 60, 1.5)
		holyLight(Vector3.new(math.cos(a) * 78, 24, math.sin(a) * 78), 60, 1.2)
		holyLight(Vector3.new(math.cos(a + math.pi / 8) * 135, 12, math.sin(a + math.pi / 8) * 135), 60, 0.9)
	end
	holyLight(Vector3.new(0, 50, 24), 50, 1.4)
	holy.Parent = workspace

	-- 물 색 (원신 느낌의 맑은 청록 바다)
	pcall(function()
		local tr = workspace.Terrain
		tr.WaterColor = Color3.fromRGB(36, 132, 158); tr.WaterTransparency = 0.72
		tr.WaterReflectance = 0.55; tr.WaterWaveSize = 0.14; tr.WaterWaveSpeed = 8
		tr.Decoration = true
	end)
	print(("[HQ] 완료: 템플릿 %d개 (없음 %d, 옛 템플릿 정리 %d), 지형 셰이더 %d개, 잔디 종류 %d개, 이펙트 텍스처 %d개, 배치 %d곳 / 메시 파트 %d개, %.1f초")
		:format(nTpl, nMissing, nStale, nMV, nGrass, nFX, placed, parts, os.clock() - t0))
	if #warns > 0 then print("[HQ] 경고 " .. #warns .. "개 — 위 출력 확인") end
	print("[HQ] 이제 저장하세요 (파일 > 저장 / Ctrl+S)")
end
