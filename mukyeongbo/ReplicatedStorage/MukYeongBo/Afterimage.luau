--[[
	묵영보 — 끊기는 잔상 (ModuleScript, 클라이언트 전용)
	위치: ReplicatedStorage > MukYeongBo > Afterimage

	잔상 = 그 순간 포즈의 스냅샷.
	  - 보이는 파츠(MeshPart, 액세서리 Handle, 레이어드 의류, 들고 있는 도구)만 복제한다.
	  - Humanoid·스크립트·사운드·조인트는 넣지 않는다. 전부 Anchored이고
	    CanCollide / CanQuery / CanTouch / CastShadow 는 false.
	  - 먹색 단색 실루엣 + 흰 테두리(Highlight) + 주변의 짧은 먹 획(틱마다 다시 흩뿌리는 보일링).

	풀링
	  - 캐릭터마다 '잔상 틀(rig)'을 만들어 두고 재사용한다. 틀은 복제해 둔 파츠 묶음이며,
	    찍을 때는 파츠들의 CFrame만 현재 포즈로 옮긴다(대쉬마다 새로 복제하지 않는다).
	  - 캐릭터의 파츠 구성이 바뀌면(장비 변경) 다음에 찍을 때 틀을 새로 만든다.
	  - Highlight는 정해진 개수만 만들어 돌려쓴다. 모자라면 테두리 없이 찍는다.
	  - 오래 안 쓴 틀과 사라진 캐릭터의 틀은 지운다.
]]

local Workspace = game:GetService("Workspace")

local Config = require(script.Parent.Config)
local Appearance = require(script.Parent.Appearance)
local InkFx = require(script.Parent.InkFx)

local Afterimage = {}

type Rig = {
	model: Model,
	parts: { BasePart },
	sources: { BasePart },
	generation: number,
	inUse: boolean,
	lastUsed: number,
}

type Cache = {
	character: Model,
	generation: number,
	free: { Rig },
	rigCount: number,
	connections: { RBXScriptConnection },
	disposed: boolean,
}

local caches: { [Model]: Cache } = {}
local rng = Random.new()

------------------------------------------------------------------------------
-- Highlight 풀 (전체 공용)
------------------------------------------------------------------------------
local highlights: { Highlight } = {}
local freeHighlights: { Highlight } = {}

local function acquireHighlight(): Highlight?
	local count = #freeHighlights
	while count > 0 do
		local highlight = freeHighlights[count]
		freeHighlights[count] = nil
		count -= 1
		if highlight.Parent then
			return highlight
		end
	end
	-- 폴더가 지워졌다면 죽은 Highlight를 목록에서 뺀다
	for i = #highlights, 1, -1 do
		if not highlights[i].Parent then
			table.remove(highlights, i)
		end
	end
	if #highlights >= Config.Afterimage.MaxHighlights then
		return nil
	end
	local highlight = Instance.new("Highlight")
	highlight.Name = "InkOutline"
	highlight.Enabled = false
	highlight.FillTransparency = 1 -- 채움 없음: 테두리만 쓴다
	highlight.DepthMode = Config.Afterimage.OutlineDepthMode
	highlight.Parent = InkFx.GetFolder()
	table.insert(highlights, highlight)
	return highlight
end

local function releaseHighlight(highlight: Highlight?)
	if not highlight then
		return
	end
	highlight.Enabled = false
	highlight.Adornee = nil
	if highlight.Parent then
		table.insert(freeHighlights, highlight)
	end
end

------------------------------------------------------------------------------
-- 잔상 틀 만들기
------------------------------------------------------------------------------
local function collectSources(character: Model): { BasePart }
	local cfg = Config.Afterimage
	local sources: { BasePart } = {}
	for _, descendant in character:GetDescendants() do
		if #sources >= cfg.MaxPartsPerRig then
			break
		end
		if descendant:IsA("BasePart") then
			local visible = Appearance.GetOriginalTransparency(character, descendant) < 0.95
			local layered = descendant:FindFirstChildOfClass("WrapLayer") ~= nil
			if visible and (cfg.IncludeLayeredClothing or not layered) then
				table.insert(sources, descendant)
			end
		end
	end
	return sources
end

