--[[
	묵영보(墨影步) — 대쉬 VFX 본체 (ModuleScript, 클라이언트 전용)
	위치: ReplicatedStorage > MukYeongBo > DashVFX

	사용법
	  local DashVFX = require(ReplicatedStorage.MukYeongBo.DashVFX)
	  DashVFX.Play(character, startPos, endPos, { isLocal = true })

	  character : 대쉬하는 캐릭터 모델 (R6 / R15)
	  startPos  : 출발 시 HumanoidRootPart 위치
	  endPos    : 도착 예정 HumanoidRootPart 위치
	  options   : isLocal   = 내 캐릭터면 true (실제 위치를 따라가고, 카메라 FOV 펀치를 준다)
	              duration  = 외부 대쉬의 이동 시간(초). 주면 타임라인을 그 길이에 맞춘다
	              direction = 이동 거리가 0에 가까울 때 쓸 방향(수평 단위 벡터)

	한 번의 대쉬 = 세션 1개. 세션은 스텝 클럭의 틱에서만 화면을 바꾼다.
	  0틱            출발: 캐릭터 숨김, 먹 튀김(첫 칸부터 크게), 바닥 붓 자국, FOV 펀치, 첫 잔상
	  이동 구간      틱마다 붓획 한 마디 + 먹방울. 잔상은 거리 간격으로(한 틱에 여러 장도) 찍힌다
	  도착 틱        흰 반전 컷 + 먹 튀김 + 카메라 펀치(조임·밀림)
	  히트스톱       Config.Impact.HitStopTicks 틱 동안 이 대쉬의 화면이 그대로 멈춘다
	  그 다음 틱     본체가 결정 포즈로 등장(반전 컷은 바로 치운다). 남은 잔상은 단계적으로 걷힘
	  잔향 구간      붓획과 바닥 자국이 계단식으로 마름

	이 모듈에서 매 프레임 부드럽게 움직이는 것은 카메라(FOV·밀림)뿐이다(카메라는 끊기면 안 되므로).
	몸의 자세(결정 포즈)는 Pose 모듈이 맡는다.
]]

local ContentProvider = game:GetService("ContentProvider")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(script.Parent.Config)
local StepClock = require(script.Parent.StepClock)
local DashSolver = require(script.Parent.DashSolver)
local Appearance = require(script.Parent.Appearance)
local Afterimage = require(script.Parent.Afterimage)
local InkFx = require(script.Parent.InkFx)
local Pose = require(script.Parent.Pose)

local DashVFX = {}

local Session = {}
Session.__index = Session

local UP = Vector3.yAxis
local HARD_END_EXTRA_TICKS = 40 -- 잔향이 끝난 뒤에도 이만큼 지나면 무조건 세션을 정리한다

local rng = Random.new()
local activeSessions: { any } = {}
local preReveal: { [Model]: any } = {} -- 아직 본체를 드러내지 않은 세션(캐릭터당 1개)

------------------------------------------------------------------------------
-- 카메라 FOV 펀치 (본인 전용, 부드럽게 복귀)
------------------------------------------------------------------------------
local fovPunches: { { start: number, duration: number, amount: number } } = {}
local fovApplied = 0
local fovConnection: RBXScriptConnection? = nil

local function updateFov()
	local now = os.clock()
	local target = 0
	for i = #fovPunches, 1, -1 do
		local punch = fovPunches[i]
		local x = (now - punch.start) / punch.duration
		if x >= 1 then
			table.remove(fovPunches, i)
		else
			target += punch.amount * (1 - x) * (1 - x)
		end
	end
	-- 더한 만큼만 되돌리는 방식이라, 다른 스크립트가 FOV를 바꿔도 그 값을 덮어쓰지 않는다
	-- FOV가 한계(1~120)에 걸려 실제로는 덜 바뀐 경우를 대비해, 실제로 바뀐 양만 기록한다
	local camera = Workspace.CurrentCamera
	if camera then
		local before = camera.FieldOfView
		camera.FieldOfView = before + (target - fovApplied)
		fovApplied += camera.FieldOfView - before
	end
	if #fovPunches == 0 and fovConnection then
		fovConnection:Disconnect()
		fovConnection = nil
	end
end

local function punchFov(amount: number, recover: number)
	if amount == 0 then
		return
	end
	table.insert(fovPunches, {
		start = os.clock(),
		duration = math.max(0.05, recover) / StepClock.GetTimeScale(),
		amount = amount,
	})
	if not fovConnection then
		fovConnection = RunService.RenderStepped:Connect(updateFov)
	end
	updateFov()
end

------------------------------------------------------------------------------
-- 카메라 밀림 (본인 전용, 부드럽게 가라앉는다). 떨림은 Config.Camera.ArriveShake 가 0이라 기본으로는 없다
-- Humanoid.CameraOffset 을 쓴다: 카메라 대상이 이 휴머노이드일 때 대상 위치에 더해지는 값이고,
-- HumanoidRootPart 의 방향을 기준으로 한 물체 공간 값이다(공식 문서).
-- FOV와 같은 방식으로 '더한 만큼만' 되돌리므로 다른 스크립트가 넣어 둔 CameraOffset 을 덮어쓰지 않는다.
------------------------------------------------------------------------------
local shakes: { { start: number, duration: number, kick: Vector3, amplitude: number, frequency: number, phaseX: number, phaseY: number } } = {}
local shakeHumanoid: Humanoid? = nil
local shakeApplied = Vector3.zero
local shakeConnection: RBXScriptConnection? = nil

local function updateShake()
	local humanoid = shakeHumanoid
	if not humanoid or not humanoid.Parent then
		-- 캐릭터가 사라졌다: 되돌릴 대상이 없으므로 기록만 지운다
		table.clear(shakes)
		shakeHumanoid = nil
		shakeApplied = Vector3.zero
	else
		local now = os.clock()
		local target = Vector3.zero
		for i = #shakes, 1, -1 do
			local shake = shakes[i]
			local x = (now - shake.start) / shake.duration
			if x >= 1 then
				table.remove(shakes, i)
			else
				local falloff = (1 - x) * (1 - x)
				local angle = (now - shake.start) * shake.frequency * 2 * math.pi
				target += shake.kick * (falloff * (1 - x)) -- 한 번 확 밀렸다가 돌아온다
				target += Vector3.new(math.sin(angle + shake.phaseX), math.sin(angle * 1.37 + shake.phaseY), 0) * (shake.amplitude * falloff)
			end
		end
		humanoid.CameraOffset += target - shakeApplied
		shakeApplied = target
	end
	if #shakes == 0 and shakeConnection then
		shakeConnection:Disconnect()
		shakeConnection = nil
	end
end

