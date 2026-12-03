--[[
	묵영보 — 먹 이펙트 부품 풀 (ModuleScript, 클라이언트 전용)
	위치: ReplicatedStorage > MukYeongBo > InkFx

	풀링하는 부품
	  Sprite     : 먹방울·흰 반짝임 1개(BillboardGui). 위치·방향은 스텝 클럭 틱에서만 바꾼다
	  Flipbook   : 4x4 플립북 파티클 1회 재생(ParticleEmitter). 프레임 보간 없이 낮은 프레임률로 넘어간다
	  Beam       : 붓획 마디(물결치게 휠 수 있다) / 잔상 주변 보일링 획
	  GroundMark : 바닥 먹 자국(데칼, 텍스처가 없으면 검은 원판)
	  Sound      : 3D 효과음

	렌더링 규칙
	  - 검정 요소는 LightEmission = 0 (가산 블렌딩이면 검정이 안 보인다)
	  - 흑/백 모두 LightInfluence = 0 (조명에 물들지 않게)
	  - 텍스처는 '흰색+알파'이고 색은 Color 속성으로 입힌다
	  - 텍스처 ID가 비어 있으면 기본 도형으로 대신 그린다

	풀이 상한에 닿으면 Acquire가 nil을 돌려주고, 호출한 쪽은 그 요소만 생략한다.
]]

local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(script.Parent.Config)
local DashSolver = require(script.Parent.DashSolver)
local StepClock = require(script.Parent.StepClock)

local InkFx = {}

local FLIPBOOK_FRAMES = 16

local folder: Folder? = nil
local anchor: Part? = nil

type Pool = { free: { any }, total: number, max: number, create: () -> any }
local pools: { [string]: Pool } = {}

------------------------------------------------------------------------------
-- 이펙트 폴더 / 기준 파트
------------------------------------------------------------------------------
local function resetPools()
	for _, pool in pools do
		table.clear(pool.free)
		pool.total = 0
	end
end

-- 이펙트가 들어가는 폴더와, 어태치먼트를 붙여 둘 보이지 않는 기준 파트를 준비한다.
-- 누가 폴더를 지워 버렸다면 풀을 비우고 새로 만든다.
local function ensureRoot(): (Folder, Part)
	if folder and folder.Parent and anchor and anchor.Parent then
		return folder, anchor
	end
	local stale = folder
	if stale then
		pcall(function()
			stale:Destroy()
		end)
	end
	resetPools()

	local newFolder = Instance.new("Folder")
	newFolder.Name = DashSolver.FX_FOLDER_NAME

	local newAnchor = Instance.new("Part")
	newAnchor.Name = "Anchor"
	newAnchor.Anchored = true
	newAnchor.CanCollide = false
	newAnchor.CanQuery = false
	newAnchor.CanTouch = false
	newAnchor.CastShadow = false
	newAnchor.Transparency = 1
	newAnchor.Size = Vector3.new(1, 1, 1)
	newAnchor.CFrame = CFrame.new(0, 0, 0)
	newAnchor.Parent = newFolder

	newFolder.Parent = Workspace
	folder = newFolder
	anchor = newAnchor
	return newFolder, newAnchor
end

function InkFx.GetFolder(): Folder
	local currentFolder = ensureRoot()
	return currentFolder
end

------------------------------------------------------------------------------
-- 풀 공통
------------------------------------------------------------------------------
local function definePool(name: string, max: number, create: () -> any)
	pools[name] = { free = {}, total = 0, max = max, create = create }
end

local function acquire(name: string): any
	ensureRoot()
	local pool = pools[name]
	local count = #pool.free
	if count > 0 then
		local unit = pool.free[count]
		pool.free[count] = nil
		unit.inUse = true
		return unit
	end
	if pool.total >= pool.max then
		return nil
	end
	pool.total += 1
	local unit = pool.create()
	unit.inUse = true
	return unit
end

local function release(name: string, unit: any)
	if not unit or not unit.inUse then
		return -- 이중 반납 방지
	end
	unit.inUse = false
	local pool = pools[name]
	-- 폴더가 지워져 풀이 초기화된 뒤에 돌아온 옛 부품은 버린다
	if unit.root and unit.root.Parent then
		table.insert(pool.free, unit)
	end