-- 원본 파츠를 '겉모양만 남긴' 복제본으로 만든다
local function clonePart(source: BasePart): BasePart?
	local wasArchivable = source.Archivable
	source.Archivable = true
	local ok, result = pcall(function()
		return source:Clone()
	end)
	source.Archivable = wasArchivable
	if not ok or not result then
		return nil
	end
	local clone = result :: BasePart
	for _, child in clone:GetChildren() do
		if child:IsA("DataModelMesh") then
			-- SpecialMesh 등 모양 정보는 남기되 텍스처는 지워 단색 실루엣이 되게 한다
			if child:IsA("FileMesh") then
				child.TextureId = ""
			end
		else
			child:Destroy() -- 조인트·스크립트·사운드·데칼·어태치먼트·SurfaceAppearance·WrapLayer 등
		end
	end
	if clone:IsA("MeshPart") then
		clone.TextureID = ""
	elseif clone:IsA("PartOperation") then
		clone.UsePartColor = true
	end
	clone.Name = "Ink"
	clone.Anchored = true
	clone.CanCollide = false
	clone.CanQuery = false
	clone.CanTouch = false
	clone.CastShadow = false
	clone.Massless = true
	clone.Reflectance = 0
	clone.Material = Config.Afterimage.Material
	clone.Color = Config.Colors.Ink
	clone.Transparency = 1
	clone.LocalTransparencyModifier = 0 -- 1인칭/근접 카메라가 원본에 걸어 둔 값이 따라오지 않게 한다
	return clone
end

local function buildRig(cache: Cache): Rig?
	local sources = collectSources(cache.character)
	if #sources == 0 then
		return nil
	end
	local model = Instance.new("Model")
	model.Name = "InkAfterimage"
	local parts: { BasePart } = {}
	local kept: { BasePart } = {}
	for _, source in sources do
		local clone = clonePart(source)
		if clone then
			clone.Parent = model
			table.insert(parts, clone)
			table.insert(kept, source)
		end
	end
	if #parts == 0 then
		model:Destroy()
		return nil
	end
	model.Parent = InkFx.GetFolder()
	cache.rigCount += 1
	return {
		model = model,
		parts = parts,
		sources = kept,
		generation = cache.generation,
		inUse = false,
		lastUsed = os.clock(),
	}
end

local function destroyRig(cache: Cache, rig: Rig)
	cache.rigCount = math.max(0, cache.rigCount - 1)
	rig.model:Destroy()
end

------------------------------------------------------------------------------
-- 캐릭터별 캐시
------------------------------------------------------------------------------
local sweeping = false

local function disposeCache(cache: Cache)
	if cache.disposed then
		return
	end
	cache.disposed = true
	if caches[cache.character] == cache then
		caches[cache.character] = nil
	end
	for _, connection in cache.connections do
		connection:Disconnect()
	end
	table.clear(cache.connections)
	for _, rig in cache.free do
		destroyRig(cache, rig)
	end
	table.clear(cache.free)
	-- 사용 중인 틀은 반납될 때 지워진다(Release에서 disposed 확인)
end

-- 오래 안 쓴 틀을 주기적으로 정리한다. 캐시가 하나도 없으면 스스로 멈춘다
local function startSweeper()
	if sweeping then
		return
	end
	sweeping = true
	task.spawn(function()
		while next(caches) ~= nil do
			task.wait(5)
			local now = os.clock()
			local idleLimit = Config.Afterimage.IdleRigSeconds
			for character, cache in caches do
				if not character:IsDescendantOf(Workspace) then
					disposeCache(cache)
				else
					-- 오래 쉰 틀을 지우되, 지금 구성과 맞는 틀은 KeepWarmRigs개까지 남겨 둔다
					local keep = math.max(0, Config.Afterimage.KeepWarmRigs)
					for i = #cache.free, 1, -1 do
						local rig = cache.free[i]
						local stale = rig.generation ~= cache.generation or not rig.model.Parent
						if stale then
							table.remove(cache.free, i)
							destroyRig(cache, rig)
						elseif keep > 0 then
							keep -= 1
						elseif now - rig.lastUsed > idleLimit then
							table.remove(cache.free, i)
							destroyRig(cache, rig)
						end
					end
				end
			end
		end
		sweeping = false
	end)
end