-- direction: 대쉬 방향(월드). 카메라가 그쪽으로 밀렸다가 돌아오며 흔들린다
local function punchCamera(humanoid: Humanoid, root: BasePart, direction: Vector3)
	local cfg = Config.Camera
	local timeScale = StepClock.GetTimeScale()
	if cfg.ArriveKick == 0 and cfg.ArriveShake == 0 then
		return
	end
	if shakeHumanoid ~= humanoid then
		-- 캐릭터가 바뀌었다(리스폰): 이전 기록은 버린다
		table.clear(shakes)
		shakeHumanoid = humanoid
		shakeApplied = Vector3.zero
	end
	table.insert(shakes, {
		start = os.clock(),
		duration = math.max(0.05, cfg.ShakeDuration) / timeScale,
		kick = root.CFrame:VectorToObjectSpace(direction) * cfg.ArriveKick,
		amplitude = cfg.ArriveShake,
		frequency = math.max(1, cfg.ShakeFrequency) * timeScale,
		phaseX = rng:NextNumber(0, 2 * math.pi),
		phaseY = rng:NextNumber(0, 2 * math.pi),
	})
	if not shakeConnection then
		shakeConnection = RunService.RenderStepped:Connect(updateShake)
	end
	updateShake()
end

------------------------------------------------------------------------------
-- 보조
------------------------------------------------------------------------------
local DEFAULT_SILHOUETTE_STAGES = { 0.15, 0.45, 0.75 }

local function ease(x: number): number
	local power = math.max(1, Config.Dash.EaseOutPower)
	return 1 - (1 - math.clamp(x, 0, 1)) ^ power
end

-- Config의 { Min, Max } 범위를 작은 값, 큰 값 순서로 돌려준다(거꾸로 적어도 오류가 나지 않게)
local function orderedRange(range: { Min: number, Max: number }): (number, number)
	local low, high = range.Min, range.Max
	if low > high then
		low, high = high, low
	end
	return low, high
end

local function resolveTextures()
	local textures = Config.Textures
	local resolved: any = {
		splash = Config.ResolveAsset(textures.SplashFlipbook),
		smoke = Config.ResolveAsset(textures.SmokeFlipbook),
		brushFull = Config.ResolveAsset(textures.BrushFull),
		brushHead = Config.ResolveAsset(textures.BrushHead),
		brushBody = Config.ResolveAsset(textures.BrushBody),
		brushTail = Config.ResolveAsset(textures.BrushTail),
		groundRadial = Config.ResolveAsset(textures.GroundRadial),
		groundDirectional = Config.ResolveAsset(textures.GroundDirectional),
		groundBrush = Config.ResolveAsset(textures.GroundBrushMark),
		glint = Config.ResolveAsset(textures.Glint),
		-- 붓획 뒤에 까는 흰 바탕(먹 획 텍스처와 한 장씩 짝을 이룬다)
		white = {
			full = Config.ResolveAsset(textures.BrushWhiteFull),
			head = Config.ResolveAsset(textures.BrushWhiteHead),
			body = Config.ResolveAsset(textures.BrushWhiteBody),
			tail = Config.ResolveAsset(textures.BrushWhiteTail),
		},
		drops = {} :: { string },
	}
	resolved.brush = { full = resolved.brushFull, head = resolved.brushHead, body = resolved.brushBody, tail = resolved.brushTail }
	for _, id in { textures.DropA, textures.DropB, textures.DropC } do
		local drop = Config.ResolveAsset(id)
		if drop ~= "" then
			table.insert(resolved.drops, drop)
		end
	end
	if #resolved.drops == 0 then
		resolved.drops[1] = "" -- 텍스처가 없으면 원으로 그린다
	end
	return resolved
end

------------------------------------------------------------------------------
-- 세션: 생성 / 상태 확인
------------------------------------------------------------------------------
function Session:isCharacterAlive(): boolean
	local character: Model = self.character
	local humanoid: Humanoid = self.humanoid
	local root: BasePart = self.root
	return character.Parent ~= nil
		and character:IsDescendantOf(Workspace)
		and humanoid.Parent ~= nil
		and humanoid.Health > 0
		and root.Parent ~= nil
end

-- 이 틱에 캐릭터가 있어야 할 위치(루트 파트 기준)
function Session:positionAt(tick: number): Vector3
	if self.isLocal then
		local root: BasePart = self.root
		if root.Parent then
			self.lastPosition = root.Position -- 내 캐릭터: 실제 위치를 틱마다 읽는다
		end
		return self.lastPosition
	end
	-- 남의 캐릭터: 위치 동기화가 늦게 오므로 시작/끝 위치로 경로를 계산한다(이동과 같은 감속 곡선)
	local alpha = ease(tick / self.timeline.arriveTick)
	return self.startPos:Lerp(self.endPos, alpha)
end

-- 성능 배율을 반영한 개수(소수 부분은 확률로 반올림)
function Session:scaleCount(count: number): number
	local scaled = math.max(0, count) * self.quality
	local whole = math.floor(scaled)
	if rng:NextNumber() < scaled - whole then
		whole += 1
	end
	return whole
end

function Session:disconnect()
	for _, connection in self.connections do
		connection:Disconnect()
	end
	table.clear(self.connections)
end

function Session:isEmpty(): boolean
	return #self.silhouettes == 0
		and #self.drops == 0
		and #self.glints == 0
		and #self.strokeSegments == 0
		and #self.groundMarks == 0
		and #self.flipbooks == 0
end

------------------------------------------------------------------------------
-- 세션: 먹방울 / 플립북 / 바닥 자국
------------------------------------------------------------------------------
-- 먹방울 그림(머리가 아래쪽)을 화면에서 몇 도 돌려야 날아가는 쪽을 보는지 계산한다.
-- 카메라 뒤에 있거나 화면에서 거의 움직이지 않으면 nil.
local function dropScreenRotation(position: Vector3, velocity: Vector3): number?
	local camera = Workspace.CurrentCamera
	if not camera or velocity.Magnitude < 1e-3 then
		return nil
	end
	local a = camera:WorldToViewportPoint(position)
	local b = camera:WorldToViewportPoint(position + velocity.Unit)
	if a.Z <= 0 or b.Z <= 0 then
		return nil
	end
	local dx, dy = b.X - a.X, b.Y - a.Y
	if dx * dx + dy * dy < 1e-4 then
		return nil
	end
	-- 화면 좌표는 아래쪽이 +Y. 그림의 '아래'가 (dx, dy)를 보게 하는 시계 방향 각도
	return math.deg(math.atan2(-dx, dy)) + Config.Ink.DropRotationOffset
end