end

------------------------------------------------------------------------------
-- 성능 배율 (모바일·저사양에서 파티클 양을 줄인다)
------------------------------------------------------------------------------
local cachedScale = 1
local cachedScaleAt = -math.huge

function InkFx.GetQualityScale(): number
	local now = os.clock()
	if now - cachedScaleAt < 5 then
		return cachedScale
	end
	cachedScaleAt = now
	local perf = Config.Performance
	local scale = 1
	if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then
		scale *= perf.MobileScale
	end
	local ok, level = pcall(function()
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel
	end)
	if ok and level ~= Enum.SavedQualitySetting.Automatic and level.Value <= perf.LowQualityLevel then
		scale *= perf.LowQualityScale
	end
	cachedScale = math.clamp(scale, 0.1, 1)
	return cachedScale
end

------------------------------------------------------------------------------
-- Sprite : 먹방울
------------------------------------------------------------------------------
definePool("Sprite", Config.Performance.MaxSprites, function()
	local _, anchorPart = ensureRoot()

	local attachment = Instance.new("Attachment")
	attachment.Name = "InkDrop"

	local gui = Instance.new("BillboardGui")
	gui.Name = "Gui"
	gui.Size = UDim2.fromScale(1, 1)
	gui.LightInfluence = 0
	gui.AlwaysOnTop = false
	gui.ClipsDescendants = false
	gui.Active = false
	gui.ResetOnSpawn = false
	gui.MaxDistance = Config.Performance.MaxViewDistance
	gui.Enabled = false

	local image = Instance.new("ImageLabel")
	image.Name = "Image"
	image.BackgroundTransparency = 1
	image.BorderSizePixel = 0
	image.AnchorPoint = Vector2.new(0.5, 0.5)
	image.Position = UDim2.fromScale(0.5, 0.5)
	image.Size = UDim2.fromScale(1, 1)
	image.ScaleType = Enum.ScaleType.Fit
	image.Visible = false
	image.Parent = gui

	-- 텍스처가 없을 때 쓰는 기본 도형(원)
	local dot = Instance.new("Frame")
	dot.Name = "Dot"
	dot.BorderSizePixel = 0
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.Position = UDim2.fromScale(0.5, 0.5)
	dot.Size = UDim2.fromScale(0.62, 0.62)
	dot.Visible = false
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = dot
	dot.Parent = gui

	gui.Parent = attachment
	attachment.Parent = anchorPart

	return { root = attachment, attachment = attachment, gui = gui, image = image, dot = dot, inUse = false }
end)

-- 먹방울을 하나 꺼내 배치한다. texture가 ""이면 원으로 그린다.
function InkFx.AcquireSprite(position: Vector3, size: number, color: Color3, texture: string, rotation: number): any
	local sprite = acquire("Sprite")
	if not sprite then
		return nil
	end
	sprite.attachment.WorldPosition = position
	sprite.gui.Size = UDim2.fromScale(size, size)
	if texture ~= "" then
		sprite.image.Image = texture
		sprite.image.ImageColor3 = color
		sprite.image.ImageTransparency = 0
		sprite.image.Rotation = rotation
		sprite.image.Visible = true
		sprite.dot.Visible = false
	else
		sprite.dot.BackgroundColor3 = color
		sprite.dot.BackgroundTransparency = 0
		sprite.dot.Visible = true
		sprite.image.Visible = false
	end
	sprite.gui.Enabled = true
	return sprite
end

function InkFx.MoveSprite(sprite: any, position: Vector3)
	sprite.attachment.WorldPosition = position
end

-- 그림을 화면에서 돌린다(도). 기본 도형(원)에는 영향이 없다
function InkFx.SetSpriteRotation(sprite: any, rotation: number)
	sprite.image.Rotation = rotation
end

function InkFx.SetSpriteSize(sprite: any, size: number)
	sprite.gui.Size = UDim2.fromScale(size, size)
end

function InkFx.ReleaseSprite(sprite: any)
	if sprite and sprite.inUse then
		sprite.gui.Enabled = false
		release("Sprite", sprite)
	end
end

