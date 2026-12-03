--[[
	묵영보 — 공통 스텝 클럭 (ModuleScript)
	위치: ReplicatedStorage > MukYeongBo > StepClock

	이펙트의 모든 변화(잔상 생성, 투명도 단계, 붓획 늘어남, 먹방울 이동)는
	이 클럭의 틱에서만 일어난다. 틱 사이에는 아무것도 보간하지 않는다.

	대쉬 1회 = 러너 1개. 러너는 대쉬가 시작된 순간을 0틱으로 삼아 반응이 늦지 않게 하고,
	한 대쉬에 속한 요소들은 전부 같은 틱에 함께 바뀐다.
]]

local RunService = game:GetService("RunService")

local Config = require(script.Parent.Config)

local StepClock = {}

local MAX_CATCHUP = 3 -- 프레임이 길게 멈췄을 때 한 번에 따라잡는 최대 틱 수

type Runner = {
	fn: (tick: number) -> (),
	onError: (() -> ())?,
	acc: number,
	tick: number,
	dead: boolean,
}

local runners: { Runner } = {}
local connection: RBXScriptConnection? = nil

-- 초당 틱 수(8~15로 제한)
function StepClock.GetFps(): number
	local fps = tonumber(Config.Clock.Fps) or 12
	return math.clamp(math.floor(fps + 0.5), 8, 15)
end

-- 틱 간격(이펙트 시간 기준, 초)
function StepClock.GetInterval(): number
	return 1 / StepClock.GetFps()
end

-- 디버그 슬로모션 배율(0.05~1)
function StepClock.GetTimeScale(): number
	local scale = tonumber(Config.Debug.SlowMotion) or 1
	if scale <= 0 then
		return 1
	end
	return math.clamp(scale, 0.05, 1)
end

local function runTick(runner: Runner)
	local ok, err = xpcall(runner.fn, debug.traceback, runner.tick)
	if not ok then
		warn("[MukYeongBo] 스텝 처리 중 오류:\n" .. tostring(err))
		runner.dead = true
		if runner.onError then
			pcall(runner.onError)
		end
	end
end

local function onHeartbeat(dt: number)
	local interval = StepClock.GetInterval()
	local scaled = dt * StepClock.GetTimeScale()
	-- 뒤에서부터 돈다: 도는 중에 새 러너가 뒤에 추가되거나 죽은 러너를 빼도 안전하다
	for i = #runners, 1, -1 do
		local runner = runners[i]
		if not runner.dead then
			runner.acc += scaled
			local steps = 0
			while runner.acc >= interval and steps < MAX_CATCHUP and not runner.dead do
				runner.acc -= interval
				runner.tick += 1
				steps += 1
				runTick(runner)
			end
			if runner.acc > interval then
				runner.acc = interval -- 밀린 시간은 버린다(한꺼번에 몰아 재생하지 않음)
			end
		end
		if runner.dead then
			table.remove(runners, i)
		end
	end
	if #runners == 0 and connection then
		connection:Disconnect()
		connection = nil
	end
end

-- 러너를 시작한다. fn(0)은 호출 즉시(같은 프레임에) 실행되고, 이후 틱마다 fn(1), fn(2)... 가 불린다.
-- fn 안에서 오류가 나면 러너를 멈추고 onError를 부른다.
function StepClock.Start(fn: (tick: number) -> (), onError: (() -> ())?): Runner
	local runner: Runner = {
		fn = fn,
		onError = onError,
		acc = 0,
		tick = 0,
		dead = false,
	}
	table.insert(runners, runner)
	if not connection then
		connection = RunService.Heartbeat:Connect(onHeartbeat)
	end
	runTick(runner)
	return runner
end

function StepClock.Stop(runner: Runner?)
	if runner then
		runner.dead = true
	end
end

--[[
	설정된 초 단위 타임라인을 틱 번호로 바꾼다.
	duration을 주면(외부 대쉬의 이동 시간) 전체 구간을 그 길이에 맞춰 비례 조정한다.

	돌려주는 값
	  fps, dt          : 초당 틱 수, 틱 간격
	  departFrames     : 소멸 잔상 장수(0틱부터 연속)
	  firstArriveTick  : 첫 재등장 잔상 틱
	  arriveTick       : 도착 틱(마지막 잔상)
	  revealTick       : 본체가 드러나는 틱
	  lingerEndTick    : 붓획·자국이 모두 사라지는 틱
	  moveDuration     : 실제 이동에 써야 하는 시간(초) = 도착 틱의 시각
]]
function StepClock.BuildTimeline(duration: number?)
	local fps = StepClock.GetFps()
	local dt = 1 / fps
	local timeline = Config.Timeline
	local afterimage = Config.Afterimage

	local reappearEnd = math.max(timeline.ReappearEnd, 2 * dt)
	local scale = 1
	if duration and duration > 0 then
		scale = duration / reappearEnd
	end
	local function toTick(seconds: number): number
		return math.floor(seconds * scale * fps + 0.5)
	end

	local arriveTick = math.max(2, toTick(reappearEnd))

	local departCap = math.clamp(math.floor(afterimage.DepartCount + 0.5), 1, 3)
	local departWindow = math.max(1, math.ceil(timeline.VanishEnd * scale * fps - 1e-4))
	local departFrames = math.min(departCap, departWindow, arriveTick - 1)

	local arriveCap = math.clamp(math.floor(afterimage.ArriveCount + 0.5), 1, 3)
	local firstArriveTick = math.max(toTick(timeline.ReappearStart), arriveTick - arriveCap + 1)
	firstArriveTick = math.clamp(firstArriveTick, departFrames, arriveTick)

	local revealTick = arriveTick + 1
	local lingerSeconds = math.max(0, timeline.LingerEnd - timeline.ReappearEnd)
	local lingerEndTick = math.max(revealTick + 2, arriveTick + math.floor(lingerSeconds * fps + 0.5))

	return {
		fps = fps,
		dt = dt,
		departFrames = departFrames,
		firstArriveTick = firstArriveTick,
		arriveTick = arriveTick,
		revealTick = revealTick,
		lingerEndTick = lingerEndTick,
		moveDuration = arriveTick * dt,
	}
end

return StepClock