-- origins 중 임의 지점에서 먹방울을 count개 튀긴다. bias 방향으로 쏠린다.
function Session:burstDrops(origins: { Vector3 }, count: number, bias: Vector3, originSpread: number)
	local ink = Config.Ink
	local textures: { string } = self.textures.drops
	if #origins == 0 or #textures == 0 then
		return
	end
	-- 범위 값은 스프라이트를 빌리기 전에 미리 정리한다(빌린 뒤 오류가 나면 반납이 빠지므로)
	local sizeMin, sizeMax = orderedRange(ink.DropSize)
	local speedMin, speedMax = orderedRange(ink.DropSpeed)
	local lifeMin, lifeMax = orderedRange(ink.DropLifeTicks)
	lifeMin = math.max(1, math.round(lifeMin))
	lifeMax = math.max(lifeMin, math.round(lifeMax))
	for _ = 1, self:scaleCount(count) do
		local direction = bias + rng:NextUnitVector() * 0.9
		if direction.Magnitude < 1e-3 then
			direction = UP
		end
		local origin = origins[rng:NextInteger(1, #origins)] + rng:NextUnitVector() * originSpread
		local color = if rng:NextNumber() < ink.WhiteDropRatio then Config.Colors.Paper else Config.Colors.Ink
		local velocity = direction.Unit * rng:NextNumber(speedMin, speedMax)
		local rotation = if ink.AlignDrops then dropScreenRotation(origin, velocity) else nil
		local sprite = InkFx.AcquireSprite(
			origin,
			rng:NextNumber(sizeMin, sizeMax),
			color,
			textures[rng:NextInteger(1, #textures)],
			rotation or rng:NextNumber(0, 360)
		)
		if not sprite then
			break -- 풀이 가득 참
		end
		table.insert(self.drops, {
			sprite = sprite,
			position = origin,
			velocity = velocity,
			bornTick = self.tick,
			dieTick = self.tick + rng:NextInteger(lifeMin, lifeMax),
		})
	end
end

-- 먹방울을 한 틱만큼만 옮긴다(틱 사이에는 멈춰 있다)
function Session:updateDrops(tick: number)
	local dt: number = self.timeline.dt
	local gravity = Vector3.new(0, -Config.Ink.DropGravity, 0)
	local align = Config.Ink.AlignDrops
	for i = #self.drops, 1, -1 do
		local drop = self.drops[i]
		if tick >= drop.dieTick then
			InkFx.ReleaseSprite(drop.sprite)
			table.remove(self.drops, i)
		elseif tick > drop.bornTick then
			drop.velocity += gravity * dt
			drop.position += drop.velocity * dt
			InkFx.MoveSprite(drop.sprite, drop.position)
			if align then
				local rotation = dropScreenRotation(drop.position, drop.velocity)
				if rotation then
					InkFx.SetSpriteRotation(drop.sprite, rotation)
				end
			end
		end
	end
end

-- 흰 반짝임을 origin 둘레에 count개 찍는다(제자리에서 틱마다 작아지며 깜빡인다)
function Session:spawnGlints(origin: Vector3, count: number, spread: number)
	local cfg = Config.Glint
	local texture: string = self.textures.glint
	if not cfg.Enabled or texture == "" then
		return
	end
	local sizeMin, sizeMax = orderedRange(cfg.Size)
	local lifeMin, lifeMax = orderedRange(cfg.LifeTicks)
	lifeMin = math.max(1, math.round(lifeMin))
	lifeMax = math.max(lifeMin, math.round(lifeMax))
	for _ = 1, self:scaleCount(count) do
		local size = rng:NextNumber(sizeMin, sizeMax)
		local position = origin + rng:NextUnitVector() * spread * rng:NextNumber(0.3, 1)
		local sprite = InkFx.AcquireSprite(position, size, Config.Colors.Paper, texture, 0)
		if not sprite then
			break -- 풀이 가득 참
		end
		table.insert(self.glints, {
			sprite = sprite,
			size = size,
			bornTick = self.tick,
			dieTick = self.tick + rng:NextInteger(lifeMin, lifeMax),
		})
	end
end

function Session:updateGlints(tick: number)
	for i = #self.glints, 1, -1 do
		local glint = self.glints[i]
		if tick >= glint.dieTick then
			InkFx.ReleaseSprite(glint.sprite)
			table.remove(self.glints, i)
		elseif tick > glint.bornTick then
			local age = (tick - glint.bornTick) / (glint.dieTick - glint.bornTick)
			InkFx.SetSpriteSize(glint.sprite, glint.size * (1 - 0.75 * age))
			InkFx.SetSpriteRotation(glint.sprite, if (tick - glint.bornTick) % 2 == 1 then 45 else 0)
		end
	end
end

-- 플립북을 재생한다. 텍스처가 없거나 풀이 가득 차면 먹방울(기본 도형)을 더 뿌려 대신한다.
function Session:playFlipbook(texture: string, position: Vector3, size: number, fallbackDrops: number, bias: Vector3)
	local unit, ticks = InkFx.EmitFlipbook(position, texture, size, Config.Colors.Ink, rng:NextNumber(0, 360))
	if unit then
		table.insert(self.flipbooks, { unit = unit, releaseTick = self.tick + ticks })
	else
		self:burstDrops({ position }, fallbackDrops, bias, size * 0.12)
	end
end

function Session:releaseFinishedFlipbooks(tick: number)
	for i = #self.flipbooks, 1, -1 do
		local entry = self.flipbooks[i]
		if tick >= entry.releaseTick then
			InkFx.ReleaseFlipbook(entry.unit)
			table.remove(self.flipbooks, i)
		end
	end
end

function Session:addGroundMark(unit: any)
	if unit then
		table.insert(self.groundMarks, unit)
	end
end

------------------------------------------------------------------------------
-- 세션: 잔상
------------------------------------------------------------------------------
-- lag: 처음부터 몇 단계 옅게 시작할지(같은 틱에 찍힌 잔상 중 뒤쪽 장)
function Session:spawnSilhouette(position: Vector3, tick: number, isFinal: boolean, lag: number): any
	local root: BasePart = self.root
	if not root.Parent then
		return nil
	end
	-- 잔상은 '지금 자세'를 원하는 위치로 옮겨서 찍는다(지나온 길 위의 잔상도 같은 방법)
	local offset = position - root.Position
	local inverted = isFinal and Config.Afterimage.InvertLastFrame
	local handle = Afterimage.Capture(
		self.character,
		offset,
		self.direction,
		inverted,
		self:scaleCount(Config.Afterimage.BoilStrokes)
	)
	if handle then
		local hold = math.max(1, Config.Afterimage.StageHoldTicks)
		table.insert(self.silhouettes, {
			handle = handle,
			born = tick - lag * hold,
			stage = 1,
			frozen = isFinal, -- 마지막 잔상(반전 컷)은 본체가 드러날 때까지 첫 단계에 머문다
		})
	end
	return handle
end

-- 계획한 경로 가운데 어디까지 왔는가(0~1). 뒤로 가지는 않는다
function Session:progressAt(position: Vector3): number
	local progress = (position - self.startPos):Dot(self.direction) / self.strokeLength
	return math.clamp(progress, self.lastTickS, 1)
end

-- 잔상을 거리 간격으로 찍는다. 이번 틱에 지나온 구간에 걸린 칸은 한꺼번에 찍는다.
function Session:stampSilhouettes(tick: number, position: Vector3, s: number)
	local last: number = self.silhouetteTotal - 1
	local isArrive = tick == self.timeline.arriveTick
	local pending: { number } = {}
	while self.nextSilhouette < last and self.nextSilhouette / last <= s + 1e-3 do
		table.insert(pending, self.nextSilhouette)
		self.nextSilhouette += 1
	end
	if isArrive then
		-- 도착: 벽에 막혀 못 간 구간의 잔상은 건너뛰고, 마지막 장은 실제 도착 위치에 찍는다
		self.nextSilhouette = self.silhouetteTotal
		table.insert(pending, last)
	end

	local count = #pending
	local span = s - self.lastTickS
	local previous: Vector3 = self.lastTickPosition
	for order, index in pending do
		local isFinal = isArrive and index == last
		local where = position
		if not isFinal and span > 1e-4 then
			where = previous:Lerp(position, math.clamp((index / last - self.lastTickS) / span, 0, 1))
		end
		local lag = if Config.Afterimage.TrailGradient and not isFinal and order < count then 1 else 0
		local handle = self:spawnSilhouette(where, tick, isFinal, lag)
		if index < self.departCount then
			if index == self.departCount - 1 then
				self:onVanish(where, handle) -- 출발 쪽 마지막 장이 먹으로 흩어진다
			end
		else
			self:burstDrops({ where }, Config.Ink.StampDrops, UP * 0.4, 1.0)
		end
	end
end

function Session:updateSilhouettes(tick: number)
	local stages = Config.Afterimage.FadeStages
	if #stages == 0 then
		stages = DEFAULT_SILHOUETTE_STAGES -- 비워 두면 잔상이 찍히자마자 사라지므로 기본값을 쓴다
	end
	local hold = math.max(1, Config.Afterimage.StageHoldTicks)
	for i = #self.silhouettes, 1, -1 do
		local entry = self.silhouettes[i]
		local stage = if entry.frozen then 1 else math.floor((tick - entry.born) / hold) + 1
		if stage > #stages then
			Afterimage.Release(entry.handle)
			table.remove(self.silhouettes, i)
		else
			if stage ~= entry.stage then
				entry.stage = stage
				Afterimage.SetTransparency(entry.handle, stages[stage]) -- 단계로만 끊어서 바꾼다
			end
			if tick > entry.born then
				Afterimage.Boil(entry.handle) -- 손그림 보일링
			end
		end
	end
end

------------------------------------------------------------------------------
-- 세션: 붓획 (굵은 일획. 머리는 캐릭터 쪽, 갈라지는 꼬리는 출발점 쪽)
------------------------------------------------------------------------------
-- 가닥: 본 획 1개 + 흰 바탕(본 획과 같은 길) + (선택) 곁가닥. 곁가닥은 휘는 박자와 기울기가 달라 본 획과 엇갈린다.
local function buildStrands(direction: Vector3, firstNode: Vector3, quality: number, textures: any, strokeMode: string): { any }
	local cfg = Config.Stroke
	local side = direction:Cross(UP)
	local flip = if rng:NextNumber() < 0.5 then 1 else -1
	local tilt = math.clamp(cfg.WaveTilt, 0, 1)
	local basePhase = 0 -- 먼저 솟았다가 가라앉는다(아래쪽은 바닥 때문에 얕다)
	local startRatio = if cfg.HeadAtTip then math.clamp(cfg.TailWidth, 0.1, 1) else 1 -- 출발점 쪽 굵기 비율

	local strands: { any } = {}
	local function add(sideSign: number, phase: number, amplitude: number, offset: number, width: number, color: Color3, zOffset: number, set: any?, dry: boolean?)
		table.insert(strands, {
			textures = set or textures.brush, -- 이 가닥이 쓰는 텍스처 묶음(full / head / body / tail)
			axis = (UP + side * (tilt * sideSign)).Unit, -- 물결이 출렁이는 방향
			phase = phase,
			amplitude = amplitude, -- 본 획 물결 높이에 대한 배율
			offset = offset,       -- 경로에서 늘 벗어나 있는 거리(스터드). 양 끝에서는 0으로 모인다
			width = width,         -- 본 획 굵기에 대한 비율
			color = color,
			zOffset = zOffset,
			dry = dry == true, -- 늘 마른 붓끝 텍스처로 그린다(군데군데 끊긴다)
			segments = {},
			firstNode = firstNode,
			lastNode = firstNode,
			lastS = 0,
			lastWidth = cfg.Width * width * startRatio,
		})
	end

	add(flip, basePhase, 1, 0, 1, Config.Colors.Ink, cfg.ZOffset)
	if cfg.WhiteBacking then
		-- 본 획과 똑같은 길을 가는 흰 획을 살짝 뒤에 깐다. 짝이 되는 흰 텍스처가 있을 때만
		local white = textures.white
		local ready = if strokeMode == "single" then white.full ~= "" else (white.head ~= "" and white.body ~= "" and white.tail ~= "")
		if ready then
			add(flip, basePhase, 1, 0, 1, Config.Colors.Paper, cfg.ZOffset - 0.15, white)
		end
	end
	local sideCount = math.floor(math.clamp(cfg.SideStrands, 0, 4) * math.min(1, quality) + 0.5)
	for i = 1, sideCount do
		local sign = if i % 2 == 1 then 1 else -1
		add(
			-flip * sign,
			basePhase + sign * rng:NextNumber(0.7, 1.4),
			rng:NextNumber(1.3, 1.9),
			sign * cfg.Width * rng:NextNumber(0.25, 0.5),
			cfg.SideStrandWidth * rng:NextNumber(0.8, 1.2),
			Config.Colors.Ink,
			cfg.ZOffset
		)
	end
	if cfg.WhiteStreak then
		-- 흰 줄은 먹 위에 보이도록 카메라 쪽으로 조금 당긴다
		add(flip, basePhase + 0.5, 1.15, cfg.Width * 0.12, cfg.WhiteStreakWidth, Config.Colors.Paper, cfg.ZOffset + 0.25, nil, true)
	end
	return strands
end

local function smooth01(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- 가닥이 경로 진행도 s(0~1)에서 경로로부터 벗어나는 양
function Session:waveOffset(strand: any, s: number): Vector3
	local envelope = smooth01(s * 6) * smooth01((1 - s) * 6) -- 양 끝에서는 경로에 붙는다
	local swing = math.sin(2 * math.pi * self.waveCount * s + strand.phase)
	local offset: Vector3 = strand.axis * ((self.waveAmplitude * strand.amplitude * swing + strand.offset) * envelope)
	if offset.Y < 0 then
		-- 바닥 밑으로 파고들지 않게: 아래쪽으로는 발 높이 근처에서 부드럽게 멈춘다
		local limit = math.max(0.5, self.groundOffset + Config.Stroke.HeightOffset - 0.5)
		offset = Vector3.new(offset.X, -limit * math.tanh(-offset.Y / limit), offset.Z)
	end
	return offset
end

-- 가닥이 진행도 s에서 나아가는 방향과 빠르기(s에 대한 미분, 정규화하지 않음)
function Session:waveTangent(strand: any, s: number): Vector3
	local a = math.max(0, s - 0.01)
	local b = math.min(1, s + 0.01)
	return self.direction * self.strokeLength + (self:waveOffset(strand, b) - self:waveOffset(strand, a)) / (b - a)
end

-- 진행도 s에서의 굵기 비율: 출발점은 가늘고(TailWidth) 캐릭터 쪽으로 갈수록 굵어진다(혜성 모양)
local function taperAt(s: number): number
	local cfg = Config.Stroke
	if not cfg.HeadAtTip then
		return 1
	end
	local tail = math.clamp(cfg.TailWidth, 0.1, 1)
	return tail + (1 - tail) * math.clamp(s, 0, 1) ^ 0.7
end

-- 획 마디 하나를 배치한다. from → to 가 나아가는 방향(출발점 쪽 → 붓끝 쪽).
-- InkFx.SetBeam 은 첫 번째 점에 텍스처의 머리(왼쪽)를 놓으므로, 머리가 붓끝에 오는 설정이면 양 끝을 바꿔 넘긴다.
function Session:placeSegment(strand: any, unit: any, from: Vector3, to: Vector3, widthFrom: number, widthTo: number, texture: string, fromS: number, toS: number)
	local cfg = Config.Stroke
	local reversed: boolean = cfg.HeadAtTip
	local transparency = cfg.FadeStages[1] or 0
	if reversed then
		InkFx.SetBeam(unit, to, from, widthTo, widthFrom, strand.color, transparency, texture, cfg.FaceCamera, strand.zOffset)
	else
		InkFx.SetBeam(unit, from, to, widthFrom, widthTo, strand.color, transparency, texture, cfg.FaceCamera, strand.zOffset)
	end
	if self.waveAmplitude <= 0.01 or toS - fromS < 1e-4 then
		return -- 곧은 획
	end
	-- 구간을 휜다(3차 베지어). 양 끝을 바꿔 넘겼으면 나아가는 방향도 거꾸로 준다
	local t0 = self:waveTangent(strand, fromS)
	local t1 = self:waveTangent(strand, toS)
	local third = (toS - fromS) / 3
	if reversed then
		InkFx.SetBeamCurve(unit, -t1.Unit, -t0.Unit, t1.Magnitude * third, t0.Magnitude * third, cfg.CurveSegments)
	else
		InkFx.SetBeamCurve(unit, t0.Unit, t1.Unit, t0.Magnitude * third, t1.Magnitude * third, cfg.CurveSegments)
	end
end

-- 가닥 하나를 진행도 s까지 한 마디 늘린다
function Session:extendStrand(strand: any, base: Vector3, s: number, widthFactor: number)
	local cfg = Config.Stroke
	local textures = strand.textures
	local headAtTip: boolean = cfg.HeadAtTip
	local node = base + self:waveOffset(strand, s)
	local fromS: number = strand.lastS
	local fullWidth = cfg.Width * strand.width
	local segments: { any } = strand.segments

	if self.strokeMode == "single" then
		-- 한 장짜리 붓획 텍스처: 시작점에서 현재 위치까지 한 획을 틱마다 늘린다
		strand.lastNode = node
		strand.lastS = s
		local segment = segments[1]
		if not segment then
			local unit = InkFx.AcquireBeam()
			if not unit then
				return
			end
			segment = { unit = unit }
			segments[1] = segment
			table.insert(self.strokeSegments, segment)
		end
		self:placeSegment(strand, segment.unit, strand.firstNode, node, fullWidth * taperAt(0), fullWidth * taperAt(s), textures.full, 0, s)
		return
	end

	local width = fullWidth * widthFactor * taperAt(s)
	local previous: Vector3 = strand.lastNode
	local previousWidth: number = strand.lastWidth
	strand.lastNode = node
	strand.lastS = s
	strand.lastWidth = width
	local unit = InkFx.AcquireBeam()
	if not unit then
		return
	end

	-- 직전 마디는 더 이상 붓끝이 아니다.
	--   머리가 붓끝(HeadAtTip): 머리 → 몸통(첫 마디면 꼬리)
	--   머리가 출발점:           꼬리 → 몸통(첫 마디면 머리)
	local count = #segments
	if count >= 1 then
		local last = segments[count]
		if self.strokeTextured then
			if not strand.dry then
				local ending = if headAtTip then textures.tail else textures.head
				InkFx.SetBeamTexture(last.unit, if count == 1 then ending else textures.body)
			end
		elseif not headAtTip then
			InkFx.SetBeamWidths(last.unit, last.widthFrom, last.fullWidthTo)
		end
	end

	local texture = ""
	local widthFrom, widthTo = previousWidth, width
	if self.strokeTextured then
		if strand.dry then
			texture = textures.tail
		elseif count == 0 then
			-- 첫 마디 하나뿐일 때는 머리와 꼬리가 다 있는 '한 획' 텍스처를 쓴다
			texture = if textures.full ~= "" then textures.full else textures.head
		else
			texture = if headAtTip then textures.head else textures.tail
		end
	elseif headAtTip then
		-- 텍스처 없음: 단색 띠. 출발점은 뾰족하게 시작해 캐릭터 쪽으로 굵어진다
		if count == 0 then
			widthFrom = previousWidth * 0.2
		end
	else
		-- 텍스처 없음: 단색 띠. 시작은 가늘게 들어가고 끝은 붓끝처럼 뾰족하게
		if count == 0 then
			widthFrom = previousWidth * 0.4
		end
		widthTo = width * 0.12
	end
	self:placeSegment(strand, unit, previous, node, widthFrom, widthTo, texture, fromS, s)
	local segment = { unit = unit, widthFrom = widthFrom, fullWidthTo = width }
	table.insert(segments, segment)
	table.insert(self.strokeSegments, segment)
end

-- 경로를 따라 붓획(모든 가닥)을 한 마디 늘린다
function Session:extendStroke(position: Vector3, progress: number)
	local cfg = Config.Stroke
	local base = position + UP * cfg.HeightOffset
	if (base - self.lastStrokeBase).Magnitude < cfg.MinSegmentLength then
		return -- 거의 안 움직였다(벽 앞 등): 긋지 않는다
	end
	-- 경로 진행도: 계획한 길이 가운데 어디까지 왔는가(뒤로 가지는 않는다)
	local s = math.clamp(progress, math.min(1, self.lastStrokeS + 1e-3), 1)
	local jitter = math.clamp(cfg.WidthJitter, 0, 0.5)
	local widthFactor = 1 + rng:NextNumber(-jitter, jitter)
	for _, strand in self.strands do
		self:extendStrand(strand, base, s, widthFactor)
	end
	self.lastStrokeBase = base
	self.lastStrokeS = s
	-- 붓끝에서 반짝임
	self:spawnGlints(base + self:waveOffset(self.strands[1], s), Config.Glint.TrailCount, cfg.Width * 0.6)
end

------------------------------------------------------------------------------
-- 세션: 잔향(마르면서 사라짐)
------------------------------------------------------------------------------
function Session:updateLinger(tick: number)
	local lingerStart: number? = self.lingerStart
	if not lingerStart then
		return
	end
	local elapsed = tick - lingerStart
	local span = math.max(1, self.timeline.lingerEndTick - self.timeline.revealTick)

	-- 붓획
	local strokeStages = Config.Stroke.FadeStages
	local strokeHold = math.max(1, math.floor(span / math.max(1, #strokeStages)))
	local strokeStage = math.floor(elapsed / strokeHold) + 1
	if strokeStage ~= self.strokeStage then
		self.strokeStage = strokeStage
		if strokeStage > #strokeStages then
			for _, segment in self.strokeSegments do
				InkFx.ReleaseBeam(segment.unit)
			end
			table.clear(self.strokeSegments)
		else
			local shrink = Config.Stroke.DryShrink
			for _, segment in self.strokeSegments do
				InkFx.SetBeamTransparency(segment.unit, strokeStages[strokeStage])
				if shrink ~= 1 then
					InkFx.ScaleBeamWidth(segment.unit, shrink)
				end
			end
		end
	end

	-- 바닥 자국
	local groundStages = Config.Ground.FadeStages
	local groundHold = math.max(1, math.floor(span / math.max(1, #groundStages)))
	local groundStage = math.floor(elapsed / groundHold) + 1
	if groundStage ~= self.groundStage then
		self.groundStage = groundStage
		if groundStage > #groundStages then
			for _, unit in self.groundMarks do
				InkFx.ReleaseGroundMark(unit)
			end
			table.clear(self.groundMarks)
		else
			for _, unit in self.groundMarks do
				InkFx.SetGroundMarkTransparency(unit, groundStages[groundStage])
			end
		end
	end
end

------------------------------------------------------------------------------
-- 세션: 타임라인 이벤트
------------------------------------------------------------------------------
function Session:onDepart(position: Vector3)
	local ink = Config.Colors.Ink
	local direction: Vector3 = self.direction

	-- 캐릭터 숨김(원래 값 저장). 안전장치 시간은 슬로모션만큼 늘린다
	Appearance.Hide(self.character, self, Config.Appearance.MaxHideSeconds / StepClock.GetTimeScale())
	preReveal[self.character] = self

	-- 먹 튀김과 먹방울은 항상 '실제 발 위치'에서 나온다(공중이면 공중에서 터진다).
	-- 바닥 자국만, 발밑 바로 아래(RayDistance 안)에 바닥이 있을 때 그 바닥에 깐다.
	local feet = position - UP * self.groundOffset
	local hit = InkFx.FindGround(position, self.groundOffset + Config.Ground.RayDistance)

	if hit and Config.Ground.Enabled then
		local ground = Config.Ground
		local textures = self.textures
		local stage = ground.FadeStages[1] or 0
		-- 붓 자국: 텍스처의 오른쪽이 대쉬 방향을 보게 깐다(텍스처 위쪽 = 법선 × 방향)
		if textures.groundBrush ~= "" then
			self:addGroundMark(InkFx.PlaceGroundMark(
				hit.Position + direction * ground.BrushMarkSize * 0.2,
				hit.Normal,
				hit.Normal:Cross(direction),
				ground.BrushMarkSize,
				ink,
				stage,
				textures.groundBrush
			))
		end
		-- 박차고 나간 반대쪽으로 쏠린 먹 튀김. 방향성 텍스처는 먹 덩어리가 그림 아래쪽에 있어 그만큼 뒤로 민다
		if textures.groundDirectional ~= "" then
			self:addGroundMark(InkFx.PlaceGroundMark(
				hit.Position - direction * ground.DepartSplatSize * 0.3,
				hit.Normal,
				-direction,
				ground.DepartSplatSize,
				ink,
				stage,
				textures.groundDirectional
			))
		else
			self:addGroundMark(InkFx.PlaceGroundMark(hit.Position, hit.Normal, -direction, ground.DepartSplatSize, ink, stage, textures.groundRadial))
		end
	end

	-- 발밑 먹 튀김
	local splashSize = Config.Ink.DepartSplashSize
	self:playFlipbook(self.textures.splash, feet + UP * splashSize * Config.Ink.SplashLift, splashSize, 6, UP - direction)
	self:burstDrops({ feet + UP * 0.5 }, Config.Ink.DepartDrops, UP * 0.8 - direction * 0.9, 0.8)
	self:spawnGlints(position, Config.Glint.DepartCount, 3)

	InkFx.PlaySound(Config.Sounds.Depart, position)
	Pose.Set(self.character, "Dash", self) -- 몸을 숙인 돌진 자세(이후의 잔상이 이 자세로 찍힌다)
	if self.isLocal then
		punchFov(Config.Camera.FovPunch, Config.Camera.FovRecover)
	end
end

-- 마지막 소멸 잔상이 먹 입자로 흩어진다
function Session:onVanish(position: Vector3, handle: any)
	local origins = if handle then Afterimage.GetPartPositions(handle) else {}
	if #origins == 0 then
		origins = { position }
	end
	local direction: Vector3 = self.direction
	self:playFlipbook(self.textures.smoke, position, Config.Ink.ScatterSmokeSize, 6, UP * 0.3 - direction * 0.3)
	self:burstDrops(origins, Config.Ink.ScatterDrops, UP * 0.35 - direction * 0.5, 0.3)
	InkFx.PlaySound(Config.Sounds.Vanish, position)
end

function Session:onArrive(position: Vector3)
	local ink = Config.Colors.Ink
	local direction: Vector3 = self.direction
	-- 먹 튀김과 먹방울은 항상 '실제 발 위치'에서 나온다(공중이면 공중에서 터진다).
	-- 바닥 자국만, 발밑 바로 아래(RayDistance 안)에 바닥이 있을 때 그 바닥에 깐다.
	local feet = position - UP * self.groundOffset
	local hit = InkFx.FindGround(position, self.groundOffset + Config.Ground.RayDistance)

	if hit and Config.Ground.Enabled then
		local ground = Config.Ground
		self:addGroundMark(InkFx.PlaceGroundMark(
			hit.Position,
			hit.Normal,
			direction,
			ground.ArriveSplatSize,
			ink,
			ground.FadeStages[1] or 0,
			self.textures.groundRadial
		))
	end

	local splashSize = Config.Ink.ArriveSplashSize
	self:playFlipbook(self.textures.splash, feet + UP * splashSize * Config.Ink.SplashLift, splashSize, 6, UP + direction * 0.5)
	self:burstDrops({ feet + UP * 0.5 }, Config.Ink.ArriveDrops, UP * 0.9 + direction * 0.6, 0.8)
	self:spawnGlints(position, Config.Glint.ArriveCount, 3.5)
	InkFx.PlaySound(Config.Sounds.Arrive, position)
	if self.isLocal then
		-- 도착 펀치: 화면은 멈추지만 카메라는 부드럽게 조였다 풀린다
		punchFov(Config.Camera.ArriveFovPunch, Config.Camera.ArriveFovRecover)
		punchCamera(self.humanoid, self.root, direction)
	end
end

-- 이 세션의 플립북을 멈추거나 다시 흐르게 한다(히트스톱)
function Session:setPaused(paused: boolean)
	self.paused = paused
	for _, entry in self.flipbooks do
		InkFx.SetFlipbookPaused(entry.unit, paused)
	end
end

-- 본체를 드러낸다. restore가 false면(다음 대쉬에 넘겨줄 때) 외형과 자세는 건드리지 않는다
function Session:reveal(tick: number, restore: boolean)
	if self.revealed then
		return
	end
	self.revealed = true
	self.lingerStart = tick
	self.holdLeft = 0
	if restore then
		Appearance.Restore(self.character, self)
		-- 결정 자세를 몇 틱 유지한 뒤 푼다(그 전에 이동 입력이 오면 바로 풀린다)
		self.poseReleaseTick = tick + math.max(0, math.floor(Config.Pose.HoldTicks + 0.5))
		Pose.ArmCancel(self.character, self)
	end
	if preReveal[self.character] == self then
		preReveal[self.character] = nil
	end
	local hold = math.max(1, Config.Afterimage.StageHoldTicks)
	for i = #self.silhouettes, 1, -1 do
		local entry = self.silhouettes[i]
		if entry.frozen then
			if Config.Afterimage.CutFinalOnReveal then
				-- 컷 전환: 반전 컷을 본체 위에 겹쳐 두지 않고 바로 치운다
				Afterimage.Release(entry.handle)
				table.remove(self.silhouettes, i)
			else
				-- 머물러 있던 마지막 잔상이 이 틱부터 걷히기 시작한다
				entry.frozen = false
				entry.born = tick - hold
			end
		end
	end
	self:disconnect()
end

function Session:tryReveal(tick: number)
	local ready: boolean = self.isLocal
	if not ready then
		-- 남의 캐릭터: 동기화된 위치가 도착점 근처에 올 때까지 잠깐 기다린다(미끄러지며 나타나는 것 방지)
		local cfg = Config.Afterimage
		local root: BasePart = self.root
		local near = root.Parent ~= nil and (root.Position - self.endPos).Magnitude <= cfg.RevealSnapDistance
		-- 이 시점까지 출발점에서 거의 움직이지 않았다면(막힘, 또는 신호만 보낸 경우) 기다려도 소용없으니 바로 드러낸다
		local pathLength = (self.endPos - self.startPos).Magnitude
		local idle = root.Parent ~= nil and (root.Position - self.startPos).Magnitude <= math.min(cfg.RevealSnapDistance, pathLength * 0.25)
		ready = near or idle or tick >= self.timeline.revealTick + cfg.RevealMaxWaitTicks
	end
	if ready then
		self:reveal(tick, true)
	end
end

-- 사망·캐릭터 제거 등: 즉시 원래 모습으로 되돌리고, 이미 그려진 것만 마저 사라지게 한다
function Session:abort()
	if self.aborted or self.ended then
		return
	end
	self.aborted = true
	self:reveal(self.tick, true)
	self.poseReleaseTick = nil
	Pose.Release(self.character, self, 0) -- 사망·제거: 자세도 즉시 푼다
end

-- 같은 캐릭터가 본체 등장 전에 다시 대쉬함: 외형 복원은 새 세션에 맡기고 물러난다
function Session:handOver()
	if self.aborted or self.ended then
		return
	end
	self.aborted = true
	self:reveal(self.tick, false)
end

------------------------------------------------------------------------------
-- 세션: 틱 처리 / 정리
------------------------------------------------------------------------------
-- clockTick: 스텝 클럭의 틱. 히트스톱으로 멈춘 틱을 뺀 것이 세션 틱이다(타임라인은 세션 틱 기준)
function Session:step(clockTick: number)
	if self.ended then
		return
	end
	if self.holdLeft > 0 then
		self.holdLeft -= 1
		self.heldTicks += 1
		if not self.aborted and self:isCharacterAlive() then
			return -- 히트스톱: 이 틱에는 아무것도 바꾸지 않는다(화면이 그대로 멈춰 있다)
		end
		self.holdLeft = 0
	end
	if self.paused then
		self:setPaused(false)
	end
	local tick = clockTick - self.heldTicks
	self.tick = tick
	local timeline = self.timeline

	if not self.aborted and not self:isCharacterAlive() then
		self:abort()
	end

	if not self.aborted then
		if tick <= timeline.arriveTick then
			local position = self:positionAt(tick)
			local s = self:progressAt(position)
			if Config.Debug.ShowPath then
				InkFx.DebugMarker(position, nil, 4 / StepClock.GetTimeScale())
			end

			if tick == 0 then
				self:onDepart(position)
			else
				self:extendStroke(position, s)
				self:burstDrops({ position }, Config.Ink.TrailDrops, UP * 0.5, 1.2)
			end

			self:stampSilhouettes(tick, position, s)
			self.lastTickPosition = position
			self.lastTickS = s
			if tick == timeline.arriveTick - 1 then
				-- 결정 자세는 도착 한 틱 전에 건다: 자세는 다음 프레임부터 몸에 걸리므로,
				-- 이렇게 해야 도착 틱의 반전 컷이 결정 자세로 찍히고 본체도 같은 자세로 등장한다
				Pose.Set(self.character, "Land", self)
			end

			if tick == timeline.arriveTick then
				self:onArrive(position)
			end
		end

		if not self.revealed and tick >= timeline.revealTick then
			self:tryReveal(tick)
		end
	end

	if self.poseReleaseTick and tick >= self.poseReleaseTick then
		self.poseReleaseTick = nil
		Pose.Release(self.character, self, Config.Pose.BlendOut / StepClock.GetTimeScale())
	end

	self:updateSilhouettes(tick)
	self:updateDrops(tick)
	self:updateGlints(tick)
	self:updateLinger(tick)
	self:releaseFinishedFlipbooks(tick)

	if (self.revealed and self:isEmpty()) or tick >= timeline.lingerEndTick + HARD_END_EXTRA_TICKS then
		self:destroy()
		return
	end

	-- 도착 틱의 화면을 그대로 붙잡아 둔다(반전 컷 + 터진 먹 + 공중의 먹방울)
	if not self.aborted and not self.revealed and tick == timeline.arriveTick and timeline.holdTicks > 0 then
		self.holdLeft = timeline.holdTicks
		self:setPaused(true)
	end
end

-- 세션이 빌린 것을 전부 반납한다. 몇 번을 불러도 안전하다
function Session:destroy()
	if self.ended then
		return
	end
	self.ended = true
	StepClock.Stop(self.runner)
	self:disconnect()

	-- 안전장치: 아직 이 세션이 숨김의 주인이라면 반드시 복원한다
	Appearance.Restore(self.character, self)
	Pose.Release(self.character, self, Config.Pose.BlendOut / StepClock.GetTimeScale()) -- 이 세션이 건 자세가 남아 있으면 푼다
	if preReveal[self.character] == self then
		preReveal[self.character] = nil
	end

	for _, entry in self.silhouettes do
		Afterimage.Release(entry.handle)
	end
	table.clear(self.silhouettes)
	for _, drop in self.drops do
		InkFx.ReleaseSprite(drop.sprite)
	end
	table.clear(self.drops)
	for _, glint in self.glints do
		InkFx.ReleaseSprite(glint.sprite)
	end
	table.clear(self.glints)
	for _, segment in self.strokeSegments do
		InkFx.ReleaseBeam(segment.unit)
	end
	table.clear(self.strokeSegments)
	for _, unit in self.groundMarks do
		InkFx.ReleaseGroundMark(unit)
	end
	table.clear(self.groundMarks)
	for _, entry in self.flipbooks do
		InkFx.ReleaseFlipbook(entry.unit)
	end
	table.clear(self.flipbooks)

	local index = table.find(activeSessions, self)
	if index then
		table.remove(activeSessions, index)
	end
end

------------------------------------------------------------------------------
-- 공개 API
------------------------------------------------------------------------------
-- 대쉬 이펙트를 재생한다. 재생을 생략했으면 nil을 돌려준다.
function DashVFX.Play(character: Model, startPos: Vector3, endPos: Vector3, options: { isLocal: boolean?, duration: number?, direction: Vector3? }?): any
	if not RunService:IsClient() then
		return nil -- 이펙트는 클라이언트에서만 만든다
	end
	if typeof(character) ~= "Instance" or typeof(startPos) ~= "Vector3" or typeof(endPos) ~= "Vector3" then
		return nil
	end
	local opts = options or {}
	local isLocal = opts.isLocal == true

	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root or not root:IsA("BasePart") then
		return nil
	end
	if humanoid.Health <= 0 or not character:IsDescendantOf(Workspace) then
		return nil
	end

	-- 성능: 거리·동시 재생 수에 따라 양을 줄이거나 생략한다(본인 대쉬는 항상 재생)
	local perf = Config.Performance
	local quality = InkFx.GetQualityScale()
	if not isLocal then
		if #activeSessions >= perf.MaxActiveSessions then
			return nil
		end
		local camera = Workspace.CurrentCamera
		if camera then
			local cameraPosition = camera.CFrame.Position
			local distance = math.min((cameraPosition - startPos).Magnitude, (cameraPosition - endPos).Magnitude)
			if distance > perf.MaxViewDistance then
				return nil
			end
			if distance > perf.ReducedDistance then
				quality *= perf.DistantScale
			end
		end
	end
	if #activeSessions >= perf.CrowdThreshold then
		quality *= perf.CrowdScale
	end

	-- 같은 캐릭터의 이전 대쉬가 아직 본체를 드러내지 않았다면 넘겨받는다(연속 대쉬)
	local previous = preReveal[character]
	if previous then
		previous:handOver()
	end

	local direction = DashSolver.FlattenDirection(endPos - startPos)
	if not direction and opts.direction then
		direction = DashSolver.FlattenDirection(opts.direction)
	end
	if not direction then
		direction = DashSolver.FlattenDirection(root.CFrame.LookVector) or Vector3.new(0, 0, -1)
	end

	local textures = resolveTextures()
	local hasPieces = textures.brushHead ~= "" and textures.brushBody ~= "" and textures.brushTail ~= ""
	local strokeMode = if not hasPieces and textures.brushFull ~= "" then "single" else "pieces"
	local firstNode = startPos + UP * Config.Stroke.HeightOffset
	local travel = endPos - startPos
	local strokeLength = math.max(1, Vector3.new(travel.X, 0, travel.Z).Magnitude)
	local departCount = math.clamp(math.floor(Config.Afterimage.DepartCount + 0.5), 1, 4)
	local arriveCount = math.clamp(math.floor(Config.Afterimage.ArriveCount + 0.5), 1, 4)

	local self = setmetatable({
		character = character,
		humanoid = humanoid,
		root = root,
		startPos = startPos,
		endPos = endPos,
		direction = direction,
		isLocal = isLocal,
		quality = quality,
		timeline = StepClock.BuildTimeline(opts.duration),
		textures = textures,
		groundOffset = DashSolver.GetGroundOffset(humanoid, root),

		tick = 0,
		lastPosition = startPos,
		revealed = false,
		aborted = false,
		ended = false,
		lingerStart = nil,
		holdLeft = 0,    -- 남은 히트스톱 틱
		heldTicks = 0,   -- 지금까지 멈춰 있던 틱 수(스텝 클럭 틱 - 이 값 = 세션 틱)
		paused = false,
		poseReleaseTick = nil,

		silhouettes = {},
		silhouetteTotal = departCount + arriveCount, -- 경로에 같은 간격으로 놓을 잔상 장수
		departCount = departCount,
		nextSilhouette = 0, -- 다음에 찍을 잔상 번호(0부터)
		lastTickPosition = startPos,
		lastTickS = 0,
		drops = {},
		glints = {},
		flipbooks = {},
		groundMarks = {},
		groundStage = 1,

		strokeSegments = {},
		strokeMode = strokeMode,
		strokeTextured = hasPieces,
		strokeStage = 1,
		strands = buildStrands(direction, firstNode, quality, textures, strokeMode),
		strokeLength = strokeLength, -- 계획한 수평 이동 거리(물결의 기준 길이)
		-- 짧은 대쉬에서는 휨이 획보다 커지지 않게 줄인다
		waveAmplitude = math.min(math.max(0, Config.Stroke.WaveAmplitude), strokeLength * 0.14),
		waveCount = math.max(0, Config.Stroke.WaveCount),
		lastStrokeBase = firstNode,
		lastStrokeS = 0,

		connections = {},
		runner = nil,
	}, Session)

	-- 사망·캐릭터 제거는 다음 틱을 기다리지 않고 바로 복원한다
	table.insert(self.connections, humanoid.Died:Connect(function()
		self:abort()
	end))
	table.insert(self.connections, character.AncestryChanged:Connect(function()
		if not character:IsDescendantOf(Workspace) then
			self:abort()
		end
	end))

	if Config.Debug.ShowPath then
		InkFx.DebugMarker(startPos, endPos, 4 / StepClock.GetTimeScale())
	end

	table.insert(activeSessions, self)
	-- 0틱은 지금 바로 실행된다(입력 즉시 반응). 처리 중 오류가 나면 세션을 정리해 외형을 복원한다
	self.runner = StepClock.Start(function(tick)
		self:step(tick)
	end, function()
		self:destroy()
	end)
	if self.ended then
		-- 0틱 처리 중에 세션이 끝난 경우: 그때는 아직 runner가 없었으므로 여기서 멈춘다
		StepClock.Stop(self.runner)
		return nil
	end
	return self
end

-- 해당 캐릭터의 진행 중인 대쉬 연출을 끊고 즉시 원래 모습으로 되돌린다
function DashVFX.Cancel(character: Model)
	local session = preReveal[character]
	if session then
		session:abort()
	end
	Appearance.ForceRestore(character)
end

-- 실제 이동에 써야 하는 시간(초). 타임라인의 도착 틱과 맞아떨어진다(슬로모션 반영)
function DashVFX.GetMoveDuration(): number
	return StepClock.BuildTimeline().moveDuration / StepClock.GetTimeScale()
end

-- 도착 뒤 캐릭터를 제자리에 붙잡아 둘 시간(초). 히트스톱이 끝나고 본체가 등장하는 틱까지다(슬로모션 반영)
function DashVFX.GetHoldDuration(): number
	local timeline = StepClock.BuildTimeline()
	if timeline.holdTicks <= 0 or not Config.Impact.FreezeCharacter then
		return 0
	end
	return (timeline.holdTicks + 1) * timeline.dt / StepClock.GetTimeScale()
end

-- 텍스처를 미리 불러 둔다(첫 대쉬에서 그림이 늦게 뜨는 것 방지)
function DashVFX.Preload()
	if not RunService:IsClient() then
		return
	end
	-- 풀에 들어갈 부품(파티클·스프라이트·빔)도 미리 만들어 둔다
	task.defer(function()
		local ok, message = pcall(InkFx.Prewarm)
		if not ok then
			warn("[MukYeongBo] 부품 미리 만들기 실패:", message)
		end
	end)
	local list: { string } = {}
	for _, id in Config.Textures do
		local resolved = Config.ResolveAsset(id)
		if resolved ~= "" then
			table.insert(list, resolved)
		end
	end
	if #list == 0 then
		return
	end
	task.spawn(function()
		pcall(function()
			ContentProvider:PreloadAsync(list)
		end)
	end)
end

-- 캐릭터의 잔상 틀을 미리 만들어 둔다(선택). 외형이 다 불러와진 뒤에 부르면 첫 대쉬가 더 매끄럽다
function DashVFX.Prewarm(character: Model)
	if RunService:IsClient() and character:IsDescendantOf(Workspace) then
		Afterimage.Prewarm(character)
	end
end

-- 현재 상태(디버그/테스트용). 대쉬가 전부 끝난 뒤 sessions 가 0이고 풀의 total == free 면 정리가 빠지지 않은 것이다
function DashVFX.GetStats()
	return {
		sessions = #activeSessions,
		pools = InkFx.GetPoolStats(),
		afterimages = Afterimage.GetStats(),
		poses = Pose.GetCount(),
	}
end

return DashVFX