------------------------------------------------------------------------------
-- Flipbook : 4x4 플립북 파티클 (먹 튀김 / 먹 번짐)
------------------------------------------------------------------------------
definePool("Flipbook", Config.Performance.MaxEmitters, function()
	local _, anchorPart = ensureRoot()

	local attachment = Instance.new("Attachment")
	attachment.Name = "InkFlipbook"

	local emitter = Instance.new("ParticleEmitter")
	emitter.Name = "Emitter"
	emitter.Enabled = false
	emitter.Rate = 0
	emitter.Speed = NumberRange.new(0) -- 제자리에서 플립북만 재생한다(부드럽게 움직이는 요소 없음)
	emitter.Acceleration = Vector3.zero
	emitter.Drag = 0
	emitter.RotSpeed = NumberRange.new(0)
	emitter.SpreadAngle = Vector2.zero
	emitter.VelocityInheritance = 0
	emitter.LockedToPart = false
	emitter.Orientation = Enum.ParticleOrientation.FacingCamera
	emitter.LightEmission = 0 -- 검정이 보이려면 반드시 0 (가산 블렌딩 금지)
	emitter.LightInfluence = 0 -- 조명 영향 차단
	emitter.Brightness = 1
	emitter.Transparency = NumberSequence.new(0) -- 페이드는 플립북 그림 자체가 담당한다
	emitter.Squash = NumberSequence.new(0)
	emitter.ZOffset = 0
	emitter.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
	emitter.FlipbookMode = Enum.ParticleFlipbookMode.Loop -- Loop + 낮은 FlipbookFramerate (OneShot은 Framerate가 무시된다)
	emitter.FlipbookStartRandom = false
	emitter.FlipbookBlendFrames = false -- 프레임 사이 크로스페이드 금지: 뚝뚝 끊기게
	emitter.Parent = attachment
	attachment.Parent = anchorPart

	return { root = attachment, attachment = attachment, emitter = emitter, fresh = true, inUse = false }
end)

-- 플립북을 한 번 재생한다. 돌려주는 값: 부품, 재생이 끝나는 데 걸리는 틱 수.
-- 부품은 그 틱 수가 지난 뒤 ReleaseFlipbook으로 반납해야 한다.
function InkFx.EmitFlipbook(position: Vector3, texture: string, size: number, color: Color3, rotation: number): (any, number)
	if texture == "" then
		return nil, 0
	end
	local unit = acquire("Flipbook")
	if not unit then
		return nil, 0
	end
	local fps = StepClock.GetFps()
	local emitter: ParticleEmitter = unit.emitter
	unit.attachment.WorldPosition = position
	emitter.Texture = texture
	emitter.Color = ColorSequence.new(color)
	emitter.Size = NumberSequence.new(size)
	emitter.Rotation = NumberRange.new(rotation)
	emitter.FlipbookFramerate = NumberRange.new(fps) -- 스텝 클럭과 같은 프레임률
	-- 16프레임을 정확히 한 바퀴만: 마지막 프레임 도중에 수명이 끝나 첫 프레임으로 되감기지 않는다
	emitter.Lifetime = NumberRange.new((FLIPBOOK_FRAMES - 0.5) / fps)
	emitter.TimeScale = StepClock.GetTimeScale()
	if unit.fresh then
		-- 방금 만든 이미터는 같은 프레임의 Emit이 무시될 수 있어 다음 프레임에 쏜다(Prewarm을 했다면 이 길은 거의 타지 않는다)
		unit.fresh = false
		task.delay(0, function()
			if unit.inUse then
				emitter:Emit(1)
			end
		end)
	else
		emitter:Emit(1)
	end
	return unit, FLIPBOOK_FRAMES + 1
end

-- 재생 중인 플립북을 멈추거나 다시 흐르게 한다(히트스톱).
-- ParticleEmitter.TimeScale: 0이면 그 자리에서 멈추고, 1이면 보통 빠르기(공식 문서).
function InkFx.SetFlipbookPaused(unit: any, paused: boolean)
	if unit and unit.inUse then
		unit.emitter.TimeScale = if paused then 0 else StepClock.GetTimeScale()
	end
end

function InkFx.ReleaseFlipbook(unit: any)
	if unit and unit.inUse then
		unit.emitter:Clear()
		release("Flipbook", unit)
	end
end

