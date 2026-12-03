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
	  0틱            출발: 캐릭터 숨김, 먹 튀김, 바닥 붓 자국, FOV 펀치, 첫 소멸 잔상
	  소멸 구간      틱마다 잔상 1장. 마지막 장에서 먹 입자로 흩어짐
	  이동 구간      틱마다 붓획 한 마디 + 먹방울
	  재등장 구간    틱마다 잔상 1장이 찍히며 도착점으로 모임
	  도착 다음 틱   본체 복원. 남은 잔상은 단계적으로 걷힘
	  잔향 구간      붓획과 바닥 자국이 계단식으로 마름

	이 모듈에서 매 프레임 부드럽게 움직이는 것은 카메라 FOV 펀치 하나뿐이다(카메라는 끊기면 안 되므로).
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

local function punchFov()
	local amount = Config.Camera.FovPunch
	if amount == 0 then
		return
	end
	table.insert(fovPunches, {
		start = os.clock(),
		duration = math.max(0.05, Config.Camera.FovRecover) / StepClock.GetTimeScale(),
		amount = amount,
	})
	if not fovConnection then
		fovConnection = RunService.RenderStepped:Connect(updateFov)
	end
	updateFov()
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
	local resolved = {
		splash = Config.ResolveAsset(textures.SplashFlipbook),
		smoke = Config.ResolveAsset(textures.SmokeFlipbook),
		brushFull = Config.ResolveAsset(textures.BrushFull),
		brushHead = Config.ResolveAsset(textures.BrushHead),
		brushBody = Config.ResolveAsset(textures.BrushBody),
		brushTail = Config.ResolveAsset(textures.BrushTail),
		groundRadial = Config.ResolveAsset(textures.GroundRadial),
		groundDirectional = Config.ResolveAsset(textures.GroundDirectional),
		groundBrush = Config.ResolveAsset(textures.GroundBrushMark),
		drops = {} :: { string },
	}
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
		and #self.strokeSegments == 0
		and #self.groundMarks == 0
		and #self.flipbooks == 0
end