local function getCache(character: Model): Cache
	local cache = caches[character]
	if cache then
		return cache
	end
	local created: Cache = {
		character = character,
		generation = 0,
		free = {},
		rigCount = 0,
		connections = {},
		disposed = false,
	}
	caches[character] = created
	local function onStructureChanged(descendant: Instance)
		if descendant:IsA("BasePart") then
			created.generation += 1 -- 파츠 구성이 바뀜: 기존 틀은 다음에 찍을 때 버린다
		end
	end
	table.insert(created.connections, character.DescendantAdded:Connect(onStructureChanged))
	table.insert(created.connections, character.DescendantRemoving:Connect(onStructureChanged))
	startSweeper()
	return created
end

local function acquireRig(cache: Cache): Rig?
	while #cache.free > 0 do
		local rig = table.remove(cache.free) :: Rig
		if rig.generation == cache.generation and rig.model.Parent then
			rig.inUse = true
			return rig
		end
		destroyRig(cache, rig)
	end
	if cache.rigCount >= Config.Afterimage.MaxRigsPerCharacter then
		return nil
	end
	local rig = buildRig(cache)
	if rig then
		rig.inUse = true
	end
	return rig
end

------------------------------------------------------------------------------
-- 보일링 획
------------------------------------------------------------------------------
local function placeBoilStroke(handle: any, unit: any)
	local cfg = Config.Afterimage
	local parts: { BasePart } = handle.rig.parts
	local part = parts[rng:NextInteger(1, #parts)]
	local size = part.Size
	-- 파츠 표면 근처의 임의 지점에서, 대쉬 반대 방향으로 삐져나가는 짧은 획
	local localPoint = Vector3.new(
		rng:NextNumber(-0.5, 0.5) * size.X,
		rng:NextNumber(-0.5, 0.5) * size.Y,
		rng:NextNumber(-0.5, 0.5) * size.Z
	) * 1.15
	local from = part.CFrame:PointToWorldSpace(localPoint)
	local direction = -handle.direction + rng:NextUnitVector() * cfg.BoilSpread
	if direction.Magnitude < 1e-3 then
		direction = rng:NextUnitVector()
	end
	local length = rng:NextNumber(cfg.BoilLength.Min, cfg.BoilLength.Max)
	local width = rng:NextNumber(cfg.BoilWidth.Min, cfg.BoilWidth.Max)
	InkFx.SetBeam(
		unit,
		from,
		from + direction.Unit * length,
		width,
		width * 0.25,
		handle.strokeColor,
		handle.transparency,
		handle.strokeTexture,
		true,
		0
	)
end

------------------------------------------------------------------------------
-- 공개 API
------------------------------------------------------------------------------
--[[
	현재 포즈를 잔상으로 찍는다.
	  offset    : 찍을 위치 보정(월드 좌표). 본인 캐릭터는 0, 남의 캐릭터는 예측 경로와의 차이
	  direction : 대쉬 방향(보일링 획이 뒤로 흩날리는 기준)
	  inverted  : true면 흰 실루엣 + 검은 테두리
	  strokes   : 주변 먹 획 개수
	돌려주는 값: 잔상 핸들(없으면 nil — 풀이 가득 찼거나 찍을 파츠가 없음)
]]
function Afterimage.Capture(character: Model, offset: Vector3, direction: Vector3, inverted: boolean, strokes: number): any
	local cfg = Config.Afterimage
	local cache = getCache(character)
	local rig = acquireRig(cache)
	if not rig then
		return nil
	end
	rig.lastUsed = os.clock()

	local bodyColor = if inverted then Config.Colors.Paper else Config.Colors.Ink
	local lineColor = if inverted then Config.Colors.Ink else Config.Colors.Paper
	local material = if inverted then cfg.InvertMaterial else cfg.Material
	local transparency = cfg.FadeStages[1] or 0

	for index, part in rig.parts do
		local source = rig.sources[index]
		if source.Parent then
			if part.Size ~= source.Size then
				part.Size = source.Size
			end
			part.CFrame = source.CFrame + offset
			part.Color = bodyColor
			part.Material = material
			part.Transparency = transparency
		else
			part.Transparency = 1
		end
	end

	local handle = {
		rig = rig,
		cache = cache,
		direction = direction,
		inverted = inverted,
		transparency = transparency,
		strokeColor = bodyColor,
		strokeTexture = Config.ResolveAsset(Config.Textures.BrushTail),
		highlight = nil :: Highlight?,
		strokes = {} :: { any },
		released = false,
	}

	if cfg.Outline then
		local highlight = acquireHighlight()
		if highlight then
			highlight.Adornee = rig.model
			highlight.OutlineColor = lineColor
			highlight.OutlineTransparency = transparency
			highlight.FillTransparency = 1
			highlight.Enabled = true
			handle.highlight = highlight
		end
	end

	for _ = 1, math.max(0, strokes) do
		local unit = InkFx.AcquireBeam()
		if not unit then
			break
		end
		table.insert(handle.strokes, unit)
		placeBoilStroke(handle, unit)
	end

	return handle
end

-- 투명도 단계를 바꾼다(스텝 클럭 틱에서만 호출)
function Afterimage.SetTransparency(handle: any, transparency: number)
	if handle.released then
		return
	end
	handle.transparency = transparency
	for _, part in handle.rig.parts do
		if part.Transparency < 1 then
			part.Transparency = transparency
		end
	end
	local highlight: Highlight? = handle.highlight
	if highlight then
		highlight.OutlineTransparency = transparency
	end
	for _, unit in handle.strokes do
		InkFx.SetBeamTransparency(unit, transparency)
	end
end

-- 보일링: 주변 먹 획의 위치·방향만 다시 뽑는다(스텝 클럭 틱에서만 호출)
function Afterimage.Boil(handle: any)
	if handle.released then
		return
	end
	for _, unit in handle.strokes do
		placeBoilStroke(handle, unit)
	end
end

-- 실루엣 파츠들의 현재 위치(먹이 흩어지는 지점을 고를 때 쓴다)
function Afterimage.GetPartPositions(handle: any): { Vector3 }
	local positions = {}
	if handle.released then
		return positions
	end
	for _, part in handle.rig.parts do
		if part.Transparency < 1 then
			table.insert(positions, part.Position)
		end
	end
	return positions
end

-- 잔상을 지우고 부품을 풀에 돌려준다. 여러 번 불러도 안전하다
function Afterimage.Release(handle: any)
	if not handle or handle.released then
		return
	end
	handle.released = true
	for _, unit in handle.strokes do
		InkFx.ReleaseBeam(unit)
	end
	table.clear(handle.strokes)
	releaseHighlight(handle.highlight)
	handle.highlight = nil

	local rig: Rig = handle.rig
	local cache: Cache = handle.cache
	rig.inUse = false
	rig.lastUsed = os.clock()
	local reusable = not cache.disposed and rig.generation == cache.generation and rig.model.Parent ~= nil
	if reusable then
		for _, part in rig.parts do
			part.Transparency = 1
		end
		table.insert(cache.free, rig)
	else
		destroyRig(cache, rig)
	end
end

-- 잔상 틀을 하나 미리 만들어 둔다(첫 대쉬에서 복제하느라 끊기는 것을 줄인다). 화면에는 아무것도 보이지 않는다
function Afterimage.Prewarm(character: Model)
	local cache = getCache(character)
	-- 쉬고 있는 틀 중 지금 구성과 맞는 것만 센다
	local ready = 0
	for _, rig in cache.free do
		if rig.generation == cache.generation and rig.model.Parent then
			ready += 1
		end
	end
	local target = math.min(math.max(1, Config.Afterimage.KeepWarmRigs), Config.Afterimage.MaxRigsPerCharacter)
	if ready >= target or cache.rigCount >= Config.Afterimage.MaxRigsPerCharacter then
		return
	end
	local rig = buildRig(cache)
	if rig then
		table.insert(cache.free, rig)
	end
	-- 한 프레임에 하나씩만 만든다
	if ready + 1 < target then
		task.delay(0.1, function()
			if not cache.disposed and character:IsDescendantOf(Workspace) then
				Afterimage.Prewarm(character)
			end
		end)
	end
end

-- 현재 상태(디버그/테스트용)
function Afterimage.GetStats()
	local rigTotal, rigFree, characters = 0, 0, 0
	for _, cache in caches do
		characters += 1
		rigTotal += cache.rigCount
		rigFree += #cache.free
	end
	return {
		characters = characters,
		rigs = rigTotal,
		freeRigs = rigFree,
		highlights = #highlights,
		freeHighlights = #freeHighlights,
	}
end

return Afterimage