------------------------------------------------------------------------------
-- Beam : 붓획 마디 / 보일링 획
------------------------------------------------------------------------------
definePool("Beam", Config.Performance.MaxBeams, function()
	local _, anchorPart = ensureRoot()

	local a0 = Instance.new("Attachment")
	a0.Name = "InkStrokeA"
	local a1 = Instance.new("Attachment")
	a1.Name = "InkStrokeB"

	local beam = Instance.new("Beam")
	beam.Name = "InkStroke"
	beam.Enabled = false
	beam.Attachment0 = a0
	beam.Attachment1 = a1
	beam.Segments = 1 -- 직선 마디
	beam.CurveSize0 = 0
	beam.CurveSize1 = 0
	beam.FaceCamera = true
	beam.LightEmission = 0 -- 검정이 보이려면 반드시 0
	beam.LightInfluence = 0 -- 조명 영향 차단
	beam.Brightness = 1
	beam.TextureMode = Enum.TextureMode.Stretch
	beam.TextureLength = 1 -- 마디 하나에 텍스처 한 장
	beam.TextureSpeed = 0
	a0.Parent = anchorPart
	a1.Parent = anchorPart
	beam.Parent = anchorPart

	return { root = a0, a0 = a0, a1 = a1, beam = beam, inUse = false }
end)

function InkFx.AcquireBeam(): any
	return acquire("Beam")
end

-- 획 하나를 배치한다. from이 텍스처의 왼쪽(머리 쪽), to가 오른쪽(꼬리 쪽).
-- texture가 ""이면 단색 띠로 그려진다.
function InkFx.SetBeam(unit: any, from: Vector3, to: Vector3, widthFrom: number, widthTo: number, color: Color3, transparency: number, texture: string, faceCamera: boolean, zOffset: number)
	local beam: Beam = unit.beam
	if Config.Stroke.FlipTexture then
		from, to = to, from
		widthFrom, widthTo = widthTo, widthFrom
	end
	unit.a0.WorldPosition = from
	unit.a1.WorldPosition = to
	beam.Width0 = widthFrom
	beam.Width1 = widthTo
	beam.Color = ColorSequence.new(color)
	beam.Transparency = NumberSequence.new(transparency)
	beam.Texture = texture
	beam.FaceCamera = faceCamera
	beam.ZOffset = zOffset
	-- 기본은 곧은 획. 휘게 하려면 이어서 SetBeamCurve를 부른다
	beam.CurveSize0 = 0
	beam.CurveSize1 = 0
	beam.Segments = 1
	beam.Enabled = true
end

-- xAxis를 X축(오른쪽)으로 하는 좌표계
local function axisFrame(position: Vector3, xAxis: Vector3): CFrame
	local reference = if math.abs(xAxis.Y) > 0.95 then Vector3.xAxis else Vector3.yAxis
	local zAxis = xAxis:Cross(reference).Unit
	return CFrame.fromMatrix(position, xAxis, zAxis:Cross(xAxis).Unit, zAxis)
end

-- SetBeam으로 배치한 획을 휘게 한다(3차 베지어).
--   tangentFrom / tangentTo : 양 끝에서 획이 나아가는 방향(단위 벡터)
--   curveFrom / curveTo     : 양 끝에서 제어점까지의 거리(스터드)
-- Beam의 제어점 규칙(공식 문서):
--   P1 = Attachment0 위치 + Attachment0의 +X 방향 × CurveSize0
--   P2 = Attachment1 위치 - Attachment1의 +X 방향 × CurveSize1
-- 그래서 두 어태치먼트의 X축을 획이 나아가는 방향으로 돌려 둔다.
function InkFx.SetBeamCurve(unit: any, tangentFrom: Vector3, tangentTo: Vector3, curveFrom: number, curveTo: number, segments: number)
	if Config.Stroke.FlipTexture then
		-- SetBeam이 양 끝을 바꿔 놓았으므로 진행 방향도 뒤집는다
		tangentFrom, tangentTo = -tangentTo, -tangentFrom
		curveFrom, curveTo = curveTo, curveFrom
	end
	local a0: Attachment = unit.a0
	local a1: Attachment = unit.a1
	a0.WorldCFrame = axisFrame(a0.WorldPosition, tangentFrom)
	a1.WorldCFrame = axisFrame(a1.WorldPosition, tangentTo)
	local beam: Beam = unit.beam
	beam.CurveSize0 = curveFrom
	beam.CurveSize1 = curveTo
	beam.Segments = math.clamp(math.round(segments), 2, 40)