------------------------------------------------------------------------------
-- 세션: 먹방울 / 플립북 / 바닥 자국
------------------------------------------------------------------------------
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
		local sprite = InkFx.AcquireSprite(
			origin,
			rng:NextNumber(sizeMin, sizeMax),
			color,
			textures[rng:NextInteger(1, #textures)],
			rng:NextNumber(0, 360)
		)
		if not sprite then
			break -- 풀이 가득 참
		end
		table.insert(self.drops, {
			sprite = sprite,
			position = origin,
			velocity = direction.Unit * rng:NextNumber(speedMin, speedMax),
			bornTick = self.tick,
			dieTick = self.tick + rng:NextInteger(lifeMin, lifeMax),
		})
	end
end

-- 먹방울을 한 틱만큼만 옮긴다(틱 사이에는 멈춰 있다)
function Session:updateDrops(tick: number)
	local dt: number = self.timeline.dt
	local gravity = Vector3.new(0, -Config.Ink.DropGravity, 0)
	for i = #self.drops, 1, -1 do
		local drop = self.drops[i]
		if tick >= drop.dieTick then
			InkFx.ReleaseSprite(drop.sprite)
			table.remove(self.drops, i)
		elseif tick > drop.bornTick then
			drop.velocity += gravity * dt
			drop.position += drop.velocity * dt
			InkFx.MoveSprite(drop.sprite, drop.position)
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
function Session:spawnSilhouette(position: Vector3, tick: number, isFinal: boolean): any
	local root: BasePart = self.root
	if not root.Parent then
		return nil
	end
	local offset = if self.isLocal then Vector3.zero else position - root.Position
	local inverted = isFinal and Config.Afterimage.InvertLastFrame
	local handle = Afterimage.Capture(
		self.character,
		offset,
		self.direction,
		inverted,
		self:scaleCount(Config.Afterimage.BoilStrokes)
	)
	if handle then
		table.insert(self.silhouettes, {
			handle = handle,
			born = tick,
			stage = 1,
			frozen = isFinal, -- 마지막 잔상은 본체가 드러날 때까지 첫 단계에 머문다
		})
	end
	return handle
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
-- 세션: 붓획
------------------------------------------------------------------------------
-- 경로를 따라 붓획을 한 마디 늘린다
function Session:extendStroke(position: Vector3)
	local cfg = Config.Stroke
	local textures = self.textures
	local node = position + UP * cfg.HeightOffset
	local previous: Vector3 = self.lastNode
	if (node - previous).Magnitude < cfg.MinSegmentLength then
		return -- 거의 안 움직였다(벽 앞 등): 긋지 않는다
	end
	local ink = Config.Colors.Ink
	local transparency = cfg.FadeStages[1] or 0
	local segments: { any } = self.strokeSegments

	if self.strokeMode == "single" then
		-- 한 장짜리 붓획 텍스처: 시작점에서 현재 위치까지 한 획을 틱마다 늘린다
		local segment = segments[1]
		if not segment then
			local unit = InkFx.AcquireBeam()
			if not unit then
				return
			end
			segment = { unit = unit }
			segments[1] = segment
		end
		InkFx.SetBeam(segment.unit, self.firstNode, node, cfg.Width, cfg.Width, ink, transparency, textures.brushFull, cfg.FaceCamera, cfg.ZOffset)
		self.lastNode = node
		return
	end

	local jitter = math.clamp(cfg.WidthJitter, 0, 0.5)
	local width = cfg.Width * (1 + rng:NextNumber(-jitter, jitter))
	local previousWidth: number = self.lastWidth
	local unit = InkFx.AcquireBeam()
	self.lastNode = node
	self.lastWidth = width
	if not unit then
		return
	end

	-- 직전 마디는 더 이상 붓끝이 아니다: 꼬리 → 몸통(첫 마디면 머리)
	local count = #segments
	if count >= 1 then
		local last = segments[count]
		if self.strokeTextured then
			InkFx.SetBeamTexture(last.unit, if count == 1 then textures.brushHead else textures.brushBody)
		else
			InkFx.SetBeamWidths(last.unit, last.widthFrom, last.fullWidthTo)
		end
	end

	local texture = ""
	local widthFrom, widthTo = previousWidth, width
	if self.strokeTextured then
		-- 첫 마디 하나뿐일 때는 머리와 꼬리가 다 있는 '한 획' 텍스처를 쓴다
		texture = if count == 0 then (if textures.brushFull ~= "" then textures.brushFull else textures.brushHead) else textures.brushTail
	else
		-- 텍스처 없음: 단색 띠. 시작은 가늘게 들어가고 끝은 붓끝처럼 뾰족하게
		if count == 0 then
			widthFrom = previousWidth * 0.4
		end
		widthTo = width * 0.12
	end
	InkFx.SetBeam(unit, previous, node, widthFrom, widthTo, ink, transparency, texture, cfg.FaceCamera, cfg.ZOffset)
	table.insert(segments, { unit = unit, widthFrom = widthFrom, fullWidthTo = width })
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

	InkFx.PlaySound(Config.Sounds.Depart, position)
	if self.isLocal then
		punchFov()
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
	InkFx.PlaySound(Config.Sounds.Arrive, position)
end

-- 본체를 드러낸다. restore가 false면(다음 대쉬에 넘겨줄 때) 외형은 건드리지 않는다
function Session:reveal(tick: number, restore: boolean)
	if self.revealed then
		return
	end
	self.revealed = true
	self.lingerStart = tick
	if restore then
		Appearance.Restore(self.character, self)
	end
	if preReveal[self.character] == self then
		preReveal[self.character] = nil
	end
	-- 머물러 있던 마지막 잔상이 이 틱부터 걷히기 시작한다
	local hold = math.max(1, Config.Afterimage.StageHoldTicks)
	for _, entry in self.silhouettes do
		if entry.frozen then
			entry.frozen = false
			entry.born = tick - hold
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
function Session:step(tick: number)
	if self.ended then
		return
	end
	self.tick = tick
	local timeline = self.timeline

	if not self.aborted and not self:isCharacterAlive() then
		self:abort()
	end

	if not self.aborted then
		if tick <= timeline.arriveTick then
			local position = self:positionAt(tick)
			if Config.Debug.ShowPath then
				InkFx.DebugMarker(position, nil, 4 / StepClock.GetTimeScale())
			end

			if tick == 0 then
				self:onDepart(position)
			else
				self:extendStroke(position)
				self:burstDrops({ position }, Config.Ink.TrailDrops, UP * 0.5, 1.2)
			end

			if tick < timeline.departFrames then
				-- 소멸 잔상
				local handle = self:spawnSilhouette(position, tick, false)
				if tick == timeline.departFrames - 1 then
					self:onVanish(position, handle)
				end
			elseif tick >= timeline.firstArriveTick then
				-- 재등장 잔상(도착점으로 모이며 찍힌다)
				self:spawnSilhouette(position, tick, tick == timeline.arriveTick)
				self:burstDrops({ position }, Config.Ink.StampDrops, UP * 0.4, 1.0)
			end

			if tick == timeline.arriveTick then
				self:onArrive(position)
			end
		end

		if not self.revealed and tick >= timeline.revealTick then
			self:tryReveal(tick)
		end
	end

	self:updateSilhouettes(tick)
	self:updateDrops(tick)
	self:updateLinger(tick)
	self:releaseFinishedFlipbooks(tick)

	if (self.revealed and self:isEmpty()) or tick >= timeline.lingerEndTick + HARD_END_EXTRA_TICKS then
		self:destroy()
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

		silhouettes = {},
		drops = {},
		flipbooks = {},
		groundMarks = {},
		groundStage = 1,

		strokeSegments = {},
		strokeMode = strokeMode,
		strokeTextured = hasPieces,
		strokeStage = 1,
		firstNode = firstNode,
		lastNode = firstNode,
		lastWidth = Config.Stroke.Width,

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
	}
end

return DashVFX