end

-- 이미 배치된 획의 양 끝 굵기만 바꾼다(from 쪽, to 쪽)
function InkFx.SetBeamWidths(unit: any, widthFrom: number, widthTo: number)
	if Config.Stroke.FlipTexture then
		widthFrom, widthTo = widthTo, widthFrom
	end
	unit.beam.Width0 = widthFrom
	unit.beam.Width1 = widthTo
end

function InkFx.SetBeamTransparency(unit: any, transparency: number)
	unit.beam.Transparency = NumberSequence.new(transparency)
end

function InkFx.SetBeamTexture(unit: any, texture: string)
	unit.beam.Texture = texture
end

function InkFx.ScaleBeamWidth(unit: any, factor: number)
	unit.beam.Width0 *= factor
	unit.beam.Width1 *= factor
end

function InkFx.ReleaseBeam(unit: any)
	if unit and unit.inUse then
		unit.beam.Enabled = false
		-- 빔은 어태치먼트(root)와 형제라서 따로 살아 있는지 확인한다
		if unit.beam.Parent then
			release("Beam", unit)
		else
			unit.inUse = false
		end
	end
end

------------------------------------------------------------------------------
-- GroundMark : 바닥 먹 자국
------------------------------------------------------------------------------
local function makeFlatPart(name: string): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Massless = true
	part.Material = Enum.Material.SmoothPlastic
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Transparency = 1
	return part
end

definePool("GroundMark", Config.Performance.MaxGroundMarks, function()
	local currentFolder = ensureRoot()

	local holder = Instance.new("Model")
	holder.Name = "InkGroundMark"

	-- 데칼을 얹는 보이지 않는 판
	local plate = makeFlatPart("Plate")
	plate.Size = Vector3.new(1, 0.05, 1)
	local decal = Instance.new("Decal")
	decal.Name = "Ink"
	decal.Face = Enum.NormalId.Top
	decal.Transparency = 1
	decal.Parent = plate
	plate.Parent = holder

	-- 텍스처가 없을 때 쓰는 기본 도형(검은 원판)
	local disc = makeFlatPart("Disc")
	disc.Shape = Enum.PartType.Cylinder
	disc.Size = Vector3.new(0.05, 1, 1)
	disc.Parent = holder

	holder.Parent = currentFolder

	return { root = holder, plate = plate, decal = decal, disc = disc, useDisc = false, inUse = false }
end)

--[[
	바닥 자국을 깐다.
	  position : 바닥 위의 점
	  normal   : 바닥 법선
	  forward  : 텍스처의 '위쪽'이 향할 방향(바닥면에 투영해서 쓴다)
]]
function InkFx.PlaceGroundMark(position: Vector3, normal: Vector3, forward: Vector3, size: number, color: Color3, transparency: number, texture: string): any
	local unit = acquire("GroundMark")
	if not unit then
		return nil
	end
	local up = normal.Unit
	local look = forward - up * forward:Dot(up)
	if look.Magnitude < 1e-3 then
		look = up:Cross(Vector3.xAxis)
		if look.Magnitude < 1e-3 then
			look = up:Cross(Vector3.zAxis)
		end
	end
	look = look.Unit
	local right = look:Cross(up)
	local yaw = math.rad(Config.Ground.YawOffset)

	if texture ~= "" then
		unit.useDisc = false
		local plate: Part = unit.plate
		plate.Size = Vector3.new(size, 0.05, size)
		-- X = right, Y = 법선, -Z = look
		plate.CFrame = CFrame.fromMatrix(position + up * 0.03, right, up) * CFrame.Angles(0, yaw, 0)
		local decal: Decal = unit.decal
		decal.Texture = texture
		decal.Color3 = color
		decal.Transparency = transparency
		unit.disc.Transparency = 1
	else
		unit.useDisc = true
		local disc: Part = unit.disc
		local diameter = size * 0.42
		disc.Size = Vector3.new(0.05, diameter, diameter)
		-- 원기둥의 축(X)을 바닥 법선에 맞춘다
		disc.CFrame = CFrame.fromMatrix(position + up * 0.03, up, look)
		disc.Color = color
		disc.Transparency = transparency
		unit.decal.Transparency = 1
	end
	return unit
end

function InkFx.SetGroundMarkTransparency(unit: any, transparency: number)
	if unit.useDisc then
		unit.disc.Transparency = transparency
	else
		unit.decal.Transparency = transparency
	end
end

function InkFx.ReleaseGroundMark(unit: any)
	if unit and unit.inUse then
		unit.decal.Transparency = 1
		unit.disc.Transparency = 1
		release("GroundMark", unit)
	end
end

------------------------------------------------------------------------------
-- Sound
------------------------------------------------------------------------------
definePool("Sound", Config.Performance.MaxSounds, function()
	local _, anchorPart = ensureRoot()
	local attachment = Instance.new("Attachment")
	attachment.Name = "InkSound"
	local sound = Instance.new("Sound")
	sound.Name = "Sound"
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.Parent = attachment
	attachment.Parent = anchorPart
	return { root = attachment, attachment = attachment, sound = sound, inUse = false }
end)

function InkFx.PlaySound(id: any, position: Vector3)
	local soundId = Config.ResolveAsset(id)
	if soundId == "" then
		return
	end
	local unit = acquire("Sound")
	if not unit then
		return
	end
	local sound: Sound = unit.sound
	unit.attachment.WorldPosition = position
	sound.SoundId = soundId
	sound.Volume = Config.Sounds.Volume
	sound.RollOffMaxDistance = Config.Sounds.RollOffMaxDistance
	sound.PlaybackSpeed = 1
	sound.TimePosition = 0
	sound:Play()
	task.delay(6, function()
		if unit.inUse then
			sound:Stop()
			release("Sound", unit)
		end
	end)
end

------------------------------------------------------------------------------
-- 보조
------------------------------------------------------------------------------
-- 발밑 바닥을 찾는다. 없으면 nil (공중)
function InkFx.FindGround(position: Vector3, maxDistance: number): RaycastResult?
	return Workspace:Raycast(position, Vector3.new(0, -maxDistance, 0), DashSolver.BuildRaycastParams())
end

-- 디버그용 표시(흰 선/점). seconds 뒤에 스스로 지워진다. 풀을 쓰지 않는 임시 물체다.
function InkFx.DebugMarker(from: Vector3, to: Vector3?, seconds: number)
	local currentFolder = ensureRoot()
	local part = Instance.new("Part")
	part.Name = "DebugPath"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.Color = Config.Colors.Paper
	if to then
		local length = (to - from).Magnitude
		part.Size = Vector3.new(0.12, 0.12, math.max(length, 0.05))
		if length > 1e-3 then
			part.CFrame = CFrame.lookAt((from + to) * 0.5, to)
		else
			part.CFrame = CFrame.new(from)
		end
	else
		part.Shape = Enum.PartType.Ball
		part.Size = Vector3.new(0.5, 0.5, 0.5)
		part.CFrame = CFrame.new(from)
	end
	part.Parent = currentFolder
	task.delay(seconds, function()
		part:Destroy()
	end)
end

-- 자주 쓰는 부품을 미리 만들어 둔다(첫 대쉬에서 한꺼번에 만드느라 끊기는 것을 줄인다)
function InkFx.Prewarm()
	local plan = { Flipbook = 4, Sprite = 40, Beam = 24, GroundMark = 4 }
	for name, count in plan do
		local pool = pools[name]
		local made = {}
		for _ = 1, math.min(count, pool.max) - pool.total do
			local unit = acquire(name)
			if not unit then
				break
			end
			table.insert(made, unit)
		end
		for _, unit in made do
			if name == "Flipbook" then
				unit.fresh = false
			end
			release(name, unit)
		end
	end
end

-- 현재 풀 상태(디버그/테스트용): { 이름 = { total = 만든 수, free = 쉬는 수 } }
function InkFx.GetPoolStats()
	local stats = {}
	for name, pool in pools do
		stats[name] = { total = pool.total, free = #pool.free }
	end
	return stats
end

return InkFx
