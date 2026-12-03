/*
	묵영보(墨影步) — 3D 시연판 (브라우저)

	에디터용 Luau 모듈(../ReplicatedStorage/MukYeongBo)의 연출 로직을 그대로 옮긴 것이다.
	  - 스텝 클록: 이펙트는 틱에서만 바뀐다(기본 12fps). 캐릭터 이동과 카메라는 매 프레임 부드럽다.
	  - 타임라인: 출발 → 소멸 잔상 → 붓획 → 재등장 잔상 → 본체 등장 → 마르며 사라짐
	  - 숫자(거리, 굵기, 먹방울 수, 투명도 단계)는 Config.luau의 기본값과 같다.
	배경과 플레이어는 시연용 임시 모델이다.
*/
import * as THREE from "three";

const TEXTURE_DATA = window.MUK_TEXTURES || {};

// ---------------------------------------------------------------------------
// 설정 (Config.luau 기본값과 같은 값)
// ---------------------------------------------------------------------------
const Config = {
	Clock: { Fps: 12 },
	Timeline: { VanishEnd: 0.06, ReappearStart: 0.08, ReappearEnd: 0.16, LingerEnd: 0.9 },
	Dash: { Distance: 24, Cooldown: 0.3, EaseOutPower: 1.5, WallRadius: 1.6, StepLength: 0.5, StepUpHeight: 1.2, StepDownHeight: 4 },
	Afterimage: {
		DepartCount: 2,
		ArriveCount: 2,
		FadeStages: [0.15, 0.45, 0.75],
		StageHoldTicks: 1,
		Outline: true,
		OutlineThickness: 0.14,
		InvertLastFrame: true,
		BoilStrokes: 5,
		BoilLength: { Min: 1.0, Max: 2.6 },
		BoilWidth: { Min: 0.18, Max: 0.42 },
		BoilSpread: 0.35,
	},
	Stroke: {
		Width: 4,
		WidthJitter: 0.1,
		HeightOffset: -0.3,
		MinSegmentLength: 0.3,
		FadeStages: [0, 0.3, 0.55, 0.8],
		DryShrink: 0.9,
		WaveAmplitude: 3.2,
		WaveCount: 1,
		WaveTilt: 0.6,
		CurveSegments: 12,
		SideStrands: 2,
		SideStrandWidth: 0.32,
		WhiteBacking: true,
		WhiteStreak: false,
		WhiteStreakWidth: 0.09,
	},
	Glint: { Enabled: true, DepartCount: 3, TrailCount: 1, ArriveCount: 5, Size: { Min: 1.4, Max: 3.6 }, LifeTicks: { Min: 2, Max: 4 } },
	Ink: {
		DepartSplashSize: 9,
		ArriveSplashSize: 10,
		ScatterSmokeSize: 9,
		SplashLift: 0.3,
		DepartDrops: 10,
		ScatterDrops: 12,
		TrailDrops: 2,
		StampDrops: 3,
		ArriveDrops: 12,
		DropSize: { Min: 0.35, Max: 1.2 },
		DropSpeed: { Min: 9, Max: 26 },
		DropLifeTicks: { Min: 3, Max: 6 },
		DropGravity: 60,
		WhiteDropRatio: 0.18,
		AlignDrops: true,
	},
	Ground: { BrushMarkSize: 9, DepartSplatSize: 8, ArriveSplatSize: 10, FadeStages: [0.05, 0.3, 0.55, 0.8], RayDistance: 1.5 },
	Camera: { BaseFov: 65, FovPunch: 4, FovRecover: 0.3 },
	Colors: { Ink: 0x000000, Paper: 0xffffff },
};

// 화면 패널에서 바꾸는 값
const settings = {
	timeScale: 1,
	showPath: false,
	auto: true,
	noCooldown: false,
	lighting: 1,
	paused: false,
	stepOnce: false, // true면 다음 프레임에 정확히 한 틱만큼만 진행한다
};

const HARD_END_EXTRA_TICKS = 6;
const FLIPBOOK_FRAMES = 16;
const PLAYER_HEIGHT = 5;
const PLAYER_RADIUS = 1;
const ROOT_HEIGHT = 3; // 발바닥에서 몸 중심(루트)까지
const WALK_SPEED = 16;
const GRAVITY = 120;
const JUMP_SPEED = 42;

const UP = new THREE.Vector3(0, 1, 0);
const rand = (min, max) => min + Math.random() * (max - min);
const randInt = (min, max) => Math.floor(rand(min, max + 1));
function randUnit(target = new THREE.Vector3()) {
	const y = rand(-1, 1);
	const angle = rand(0, Math.PI * 2);
	const r = Math.sqrt(1 - y * y);
	return target.set(r * Math.cos(angle), y, r * Math.sin(angle));
}
const ease = (x) => 1 - Math.pow(1 - THREE.MathUtils.clamp(x, 0, 1), Math.max(1, Config.Dash.EaseOutPower));

// ---------------------------------------------------------------------------
// 렌더러 / 장면
// ---------------------------------------------------------------------------
const canvas = document.getElementById("view");
let renderer;
try {
	renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
} catch (error) {
	document.getElementById("loading").textContent = "이 브라우저에서는 3D(WebGL)를 쓸 수 없어서 시연을 띄우지 못했다.";
	throw error;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9b9993);
scene.fog = new THREE.Fog(0x9b9993, 90, 330);

const camera = new THREE.PerspectiveCamera(Config.Camera.BaseFov, 1, 0.5, 900);

const hemiLight = new THREE.HemisphereLight(0xffffff, 0x77746e, 0.9);
scene.add(hemiLight);
const sunLight = new THREE.DirectionalLight(0xffffff, 1.3);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.left = -70;
sunLight.shadow.camera.right = 70;
sunLight.shadow.camera.top = 70;
sunLight.shadow.camera.bottom = -70;
sunLight.shadow.camera.near = 10;
sunLight.shadow.camera.far = 260;
sunLight.shadow.bias = -0.0008;
scene.add(sunLight);
scene.add(sunLight.target);
const SUN_OFFSET = new THREE.Vector3(55, 95, 40);

const LIGHTING = [
	{ name: "밝게", background: 0xd8d6cf, hemi: 1.25, sun: 1.6 },
	{ name: "중간", background: 0x9b9993, hemi: 0.9, sun: 1.3 },
	{ name: "어둡게", background: 0x1c1c1f, hemi: 0.2, sun: 0.38 },
];
function applyLighting(index) {
	const preset = LIGHTING[index];
	settings.lighting = index;
	scene.background.setHex(preset.background);
	scene.fog.color.setHex(preset.background);
	hemiLight.intensity = preset.hemi;
	sunLight.intensity = preset.sun;
}

// ---------------------------------------------------------------------------
// 임시 배경 (전부 무채색 상자·기둥) + 충돌 상자
// ---------------------------------------------------------------------------
const colliders = [];

function gray(value) {
	return new THREE.MeshLambertMaterial({ color: new THREE.Color(value, value, value) });
}

function addBox(cx, y0, cz, w, h, d, shade, options = {}) {
	const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), options.material || gray(shade));
	mesh.position.set(cx, y0 + h / 2, cz);
	mesh.castShadow = options.cast !== false;
	mesh.receiveShadow = true;
	scene.add(mesh);
	if (options.collide !== false) {
		colliders.push({ minX: cx - w / 2, maxX: cx + w / 2, minZ: cz - d / 2, maxZ: cz + d / 2, y0, y1: y0 + h });
	}
	return mesh;
}

function addCylinder(cx, y0, cz, radius, h, shade, options = {}) {
	const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * (options.taper || 1), h, options.sides || 16), gray(shade));
	mesh.position.set(cx, y0 + h / 2, cz);
	mesh.castShadow = options.cast !== false;
	mesh.receiveShadow = true;
	scene.add(mesh);
	if (options.collide !== false) {
		const r = radius * 0.9;
		colliders.push({ minX: cx - r, maxX: cx + r, minZ: cz - r, maxZ: cz + r, y0, y1: y0 + h });
	}
	return mesh;
}

function makeGroundTexture() {
	const size = 512;
	const tile = document.createElement("canvas");
	tile.width = tile.height = size;
	const context = tile.getContext("2d");
	context.fillStyle = "#ffffff";
	context.fillRect(0, 0, size, size);
	// 돌바닥 얼룩
	for (let i = 0; i < 70; i++) {
		const shade = Math.floor(rand(215, 245));
		const x = rand(0, size);
		const y = rand(0, size);
		const radius = rand(40, 130);
		const blot = context.createRadialGradient(x, y, 0, x, y, radius);
		blot.addColorStop(0, `rgba(${shade},${shade},${shade},${rand(0.12, 0.3)})`);
		blot.addColorStop(1, `rgba(${shade},${shade},${shade},0)`);
		context.fillStyle = blot;
		context.fillRect(x - radius, y - radius, radius * 2, radius * 2);
	}
	// 판석 줄눈 (2x2)
	context.strokeStyle = "rgba(120,120,120,0.85)";
	context.lineWidth = 5;
	context.strokeRect(0, 0, size, size);
	context.beginPath();
	context.moveTo(size / 2, 0);
	context.lineTo(size / 2, size);
	context.moveTo(0, size / 2);
	context.lineTo(size, size / 2);
	context.stroke();
	const texture = new THREE.CanvasTexture(tile);
	texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
	texture.colorSpace = THREE.SRGBColorSpace;
	texture.anisotropy = 8;
	return texture;
}

function buildWorld() {
	// 바닥
	const groundTexture = makeGroundTexture();
	groundTexture.repeat.set(700 / 16, 700 / 16);
	const ground = new THREE.Mesh(
		new THREE.PlaneGeometry(700, 700),
		new THREE.MeshLambertMaterial({ color: 0xc4c2bc, map: groundTexture })
	);
	ground.rotation.x = -Math.PI / 2;
	ground.receiveShadow = true;
	scene.add(ground);

	// 문(門): 기둥 둘 + 들보 + 지붕. 들보와 지붕은 머리 위라 충돌 없음
	addCylinder(-9, 0, -40, 1.4, 15, 0.3);
	addCylinder(9, 0, -40, 1.4, 15, 0.3);
	addBox(0, 13, -40, 26, 1.6, 1.8, 0.26, { collide: false });
	addBox(0, 15, -40, 32, 1.1, 4.5, 0.2, { collide: false });
	addBox(0, 16.1, -40, 28, 0.7, 3.2, 0.24, { collide: false });

	// 담장: 대쉬가 벽 앞에서 멈추는 것을 보여 준다
	addBox(30, 0, -10, 2, 8, 34, 0.62);
	addBox(30, 8, -10, 3.2, 0.8, 35, 0.3, { collide: false });

	// 단(壇)과 계단: 계단을 따라 올라가는 대쉬, 단 위에서 뛰어내리며 쓰는 공중 대쉬
	addBox(-36, 0, 10, 20, 5, 20, 0.7);
	for (let k = 1; k <= 4; k++) {
		const x0 = -26 + (4 - k) * 2.5;
		addBox(x0 + 1.25, 0, 10, 2.5, k, 12, 0.66 + k * 0.01);
	}
	for (const [x, z] of [[-45, 1], [-45, 19], [-27, 1], [-27, 19]]) {
		addBox(x, 5, z, 1.2, 1.6, 1.2, 0.34);
	}

	// 돌기둥·석등·수련용 말뚝
	addCylinder(16, 0, 14, 1.6, 9, 0.5);
	addCylinder(-14, 0, -16, 1.6, 9, 0.5);
	for (const [x, z] of [[-18, 34], [18, 34], [-18, -58], [18, -58]]) {
		addBox(x, 0, z, 2.2, 0.8, 2.2, 0.45);
		addBox(x, 0.8, z, 1, 3, 1, 0.55);
		addBox(x, 3.8, z, 2, 1.6, 2, 0.85);
		addBox(x, 5.4, z, 2.8, 0.5, 2.8, 0.3, { collide: false });
	}
	for (const [x, z] of [[8, 44], [0, 48], [-8, 44]]) {
		addCylinder(x, 0, z, 0.5, 5.2, 0.4, { sides: 8 });
		addBox(x, 3.6, z, 3.4, 0.5, 0.5, 0.4, { collide: false });
	}

	// 가장자리 대나무 숲(장식)
	const bamboo = new THREE.CylinderGeometry(0.35, 0.45, 1, 6);
	const bambooMaterial = gray(0.33);
	const bambooMesh = new THREE.InstancedMesh(bamboo, bambooMaterial, 220);
	const dummy = new THREE.Object3D();
	for (let i = 0; i < 220; i++) {
		const angle = rand(0, Math.PI * 2);
		const radius = rand(95, 150);
		const height = rand(28, 55);
		dummy.position.set(Math.cos(angle) * radius, height / 2, Math.sin(angle) * radius);
		dummy.rotation.set(rand(-0.06, 0.06), 0, rand(-0.06, 0.06));
		dummy.scale.set(1, height, 1);
		dummy.updateMatrix();
		bambooMesh.setMatrixAt(i, dummy.matrix);
	}
	scene.add(bambooMesh);

	// 먼 산(안개에 묻히는 실루엣)
	const mountainMaterial = new THREE.MeshBasicMaterial({ color: 0x555555 });
	for (let i = 0; i < 16; i++) {
		const angle = (i / 16) * Math.PI * 2 + rand(-0.12, 0.12);
		const radius = rand(250, 310);
		const height = rand(70, 170);
		const cone = new THREE.Mesh(new THREE.ConeGeometry(rand(60, 110), height, 6), mountainMaterial);
		cone.position.set(Math.cos(angle) * radius, height / 2 - 4, Math.sin(angle) * radius);
		cone.rotation.y = rand(0, Math.PI);
		scene.add(cone);
	}
}

// 발밑 바닥 높이: (x, z) 위에 있으면서 지금 발 높이에서 올라설 수 있는 가장 높은 윗면
function groundHeightAt(x, z, feetY, stepUp) {
	let best = 0;
	for (const c of colliders) {
		if (x >= c.minX && x <= c.maxX && z >= c.minZ && z <= c.maxZ && c.y1 <= feetY + stepUp && c.y1 > best) {
			best = c.y1;
		}
	}
	return best;
}

function isObstacle(c, feetY, stepUp) {
	return c.y1 > feetY + stepUp && c.y0 < feetY + PLAYER_HEIGHT;
}

function blockedAt(x, z, feetY, radius, stepUp) {
	for (const c of colliders) {
		if (!isObstacle(c, feetY, stepUp)) continue;
		const nx = THREE.MathUtils.clamp(x, c.minX, c.maxX);
		const nz = THREE.MathUtils.clamp(z, c.minZ, c.maxZ);
		const dx = x - nx;
		const dz = z - nz;
		if (dx * dx + dz * dz < radius * radius) return true;
	}
	return false;
}

// 원(플레이어)을 상자들 밖으로 밀어낸다
function resolveCollisions(position, feetY, radius, stepUp) {
	for (const c of colliders) {
		if (!isObstacle(c, feetY, stepUp)) continue;
		const nx = THREE.MathUtils.clamp(position.x, c.minX, c.maxX);
		const nz = THREE.MathUtils.clamp(position.z, c.minZ, c.maxZ);
		const dx = position.x - nx;
		const dz = position.z - nz;
		const distSq = dx * dx + dz * dz;
		if (distSq >= radius * radius) continue;
		if (distSq > 1e-8) {
			const dist = Math.sqrt(distSq);
			position.x = nx + (dx / dist) * radius;
			position.z = nz + (dz / dist) * radius;
		} else {
			// 중심이 상자 안: 가장 가까운 면으로 빼낸다
			const toMinX = position.x - c.minX;
			const toMaxX = c.maxX - position.x;
			const toMinZ = position.z - c.minZ;
			const toMaxZ = c.maxZ - position.z;
			const smallest = Math.min(toMinX, toMaxX, toMinZ, toMaxZ);
			if (smallest === toMinX) position.x = c.minX - radius;
			else if (smallest === toMaxX) position.x = c.maxX + radius;
			else if (smallest === toMinZ) position.z = c.minZ - radius;
			else position.z = c.maxZ + radius;
		}
	}
}

// 도착점 계산(DashSolver.luau와 같은 생각): 벽 앞에서 멈추고, 땅에서는 계단·턱을 따라간다
function solveDash(start, direction, grounded) {
	const cfg = Config.Dash;
	const steps = Math.max(1, Math.ceil(cfg.Distance / cfg.StepLength));
	const stepLength = cfg.Distance / steps;
	const path = [start.clone()];
	const position = start.clone();
	for (let i = 0; i < steps; i++) {
		const nx = position.x + direction.x * stepLength;
		const nz = position.z + direction.z * stepLength;
		if (blockedAt(nx, nz, position.y, cfg.WallRadius, grounded ? cfg.StepUpHeight : 0.3)) break;
		let ny = position.y;
		if (grounded) {
			const floor = groundHeightAt(nx, nz, position.y, cfg.StepUpHeight);
			if (position.y - floor <= cfg.StepDownHeight) ny = floor; // 낭떠러지면 높이를 유지한다
		}
		position.set(nx, ny, nz);
		path.push(position.clone());
	}
	return path;
}

// ---------------------------------------------------------------------------
// 임시 플레이어 (상자 인형)
// ---------------------------------------------------------------------------
function buildPlayerModel() {
	const group = new THREE.Group();
	const parts = []; // { mesh, size } — 잔상이 복제할 '보이는 파츠'
	const cloth = new THREE.MeshLambertMaterial({ color: 0xe4e4e4 });
	const dark = new THREE.MeshLambertMaterial({ color: 0x4a4a4a });
	const skin = new THREE.MeshLambertMaterial({ color: 0xf2f2f2 });
	const black = new THREE.MeshLambertMaterial({ color: 0x1b1b1b });

	function part(parent, geometry, size, material, x, y, z) {
		const mesh = new THREE.Mesh(geometry, material);
		mesh.position.set(x, y, z);
		mesh.castShadow = true;
		parent.add(mesh);
		parts.push({ mesh, size: new THREE.Vector3(size[0], size[1], size[2]) });
		return mesh;
	}
	const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);

	// 허리(엉덩이 높이)를 축으로 상체가 기운다
	const torsoPivot = new THREE.Group();
	torsoPivot.position.set(0, 2, 0);
	group.add(torsoPivot);
	part(torsoPivot, box(2, 2, 1), [2, 2, 1], cloth, 0, 1, 0);
	part(torsoPivot, box(2.1, 0.45, 1.1), [2.1, 0.45, 1.1], black, 0, 0.25, 0); // 허리띠
	part(torsoPivot, box(1.2, 1.2, 1.2), [1.2, 1.2, 1.2], skin, 0, 2.6, 0); // 머리
	part(torsoPivot, new THREE.ConeGeometry(1.5, 0.7, 16), [3, 0.7, 3], dark, 0, 3.4, 0); // 삿갓
	const sheath = part(torsoPivot, box(0.28, 3, 0.28), [0.28, 3, 0.28], black, 0, 1.15, -0.7); // 등에 멘 칼집
	sheath.rotation.z = 0.7;

	const armL = new THREE.Group();
	armL.position.set(-1.5, 2, 0);
	torsoPivot.add(armL);
	part(armL, box(1, 2, 1), [1, 2, 1], cloth, 0, -1, 0);
	const armR = new THREE.Group();
	armR.position.set(1.5, 2, 0);
	torsoPivot.add(armR);
	part(armR, box(1, 2, 1), [1, 2, 1], cloth, 0, -1, 0);

	const legL = new THREE.Group();
	legL.position.set(-0.5, 2, 0);
	group.add(legL);
	part(legL, box(1, 2, 1), [1, 2, 1], dark, 0, -1, 0);
	const legR = new THREE.Group();
	legR.position.set(0.5, 2, 0);
	group.add(legR);
	part(legR, box(1, 2, 1), [1, 2, 1], dark, 0, -1, 0);

	return { group, parts, torsoPivot, armL, armR, legL, legR };
}

class Player {
	constructor() {
		this.model = buildPlayerModel();
		scene.add(this.model.group);
		this.position = new THREE.Vector3(0, 0, 30); // 발바닥 위치
		this.velocityY = 0;
		this.yaw = Math.PI; // 모델의 앞은 +Z. 처음엔 문(−Z) 쪽을 본다
		this.grounded = true;
		this.state = "normal";
		this.walkPhase = 0;
		this.moveAmount = 0;
		this.hidden = false;
		this.cooldownUntil = 0;
		this.dash = null;
		this.session = null;
	}

	get facing() {
		return new THREE.Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw));
	}

	rootPosition(target = new THREE.Vector3()) {
		return target.copy(this.position).setY(this.position.y + ROOT_HEIGHT);
	}

	setHidden(hidden) {
		this.hidden = hidden;
		this.model.group.visible = !hidden;
	}

	canDash(now) {
		if (this.state !== "normal") return false;
		if (this.session && !this.session.revealed) return false;
		return settings.noCooldown || now >= this.cooldownUntil;
	}

	// 대쉬 시작: 도착점 계산 → 이펙트 0틱 즉시 실행 → 이동 시작
	startDash(direction, now) {
		if (!this.canDash(now)) return false;
		const flat = new THREE.Vector3(direction.x, 0, direction.z);
		if (flat.lengthSq() < 1e-6) flat.copy(this.facing);
		flat.normalize();
		this.yaw = Math.atan2(flat.x, flat.z);

		const path = solveDash(this.position, flat, this.grounded);
		const timeline = buildTimeline();
		this.dash = { path, direction: flat, elapsed: 0, duration: timeline.moveDuration, grounded: this.grounded };
		this.state = "dash";
		this.cooldownUntil = now + Config.Dash.Cooldown;
		this.velocityY = 0;
		this.applyPose(0);
		this.syncModel();
		this.session = new DashSession(this, path[0], path[path.length - 1], flat, timeline);
		return true;
	}

	samplePath(alpha) {
		const path = this.dash.path;
		if (path.length === 1) return path[0];
		const scaled = THREE.MathUtils.clamp(alpha, 0, 1) * (path.length - 1);
		const index = Math.min(path.length - 2, Math.floor(scaled));
		return new THREE.Vector3().lerpVectors(path[index], path[index + 1], scaled - index);
	}

	update(dt, moveDirection, wantJump) {
		if (this.state === "dash") {
			const dash = this.dash;
			dash.elapsed += dt;
			const progress = dash.elapsed / dash.duration;
			this.position.copy(this.samplePath(ease(progress)));
			this.applyPose(Math.min(1, progress));
			if (progress >= 1) {
				this.state = "normal";
				this.velocityY = 0;
				const floor = groundHeightAt(this.position.x, this.position.z, this.position.y, 0.3);
				this.grounded = this.position.y - floor < 0.05;
			}
			this.syncModel();
			return;
		}

		// 걷기 (부드럽게, 매 프레임)
		const moving = moveDirection.lengthSq() > 1e-4;
		if (moving) {
			const amount = Math.min(1, moveDirection.length());
			this.position.x += (moveDirection.x / moveDirection.length()) * amount * WALK_SPEED * dt;
			this.position.z += (moveDirection.z / moveDirection.length()) * amount * WALK_SPEED * dt;
			const targetYaw = Math.atan2(moveDirection.x, moveDirection.z);
			let delta = targetYaw - this.yaw;
			delta = Math.atan2(Math.sin(delta), Math.cos(delta));
			this.yaw += delta * Math.min(1, dt * 14);
			this.walkPhase += dt * 11 * amount;
			this.moveAmount += (amount - this.moveAmount) * Math.min(1, dt * 12);
		} else {
			this.moveAmount += (0 - this.moveAmount) * Math.min(1, dt * 12);
		}
		resolveCollisions(this.position, this.position.y, PLAYER_RADIUS, this.grounded ? Config.Dash.StepUpHeight : 0.3);

		// 높이
		if (this.grounded) {
			const floor = groundHeightAt(this.position.x, this.position.z, this.position.y, Config.Dash.StepUpHeight);
			if (wantJump) {
				this.grounded = false;
				this.velocityY = JUMP_SPEED;
			} else if (this.position.y - floor > 1.3) {
				this.grounded = false; // 턱에서 걸어 나감
				this.velocityY = 0;
			} else if (floor > this.position.y) {
				this.position.y = Math.min(floor, this.position.y + 26 * dt); // 계단은 살짝 부드럽게 오른다
			} else {
				this.position.y = floor;
			}
		}
		if (!this.grounded) {
			this.velocityY -= GRAVITY * dt;
			this.position.y += this.velocityY * dt;
			const floor = groundHeightAt(this.position.x, this.position.z, this.position.y - this.velocityY * dt, 0.3);
			if (this.velocityY <= 0 && this.position.y <= floor) {
				this.position.y = floor;
				this.velocityY = 0;
				this.grounded = true;
			}
		}
		this.applyPose(-1);
		this.syncModel();
	}

	// progress < 0 이면 평소 자세, 0~1이면 대쉬 자세(출발 → 도착)
	applyPose(progress) {
		const m = this.model;
		if (progress >= 0) {
			const out = 1 - progress;
			const slash = THREE.MathUtils.smoothstep(progress, 0.55, 1);
			m.torsoPivot.rotation.set(0.2 + 0.4 * out, 0, 0);
			m.legL.rotation.set(-0.2 - 0.65 * out, 0, 0);
			m.legR.rotation.set(0.15 + 0.65 * out, 0, 0);
			m.armL.rotation.set(0.9 * out + 0.15, 0, -0.2);
			m.armR.rotation.set(THREE.MathUtils.lerp(0.95, -1.3, slash), 0, 0.2 + 0.4 * slash);
			return;
		}
		if (!this.grounded) {
			m.torsoPivot.rotation.set(0.12, 0, 0);
			m.legL.rotation.set(-0.5, 0, 0);
			m.legR.rotation.set(0.35, 0, 0);
			m.armL.rotation.set(-0.4, 0, -0.7);
			m.armR.rotation.set(-0.4, 0, 0.7);
			return;
		}
		const swing = Math.sin(this.walkPhase) * 0.6 * this.moveAmount;
		m.torsoPivot.rotation.set(0.1 * this.moveAmount, 0, 0);
		m.legL.rotation.set(swing, 0, 0);
		m.legR.rotation.set(-swing, 0, 0);
		m.armL.rotation.set(-swing * 0.8, 0, -0.06);
		m.armR.rotation.set(swing * 0.8, 0, 0.06);
	}

	syncModel() {
		this.model.group.position.copy(this.position);
		this.model.group.rotation.y = this.yaw;
		this.model.group.updateMatrixWorld(true);
	}
}

// ---------------------------------------------------------------------------
// 스텝 클록 타임라인 (StepClock.BuildTimeline 과 같은 계산)
// ---------------------------------------------------------------------------
function buildTimeline() {
	const fps = THREE.MathUtils.clamp(Config.Clock.Fps, 8, 15);
	const dt = 1 / fps;
	const timeline = Config.Timeline;
	const afterimage = Config.Afterimage;
	const reappearEnd = Math.max(timeline.ReappearEnd, 2 * dt);
	const toTick = (seconds) => Math.floor(seconds * fps + 0.5);

	const arriveTick = Math.max(2, toTick(reappearEnd));
	const departCap = THREE.MathUtils.clamp(Math.round(afterimage.DepartCount), 1, 3);
	const departWindow = Math.max(1, Math.ceil(timeline.VanishEnd * fps - 1e-4));
	const departFrames = Math.min(departCap, departWindow, arriveTick - 1);
	const arriveCap = THREE.MathUtils.clamp(Math.round(afterimage.ArriveCount), 1, 3);
	let firstArriveTick = Math.max(toTick(timeline.ReappearStart), arriveTick - arriveCap + 1);
	firstArriveTick = THREE.MathUtils.clamp(firstArriveTick, departFrames, arriveTick);
	const revealTick = arriveTick + 1;
	const lingerSeconds = Math.max(0, timeline.LingerEnd - timeline.ReappearEnd);
	const lingerEndTick = Math.max(revealTick + 2, arriveTick + Math.floor(lingerSeconds * fps + 0.5));
	return { fps, dt, departFrames, firstArriveTick, arriveTick, revealTick, lingerEndTick, moveDuration: arriveTick * dt };
}

// ---------------------------------------------------------------------------
// 이펙트 부품 + 풀 (InkFx.luau 에 해당)
// ---------------------------------------------------------------------------
const fxRoot = new THREE.Group();
scene.add(fxRoot);
const textures = {};

class Pool {
	constructor(create, max) {
		this.create = create;
		this.max = max;
		this.free = [];
		this.total = 0;
	}
	acquire() {
		if (this.free.length > 0) return this.free.pop();
		if (this.total >= this.max) return null; // 가득 차면 그 요소만 생략한다
		this.total += 1;
		return this.create();
	}
	release(unit) {
		this.free.push(unit);
	}
}

function inkMaterialOptions() {
	return { transparent: true, depthWrite: false, fog: false, toneMapped: false };
}

// 먹방울: 카메라를 보는 스프라이트. 틱마다 한 번씩만 자리를 옮긴다
const spritePool = new Pool(() => {
	const sprite = new THREE.Sprite(new THREE.SpriteMaterial(inkMaterialOptions()));
	sprite.renderOrder = 20;
	sprite.visible = false;
	fxRoot.add(sprite);
	return sprite;
}, 220);

// 플립북(먹 튀김 / 먹 번짐): 4x4 장면을 틱마다 한 칸씩 넘긴다
const flipbookPool = new Pool(() => {
	const maps = {
		splash: textures.splash.clone(),
		smoke: textures.smoke.clone(),
	};
	for (const map of Object.values(maps)) {
		map.repeat.set(0.25, 0.25);
		map.needsUpdate = true;
	}
	const sprite = new THREE.Sprite(new THREE.SpriteMaterial(inkMaterialOptions()));
	sprite.renderOrder = 20;
	sprite.visible = false;
	fxRoot.add(sprite);
	return { sprite, maps, map: null };
}, 16);

function setFlipbookFrame(unit, frame) {
	const index = Math.min(FLIPBOOK_FRAMES - 1, Math.max(0, frame));
	unit.map.offset.set((index % 4) / 4, 1 - (Math.floor(index / 4) + 1) / 4);
}

// 붓획 한 마디 / 보일링 획: 두 점을 잇는, 카메라를 보는 띠.
// 3차 베지어로 휠 수 있다(로블록스 Beam의 CurveSize0/1 과 같은 방식).
const RIBBON_SEGMENTS = 12;
const activeRibbons = new Set();
class Ribbon {
	constructor() {
		this.p0 = new THREE.Vector3();
		this.p1 = new THREE.Vector3();
		this.p2 = new THREE.Vector3();
		this.p3 = new THREE.Vector3();
		this.widthFrom = 1;
		this.widthTo = 1;
		const count = (RIBBON_SEGMENTS + 1) * 2;
		const uv = new Float32Array(count * 2);
		const index = [];
		for (let i = 0; i <= RIBBON_SEGMENTS; i++) {
			uv.set([i / RIBBON_SEGMENTS, 0, i / RIBBON_SEGMENTS, 1], i * 4);
			if (i < RIBBON_SEGMENTS) index.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 2, i * 2 + 3, i * 2 + 1);
		}
		this.geometry = new THREE.BufferGeometry();
		this.geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(count * 3), 3));
		this.geometry.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
		this.geometry.setIndex(index);
		this.material = new THREE.MeshBasicMaterial({ ...inkMaterialOptions(), side: THREE.DoubleSide });
		this.mesh = new THREE.Mesh(this.geometry, this.material);
		this.mesh.frustumCulled = false;
		this.mesh.renderOrder = 20;
		this.mesh.visible = false;
		fxRoot.add(this.mesh);
	}
	set(from, to, widthFrom, widthTo, color, transparency, map, renderOrder = 20) {
		this.p0.copy(from);
		this.p3.copy(to);
		// 기본은 곧은 띠. 휘게 하려면 이어서 setCurve 를 부른다
		this.p1.lerpVectors(from, to, 1 / 3);
		this.p2.lerpVectors(from, to, 2 / 3);
		this.widthFrom = widthFrom;
		this.widthTo = widthTo;
		this.material.color.setHex(color);
		this.material.opacity = 1 - transparency;
		if (this.material.map !== map) {
			this.material.map = map;
			this.material.needsUpdate = true;
		}
		this.mesh.renderOrder = renderOrder;
		this.mesh.visible = true;
		activeRibbons.add(this);
		this.face(camera.position);
	}
	// 양 끝에서 나아가는 방향(단위 벡터)과 제어점까지의 거리로 휜다
	setCurve(tangentFrom, tangentTo, curveFrom, curveTo) {
		this.p1.copy(this.p0).addScaledVector(tangentFrom, curveFrom);
		this.p2.copy(this.p3).addScaledVector(tangentTo, -curveTo);
		this.face(camera.position);
	}
	face(cameraPosition) {
		const p = this.geometry.attributes.position;
		const { p0, p1, p2, p3 } = this;
		for (let i = 0; i <= RIBBON_SEGMENTS; i++) {
			const t = i / RIBBON_SEGMENTS;
			const m = 1 - t;
			const point = _a
				.copy(p0)
				.multiplyScalar(m * m * m)
				.addScaledVector(p1, 3 * m * m * t)
				.addScaledVector(p2, 3 * m * t * t)
				.addScaledVector(p3, t * t * t);
			const along = _b
				.subVectors(p1, p0)
				.multiplyScalar(3 * m * m)
				.addScaledVector(_d.subVectors(p2, p1), 6 * m * t)
				.addScaledVector(_d.subVectors(p3, p2), 3 * t * t);
			if (along.lengthSq() < 1e-10) along.subVectors(p3, p0);
			const side = _c.crossVectors(along, _d.subVectors(point, cameraPosition));
			if (side.lengthSq() < 1e-8) side.crossVectors(along, UP);
			if (side.lengthSq() < 1e-8) side.set(1, 0, 0);
			side.normalize();
			const half = (this.widthFrom + (this.widthTo - this.widthFrom) * t) / 2;
			p.setXYZ(i * 2, point.x - side.x * half, point.y - side.y * half, point.z - side.z * half);
			p.setXYZ(i * 2 + 1, point.x + side.x * half, point.y + side.y * half, point.z + side.z * half);
		}
		p.needsUpdate = true;
	}
	hide() {
		this.mesh.visible = false;
		activeRibbons.delete(this);
	}
}
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _d = new THREE.Vector3();
const ribbonPool = new Pool(() => new Ribbon(), 140);

// 바닥 자국: 바닥에 눕힌 그림. 텍스처의 위쪽이 지정한 방향을 보게 돌린다
const groundMarkPool = new Pool(() => {
	const material = new THREE.MeshBasicMaterial({ ...inkMaterialOptions(), polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
	const plane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), material);
	plane.rotation.x = -Math.PI / 2;
	const holder = new THREE.Group();
	holder.add(plane);
	holder.renderOrder = 5;
	plane.renderOrder = 5;
	holder.visible = false;
	fxRoot.add(holder);
	return { holder, plane, material };
}, 24);

function placeGroundMark(position, topDirection, size, color, transparency, map) {
	const unit = groundMarkPool.acquire();
	if (!unit) return null;
	unit.holder.position.set(position.x, position.y + 0.05, position.z);
	unit.holder.rotation.y = Math.atan2(-topDirection.x, -topDirection.z);
	unit.plane.scale.set(size, size, 1);
	unit.material.color.setHex(color);
	unit.material.opacity = 1 - transparency;
	if (unit.material.map !== map) {
		unit.material.map = map;
		unit.material.needsUpdate = true;
	}
	unit.holder.visible = true;
	return unit;
}

// ---------------------------------------------------------------------------
// 잔상 = 포즈 스냅샷 (Afterimage.luau 에 해당)
//   보이는 파츠만 그 순간의 자세로 찍어 낸 검은 실루엣 + 흰 테두리 + 주변의 떨리는 먹 획
// ---------------------------------------------------------------------------
const depthOnlyMaterial = new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true, fog: false });

class Silhouette {
	constructor(parts) {
		this.group = new THREE.Group();
		this.group.visible = false;
		fxRoot.add(this.group);
		this.fillMaterial = new THREE.MeshBasicMaterial({ ...inkMaterialOptions() });
		this.lineMaterial = new THREE.MeshBasicMaterial({ ...inkMaterialOptions(), side: THREE.BackSide });
		this.entries = parts.map((source) => {
			const geometry = source.mesh.geometry;
			// 겹치는 파츠가 겹쳐 칠해지지 않도록: 깊이만 먼저 쓰고(10) → 테두리(11) → 실루엣(12)
			const depth = new THREE.Mesh(geometry, depthOnlyMaterial);
			const line = new THREE.Mesh(geometry, this.lineMaterial);
			const fill = new THREE.Mesh(geometry, this.fillMaterial);
			depth.renderOrder = 10;
			line.renderOrder = 11;
			fill.renderOrder = 12;
			for (const mesh of [depth, line, fill]) {
				mesh.matrixAutoUpdate = false;
				this.group.add(mesh);
			}
			const t = Config.Afterimage.OutlineThickness * 2;
			const grow = new THREE.Matrix4().makeScale(1 + t / source.size.x, 1 + t / source.size.y, 1 + t / source.size.z);
			return { source, depth, line, fill, grow, matrix: new THREE.Matrix4() };
		});
		this.strokes = [];
		this.direction = new THREE.Vector3();
		this.transparency = 0;
		this.strokeColor = 0;
	}

	capture(direction, inverted, strokeCount) {
		const cfg = Config.Afterimage;
		const bodyColor = inverted ? Config.Colors.Paper : Config.Colors.Ink;
		const lineColor = inverted ? Config.Colors.Ink : Config.Colors.Paper;
		this.fillMaterial.color.setHex(bodyColor);
		this.lineMaterial.color.setHex(lineColor);
		this.strokeColor = bodyColor;
		this.direction.copy(direction);
		for (const entry of this.entries) {
			entry.matrix.copy(entry.source.mesh.matrixWorld);
			entry.depth.matrix.copy(entry.matrix);
			entry.fill.matrix.copy(entry.matrix);
			entry.line.matrix.multiplyMatrices(entry.matrix, entry.grow);
			entry.line.visible = cfg.Outline;
			for (const mesh of [entry.depth, entry.line, entry.fill]) mesh.matrixWorldNeedsUpdate = true;
		}
		this.group.visible = true;
		for (let i = 0; i < strokeCount; i++) {
			const ribbon = ribbonPool.acquire();
			if (!ribbon) break;
			this.strokes.push(ribbon);
		}
		this.setTransparency(cfg.FadeStages[0] ?? 0.15);
		this.boil();
	}

	setTransparency(transparency) {
		this.transparency = transparency;
		this.fillMaterial.opacity = 1 - transparency;
		this.lineMaterial.opacity = 1 - transparency;
		for (const ribbon of this.strokes) ribbon.material.opacity = 1 - transparency;
	}

	// 손그림 보일링: 주변 먹 획의 위치·방향을 다시 뽑는다(틱마다 호출)
	boil() {
		const cfg = Config.Afterimage;
		for (const ribbon of this.strokes) {
			const entry = this.entries[randInt(0, this.entries.length - 1)];
			const size = entry.source.size;
			const from = new THREE.Vector3(rand(-0.5, 0.5) * size.x, rand(-0.5, 0.5) * size.y, rand(-0.5, 0.5) * size.z)
				.multiplyScalar(1.15)
				.applyMatrix4(entry.matrix);
			const direction = randUnit().multiplyScalar(cfg.BoilSpread).sub(this.direction);
			if (direction.lengthSq() < 1e-6) randUnit(direction);
			direction.normalize();
			const length = rand(cfg.BoilLength.Min, cfg.BoilLength.Max);
			const width = rand(cfg.BoilWidth.Min, cfg.BoilWidth.Max);
			const to = from.clone().addScaledVector(direction, length);
			ribbon.set(from, to, width, width * 0.25, this.strokeColor, this.transparency, textures.brushTail);
		}
	}

	partPositions() {
		return this.entries.map((entry) => new THREE.Vector3().setFromMatrixPosition(entry.matrix));
	}

	release() {
		this.group.visible = false;
		for (const ribbon of this.strokes) {
			ribbon.hide();
			ribbonPool.release(ribbon);
		}
		this.strokes.length = 0;
	}
}
let silhouettePool = null;

// ---------------------------------------------------------------------------
// 카메라 FOV 펀치 (부드럽게 복귀)
// ---------------------------------------------------------------------------
const fovPunches = [];
function punchFov() {
	if (Config.Camera.FovPunch !== 0) fovPunches.push({ age: 0, amount: Config.Camera.FovPunch });
}
function updateFov(dt) {
	let extra = 0;
	for (let i = fovPunches.length - 1; i >= 0; i--) {
		const punch = fovPunches[i];
		punch.age += dt;
		const x = punch.age / Math.max(0.05, Config.Camera.FovRecover);
		if (x >= 1) fovPunches.splice(i, 1);
		else extra += punch.amount * (1 - x) * (1 - x);
	}
	const fov = Config.Camera.BaseFov + extra;
	if (Math.abs(camera.fov - fov) > 1e-4) {
		camera.fov = fov;
		camera.updateProjectionMatrix();
	}
}

// ---------------------------------------------------------------------------
// 경로 표시(디버그)
// ---------------------------------------------------------------------------
const debugMarkers = [];
const debugGeometry = new THREE.SphereGeometry(0.35, 8, 6);
const debugMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false, depthTest: false, transparent: true });
function debugMarker(position, life) {
	const mesh = new THREE.Mesh(debugGeometry, debugMaterial);
	mesh.position.copy(position);
	mesh.renderOrder = 30;
	scene.add(mesh);
	debugMarkers.push({ mesh, life });
}
function debugLine(from, to, life) {
	const geometry = new THREE.BufferGeometry().setFromPoints([from, to]);
	const mesh = new THREE.Line(geometry, new THREE.LineBasicMaterial({ color: 0xffffff, fog: false, depthTest: false, transparent: true }));
	mesh.renderOrder = 30;
	scene.add(mesh);
	debugMarkers.push({ mesh, life, owned: true });
}
function updateDebug(dt) {
	for (let i = debugMarkers.length - 1; i >= 0; i--) {
		const marker = debugMarkers[i];
		marker.life -= dt;
		if (marker.life <= 0) {
			scene.remove(marker.mesh);
			if (marker.owned) {
				marker.mesh.geometry.dispose();
				marker.mesh.material.dispose();
			}
			debugMarkers.splice(i, 1);
		}
	}
}

// ---------------------------------------------------------------------------
// 대쉬 한 번의 연출 (DashVFX.luau 의 Session 에 해당)
// ---------------------------------------------------------------------------
const activeSessions = [];

// 먹방울 그림(머리가 아래쪽)을 화면에서 얼마나 돌려야 날아가는 쪽을 보는지(라디안, 반시계). 알 수 없으면 null
const _pa = new THREE.Vector3();
const _pb = new THREE.Vector3();
function dropScreenRotation(position, velocity) {
	if (velocity.lengthSq() < 1e-6) return null;
	_pa.copy(position).project(camera);
	_pb.copy(velocity).normalize().add(position).project(camera);
	if (_pa.z > 1 || _pb.z > 1) return null; // 카메라 뒤
	const dx = (_pb.x - _pa.x) * camera.aspect;
	const dy = _pb.y - _pa.y;
	if (dx * dx + dy * dy < 1e-10) return null;
	return Math.atan2(dx, -dy);
}

class DashSession {
	constructor(player, startFeet, endFeet, direction, timeline) {
		this.player = player;
		this.direction = direction.clone();
		this.timeline = timeline;
		this.tick = 0;
		this.accumulator = 0;
		this.revealed = false;
		this.ended = false;
		this.lingerStart = null;
		this.strokeStage = 0;
		this.groundStage = 0;
		this.silhouettes = [];
		this.drops = [];
		this.flipbooks = [];
		this.groundMarks = [];
		this.strokeSegments = [];
		this.glints = [];
		this.startRoot = new THREE.Vector3(startFeet.x, startFeet.y + ROOT_HEIGHT, startFeet.z);
		const firstNode = this.startRoot.clone().addScaledVector(UP, Config.Stroke.HeightOffset);
		this.strokeLength = Math.max(1, Math.hypot(endFeet.x - startFeet.x, endFeet.z - startFeet.z)); // 계획한 수평 이동 거리
		// 짧은 대쉬에서는 물결이 획보다 커지지 않게 줄인다
		this.waveAmplitude = Math.min(Math.max(0, Config.Stroke.WaveAmplitude), this.strokeLength * 0.14);
		this.waveCount = Math.max(0, Config.Stroke.WaveCount);
		this.strands = this.buildStrands(firstNode);
		this.lastStrokeBase = firstNode.clone();
		this.lastStrokeS = 0;
		this.stage = "출발";

		if (settings.showPath) {
			const lift = new THREE.Vector3(0, ROOT_HEIGHT, 0);
			debugLine(startFeet.clone().add(lift), endFeet.clone().add(lift), 4);
		}
		activeSessions.push(this);
		this.step(0); // 0틱은 입력 즉시 실행한다
	}

	// 공용 스텝 클록: 틱 간격이 찰 때만 step 을 부른다. 틱 사이에는 아무것도 바꾸지 않는다
	advance(dt) {
		if (this.ended) return;
		this.accumulator += dt;
		let steps = 0;
		while (this.accumulator >= this.timeline.dt && steps < 5 && !this.ended) {
			this.accumulator -= this.timeline.dt;
			this.tick += 1;
			steps += 1;
			this.step(this.tick);
		}
	}

	isEmpty() {
		return (
			this.silhouettes.length === 0 &&
			this.drops.length === 0 &&
			this.glints.length === 0 &&
			this.strokeSegments.length === 0 &&
			this.groundMarks.length === 0 &&
			this.flipbooks.length === 0
		);
	}

	// ---- 먹방울 / 플립북 / 바닥 자국
	burstDrops(origins, count, bias, originSpread) {
		const ink = Config.Ink;
		const maps = [textures.dropA, textures.dropB, textures.dropC];
		for (let i = 0; i < count; i++) {
			const direction = randUnit().multiplyScalar(0.9).add(bias);
			if (direction.lengthSq() < 1e-6) direction.copy(UP);
			direction.normalize();
			const origin = origins[randInt(0, origins.length - 1)].clone().add(randUnit().multiplyScalar(originSpread));
			const sprite = spritePool.acquire();
			if (!sprite) break;
			const size = rand(ink.DropSize.Min, ink.DropSize.Max);
			const map = maps[randInt(0, maps.length - 1)];
			if (sprite.material.map !== map) {
				sprite.material.map = map;
				sprite.material.needsUpdate = true;
			}
			sprite.material.color.setHex(Math.random() < ink.WhiteDropRatio ? Config.Colors.Paper : Config.Colors.Ink);
			const velocity = direction.multiplyScalar(rand(ink.DropSpeed.Min, ink.DropSpeed.Max));
			sprite.material.rotation = (ink.AlignDrops ? dropScreenRotation(origin, velocity) : null) ?? rand(0, Math.PI * 2);
			sprite.material.opacity = 1;
			sprite.scale.set(size, size, 1);
			sprite.position.copy(origin);
			sprite.visible = true;
			this.drops.push({
				sprite,
				position: origin,
				velocity,
				bornTick: this.tick,
				dieTick: this.tick + randInt(ink.DropLifeTicks.Min, ink.DropLifeTicks.Max),
			});
		}
	}

	updateDrops(tick) {
		const dt = this.timeline.dt;
		for (let i = this.drops.length - 1; i >= 0; i--) {
			const drop = this.drops[i];
			if (tick >= drop.dieTick) {
				drop.sprite.visible = false;
				spritePool.release(drop.sprite);
				this.drops.splice(i, 1);
			} else if (tick > drop.bornTick) {
				drop.velocity.y -= Config.Ink.DropGravity * dt;
				drop.position.addScaledVector(drop.velocity, dt);
				drop.sprite.position.copy(drop.position); // 틱 사이에는 멈춰 있다
				if (Config.Ink.AlignDrops) {
					const rotation = dropScreenRotation(drop.position, drop.velocity);
					if (rotation !== null) drop.sprite.material.rotation = rotation;
				}
			}
		}
	}

	// 흰 반짝임: 제자리에서 틱마다 작아지며 깜빡인다
	spawnGlints(origin, count, spread) {
		const cfg = Config.Glint;
		if (!cfg.Enabled || !textures.glint) return;
		for (let i = 0; i < count; i++) {
			const sprite = spritePool.acquire();
			if (!sprite) break;
			const size = rand(cfg.Size.Min, cfg.Size.Max);
			if (sprite.material.map !== textures.glint) {
				sprite.material.map = textures.glint;
				sprite.material.needsUpdate = true;
			}
			sprite.material.color.setHex(Config.Colors.Paper);
			sprite.material.rotation = 0;
			sprite.material.opacity = 1;
			sprite.scale.set(size, size, 1);
			sprite.position.copy(origin).add(randUnit().multiplyScalar(spread * rand(0.3, 1)));
			sprite.visible = true;
			this.glints.push({ sprite, size, bornTick: this.tick, dieTick: this.tick + randInt(cfg.LifeTicks.Min, cfg.LifeTicks.Max) });
		}
	}

	updateGlints(tick) {
		for (let i = this.glints.length - 1; i >= 0; i--) {
			const glint = this.glints[i];
			if (tick >= glint.dieTick) {
				glint.sprite.visible = false;
				spritePool.release(glint.sprite);
				this.glints.splice(i, 1);
			} else if (tick > glint.bornTick) {
				const age = (tick - glint.bornTick) / (glint.dieTick - glint.bornTick);
				const size = glint.size * (1 - 0.75 * age);
				glint.sprite.scale.set(size, size, 1);
				glint.sprite.material.rotation = (tick - glint.bornTick) % 2 === 1 ? Math.PI / 4 : 0;
			}
		}
	}

	playFlipbook(kind, position, size) {
		const unit = flipbookPool.acquire();
		if (!unit) return;
		unit.map = unit.maps[kind];
		unit.sprite.material.map = unit.map;
		unit.sprite.material.color.setHex(Config.Colors.Ink);
		unit.sprite.material.rotation = rand(0, Math.PI * 2);
		unit.sprite.material.needsUpdate = true;
		unit.sprite.scale.set(size, size, 1);
		unit.sprite.position.copy(position);
		unit.sprite.visible = true;
		setFlipbookFrame(unit, 0);
		this.flipbooks.push({ unit, startTick: this.tick });
	}

	updateFlipbooks(tick) {
		for (let i = this.flipbooks.length - 1; i >= 0; i--) {
			const entry = this.flipbooks[i];
			const frame = tick - entry.startTick;
			if (frame >= FLIPBOOK_FRAMES) {
				entry.unit.sprite.visible = false;
				flipbookPool.release(entry.unit);
				this.flipbooks.splice(i, 1);
			} else {
				setFlipbookFrame(entry.unit, frame);
			}
		}
	}

	addGroundMark(unit) {
		if (unit) this.groundMarks.push(unit);
	}

	findGround(root) {
		const feetY = root.y - ROOT_HEIGHT;
		const floor = groundHeightAt(root.x, root.z, feetY, 0.3);
		if (feetY - floor > Config.Ground.RayDistance) return null; // 떠 있다(점프·공중 대쉬): 바닥 자국 생략
		return new THREE.Vector3(root.x, floor, root.z);
	}

	// ---- 잔상
	spawnSilhouette(tick, isFinal) {
		const silhouette = silhouettePool.acquire();
		if (!silhouette) return null;
		this.player.model.group.updateMatrixWorld(true);
		silhouette.capture(this.direction, isFinal && Config.Afterimage.InvertLastFrame, Config.Afterimage.BoilStrokes);
		this.silhouettes.push({ silhouette, born: tick, stage: 1, frozen: isFinal }); // 마지막 잔상은 본체가 드러날 때까지 첫 단계에 머문다
		return silhouette;
	}

	updateSilhouettes(tick) {
		const stages = Config.Afterimage.FadeStages;
		const hold = Math.max(1, Config.Afterimage.StageHoldTicks);
		for (let i = this.silhouettes.length - 1; i >= 0; i--) {
			const entry = this.silhouettes[i];
			const stage = entry.frozen ? 1 : Math.floor((tick - entry.born) / hold) + 1;
			if (stage > stages.length) {
				entry.silhouette.release();
				silhouettePool.release(entry.silhouette);
				this.silhouettes.splice(i, 1);
			} else {
				if (stage !== entry.stage) {
					entry.stage = stage;
					entry.silhouette.setTransparency(stages[stage - 1]); // 단계로만 끊어서 바꾼다
				}
				if (tick > entry.born) entry.silhouette.boil();
			}
		}
	}

	// ---- 붓획: 여러 가닥이 굽이치며 흐른다. 틱마다 한 마디씩 늘린다
	// 가닥: 본 획 1개 + 곁가닥(가는 먹 줄기) + 흰 결
	buildStrands(firstNode) {
		const cfg = Config.Stroke;
		const side = new THREE.Vector3().crossVectors(this.direction, UP);
		const flip = Math.random() < 0.5 ? 1 : -1;
		const basePhase = 0; // 먼저 솟았다가 가라앉는다(아래쪽은 바닥 때문에 얕다)
		const strands = [];
		const ink = { full: textures.brushFull, head: textures.brushHead, body: textures.brushBody, tail: textures.brushTail };
		const white = { full: textures.brushWhiteFull, head: textures.brushWhiteHead, body: textures.brushWhiteBody, tail: textures.brushWhiteTail };
		const add = (sideSign, phase, amplitude, offset, width, color, renderOrder, maps = ink, dry = false) => {
			strands.push({
				maps, // 이 가닥이 쓰는 텍스처 묶음
				axis: UP.clone().addScaledVector(side, cfg.WaveTilt * sideSign).normalize(), // 물결이 출렁이는 방향
				phase,
				amplitude,
				offset,
				width,
				color,
				renderOrder,
				dry, // 늘 마른 붓끝 텍스처로(군데군데 끊긴다)
				segments: [],
				lastNode: firstNode.clone(),
				lastS: 0,
				lastWidth: cfg.Width * width,
			});
		};
		add(flip, basePhase, 1, 0, 1, Config.Colors.Ink, 20);
		// 흰 바탕: 본 획과 똑같은 길을 가는 흰 획을 바로 뒤에 깐다(빈 줄이 흰 결로 비친다)
		if (cfg.WhiteBacking) add(flip, basePhase, 1, 0, 1, Config.Colors.Paper, 19, white);
		for (let i = 1; i <= cfg.SideStrands; i++) {
			const sign = i % 2 === 1 ? 1 : -1;
			add(-flip * sign, basePhase + sign * rand(0.7, 1.4), rand(1.3, 1.9), sign * cfg.Width * rand(0.25, 0.5), cfg.SideStrandWidth * rand(0.8, 1.2), Config.Colors.Ink, 20);
		}
		if (cfg.WhiteStreak) add(flip, basePhase + 0.5, 1.15, cfg.Width * 0.12, cfg.WhiteStreakWidth, Config.Colors.Paper, 21, ink, true);
		return strands;
	}

	// 가닥이 경로 진행도 s(0~1)에서 경로로부터 벗어나는 양
	waveOffset(strand, s, target = new THREE.Vector3()) {
		const smooth = (x) => {
			const c = THREE.MathUtils.clamp(x, 0, 1);
			return c * c * (3 - 2 * c);
		};
		const envelope = smooth(s * 6) * smooth((1 - s) * 6); // 양 끝에서는 경로에 붙는다
		const swing = Math.sin(2 * Math.PI * this.waveCount * s + strand.phase);
		target.copy(strand.axis).multiplyScalar((this.waveAmplitude * strand.amplitude * swing + strand.offset) * envelope);
		// 바닥 밑으로 파고들지 않게: 아래쪽으로는 발 높이 근처에서 부드럽게 멈춘다
		const limit = Math.max(0.5, ROOT_HEIGHT + Config.Stroke.HeightOffset - 0.5);
		if (target.y < 0) target.y = -limit * Math.tanh(-target.y / limit);
		return target;
	}

	// 가닥이 진행도 s에서 나아가는 방향과 빠르기(정규화하지 않음)
	waveTangent(strand, s) {
		const a = Math.max(0, s - 0.01);
		const b = Math.min(1, s + 0.01);
		const delta = this.waveOffset(strand, b).sub(this.waveOffset(strand, a)).divideScalar(b - a);
		return delta.addScaledVector(this.direction, this.strokeLength);
	}

	extendStrand(strand, base, s, widthFactor) {
		const cfg = Config.Stroke;
		const node = base.clone().add(this.waveOffset(strand, s));
		const fromS = strand.lastS;
		const width = cfg.Width * strand.width * widthFactor;
		const previous = strand.lastNode;
		const previousWidth = strand.lastWidth;
		strand.lastNode = node;
		strand.lastS = s;
		strand.lastWidth = width;
		const ribbon = ribbonPool.acquire();
		if (!ribbon) return;

		// 직전 마디는 더 이상 붓끝이 아니다: 꼬리 → 몸통(첫 마디면 머리)
		const count = strand.segments.length;
		if (count >= 1 && !strand.dry) {
			const last = strand.segments[count - 1];
			last.material.map = count === 1 ? strand.maps.head : strand.maps.body;
			last.material.needsUpdate = true;
		}
		// 첫 마디 하나뿐일 때는 머리와 꼬리가 다 있는 '한 획' 텍스처를 쓴다
		const map = count === 0 && !strand.dry ? strand.maps.full : strand.maps.tail;
		ribbon.set(previous, node, previousWidth, width, strand.color, cfg.FadeStages[0] ?? 0, map, strand.renderOrder);
		if (this.waveAmplitude > 0.01 && s - fromS > 1e-4) {
			const t0 = this.waveTangent(strand, fromS);
			const t1 = this.waveTangent(strand, s);
			const third = (s - fromS) / 3;
			const c0 = t0.length() * third;
			const c1 = t1.length() * third;
			ribbon.setCurve(t0.normalize(), t1.normalize(), c0, c1);
		}
		strand.segments.push(ribbon);
		this.strokeSegments.push(ribbon);
	}

	extendStroke(root) {
		const cfg = Config.Stroke;
		const base = new THREE.Vector3(root.x, root.y + cfg.HeightOffset, root.z);
		if (base.distanceTo(this.lastStrokeBase) < cfg.MinSegmentLength) return; // 거의 안 움직였다(벽 앞 등)
		// 경로 진행도: 계획한 길이 가운데 어디까지 왔는가(뒤로 가지는 않는다)
		const progress = _a.subVectors(root, this.startRoot).dot(this.direction) / this.strokeLength;
		const s = THREE.MathUtils.clamp(progress, Math.min(1, this.lastStrokeS + 1e-3), 1);
		const widthFactor = 1 + rand(-cfg.WidthJitter, cfg.WidthJitter);
		for (const strand of this.strands) this.extendStrand(strand, base, s, widthFactor);
		this.lastStrokeBase.copy(base);
		this.lastStrokeS = s;
		// 붓끝에서 반짝임
		this.spawnGlints(base.clone().add(this.waveOffset(this.strands[0], s)), Config.Glint.TrailCount, cfg.Width * 0.6);
	}

	// ---- 마르면서 사라짐
	updateLinger(tick) {
		if (this.lingerStart === null) return;
		const elapsed = tick - this.lingerStart;
		const span = Math.max(1, this.timeline.lingerEndTick - this.timeline.revealTick);

		const strokeStages = Config.Stroke.FadeStages;
		const strokeHold = Math.max(1, Math.floor(span / Math.max(1, strokeStages.length)));
		const strokeStage = Math.floor(elapsed / strokeHold) + 1;
		if (strokeStage !== this.strokeStage) {
			this.strokeStage = strokeStage;
			if (strokeStage > strokeStages.length) {
				for (const ribbon of this.strokeSegments) {
					ribbon.hide();
					ribbonPool.release(ribbon);
				}
				this.strokeSegments.length = 0;
			} else {
				for (const ribbon of this.strokeSegments) {
					ribbon.material.opacity = 1 - strokeStages[strokeStage - 1];
					if (strokeStage > 1) {
						ribbon.widthFrom *= Config.Stroke.DryShrink;
						ribbon.widthTo *= Config.Stroke.DryShrink;
					}
				}
			}
		}

		const groundStages = Config.Ground.FadeStages;
		const groundHold = Math.max(1, Math.floor(span / Math.max(1, groundStages.length)));
		const groundStage = Math.floor(elapsed / groundHold) + 1;
		if (groundStage !== this.groundStage) {
			this.groundStage = groundStage;
			if (groundStage > groundStages.length) {
				for (const unit of this.groundMarks) {
					unit.holder.visible = false;
					groundMarkPool.release(unit);
				}
				this.groundMarks.length = 0;
			} else {
				for (const unit of this.groundMarks) unit.material.opacity = 1 - groundStages[groundStage - 1];
			}
		}
	}

	// ---- 타임라인 이벤트
	onDepart(root) {
		const ink = Config.Colors.Ink;
		const direction = this.direction;
		const ground = Config.Ground;
		this.player.setHidden(true);

		// 먹 튀김과 먹방울은 항상 실제 발 위치에서 나온다. 바닥 자국만 발밑 가까이에 바닥이 있을 때 깐다
		const feet = new THREE.Vector3(root.x, root.y - ROOT_HEIGHT, root.z);
		const hit = this.findGround(root);
		if (hit) {
			const stage = ground.FadeStages[0];
			// 붓 자국: 텍스처의 오른쪽이 대쉬 방향을 보게 깐다(위쪽 = 법선 × 방향)
			const brushTop = new THREE.Vector3().crossVectors(UP, direction);
			this.addGroundMark(
				placeGroundMark(hit.clone().addScaledVector(direction, ground.BrushMarkSize * 0.2), brushTop, ground.BrushMarkSize, ink, stage, textures.groundBrush)
			);
			// 박차고 나간 반대쪽으로 쏠린 먹 튀김
			const back = direction.clone().negate();
			this.addGroundMark(
				placeGroundMark(hit.clone().addScaledVector(direction, -ground.DepartSplatSize * 0.3), back, ground.DepartSplatSize, ink, stage, textures.groundDirectional)
			);
		}

		const splashSize = Config.Ink.DepartSplashSize;
		this.playFlipbook("splash", feet.clone().addScaledVector(UP, splashSize * Config.Ink.SplashLift), splashSize);
		this.burstDrops([feet.clone().addScaledVector(UP, 0.5)], Config.Ink.DepartDrops, new THREE.Vector3(0, 0.8, 0).addScaledVector(direction, -0.9), 0.8);
		this.spawnGlints(root, Config.Glint.DepartCount, 3);
		punchFov();
	}

	// 마지막 소멸 잔상이 먹 입자로 흩어진다
	onVanish(root, silhouette) {
		const origins = silhouette ? silhouette.partPositions() : [root.clone()];
		this.playFlipbook("smoke", root, Config.Ink.ScatterSmokeSize);
		this.burstDrops(origins, Config.Ink.ScatterDrops, new THREE.Vector3(0, 0.35, 0).addScaledVector(this.direction, -0.5), 0.3);
	}

	onArrive(root) {
		const ground = Config.Ground;
		// 먹 튀김과 먹방울은 항상 실제 발 위치에서 나온다. 바닥 자국만 발밑 가까이에 바닥이 있을 때 깐다
		const feet = new THREE.Vector3(root.x, root.y - ROOT_HEIGHT, root.z);
		const hit = this.findGround(root);
		if (hit) {
			this.addGroundMark(placeGroundMark(hit, this.direction, ground.ArriveSplatSize, Config.Colors.Ink, ground.FadeStages[0], textures.groundRadial));
		}
		const splashSize = Config.Ink.ArriveSplashSize;
		this.playFlipbook("splash", feet.clone().addScaledVector(UP, splashSize * Config.Ink.SplashLift), splashSize);
		this.burstDrops([feet.clone().addScaledVector(UP, 0.5)], Config.Ink.ArriveDrops, new THREE.Vector3(0, 0.9, 0).addScaledVector(this.direction, 0.6), 0.8);
		this.spawnGlints(root, Config.Glint.ArriveCount, 3.5);
	}

	// 본체를 드러낸다. 머물러 있던 마지막 잔상이 이 틱부터 걷히기 시작한다
	reveal(tick) {
		if (this.revealed) return;
		this.revealed = true;
		this.lingerStart = tick;
		this.player.setHidden(false);
		const hold = Math.max(1, Config.Afterimage.StageHoldTicks);
		for (const entry of this.silhouettes) {
			if (entry.frozen) {
				entry.frozen = false;
				entry.born = tick - hold;
			}
		}
	}

	step(tick) {
		if (this.ended) return;
		this.tick = tick;
		const timeline = this.timeline;

		if (tick <= timeline.arriveTick) {
			const root = this.player.rootPosition(); // 내 캐릭터: 실제 위치를 틱마다 읽는다
			if (settings.showPath) debugMarker(root, 4);

			if (tick === 0) {
				this.onDepart(root);
			} else {
				this.extendStroke(root);
				this.burstDrops([root], Config.Ink.TrailDrops, new THREE.Vector3(0, 0.5, 0), 1.2);
				this.stage = "붓획";
			}

			if (tick < timeline.departFrames) {
				const silhouette = this.spawnSilhouette(tick, false);
				this.stage = tick === 0 ? "출발 · 소멸 잔상" : "소멸 잔상";
				if (tick === timeline.departFrames - 1) this.onVanish(root, silhouette);
			} else if (tick >= timeline.firstArriveTick) {
				this.spawnSilhouette(tick, tick === timeline.arriveTick);
				this.burstDrops([root], Config.Ink.StampDrops, new THREE.Vector3(0, 0.4, 0), 1.0);
				this.stage = tick === timeline.arriveTick ? "도착 · 재등장 잔상" : "재등장 잔상";
			}

			if (tick === timeline.arriveTick) this.onArrive(root);
		}

		if (!this.revealed && tick >= timeline.revealTick) {
			this.reveal(tick);
			this.stage = "본체 등장";
		} else if (this.revealed && tick > timeline.revealTick) {
			this.stage = tick > timeline.lingerEndTick ? "남은 먹 튐 정리" : "마르는 중";
		}

		this.updateSilhouettes(tick);
		this.updateDrops(tick);
		this.updateGlints(tick);
		this.updateLinger(tick);
		this.updateFlipbooks(tick);

		if ((this.revealed && this.isEmpty()) || tick >= timeline.lingerEndTick + HARD_END_EXTRA_TICKS) {
			this.destroy();
		}
		onSessionTick(this);
	}

	// 빌린 것을 전부 반납한다
	destroy() {
		if (this.ended) return;
		this.ended = true;
		if (!this.revealed) this.player.setHidden(false);
		for (const entry of this.silhouettes) {
			entry.silhouette.release();
			silhouettePool.release(entry.silhouette);
		}
		for (const drop of this.drops) {
			drop.sprite.visible = false;
			spritePool.release(drop.sprite);
		}
		for (const glint of this.glints) {
			glint.sprite.visible = false;
			spritePool.release(glint.sprite);
		}
		this.glints.length = 0;
		for (const ribbon of this.strokeSegments) {
			ribbon.hide();
			ribbonPool.release(ribbon);
		}
		for (const unit of this.groundMarks) {
			unit.holder.visible = false;
			groundMarkPool.release(unit);
		}
		for (const entry of this.flipbooks) {
			entry.unit.sprite.visible = false;
			flipbookPool.release(entry.unit);
		}
		this.silhouettes.length = this.drops.length = this.strokeSegments.length = this.groundMarks.length = this.flipbooks.length = 0;
		const index = activeSessions.indexOf(this);
		if (index >= 0) activeSessions.splice(index, 1);
		this.stage = "끝";
	}
}

// ---------------------------------------------------------------------------
// 화면 표시(틱 눈금) / 패널
// ---------------------------------------------------------------------------
const tickStrip = document.getElementById("tick-strip");
const tickLabel = document.getElementById("tick-label");
let stripFor = null;

function buildTickStrip(timeline) {
	tickStrip.textContent = "";
	for (let tick = 0; tick <= timeline.lingerEndTick; tick++) {
		const cell = document.createElement("span");
		let kind = "linger";
		if (tick < timeline.departFrames) kind = "depart";
		else if (tick < timeline.firstArriveTick) kind = "stroke";
		else if (tick <= timeline.arriveTick) kind = "arrive";
		else if (tick === timeline.revealTick) kind = "reveal";
		cell.className = "cell " + kind;
		cell.textContent = String(tick);
		tickStrip.appendChild(cell);
	}
}

function onSessionTick(session) {
	if (stripFor !== session) {
		stripFor = session;
		buildTickStrip(session.timeline);
	}
	const cells = tickStrip.children;
	for (let i = 0; i < cells.length; i++) {
		cells[i].classList.toggle("now", i === session.tick);
		cells[i].classList.toggle("done", i < session.tick);
	}
	const seconds = (session.tick * session.timeline.dt).toFixed(3);
	tickLabel.textContent = session.ended ? "대기 중" : `${session.tick}틱 · ${seconds}초 · ${session.stage}`;
}

// ---------------------------------------------------------------------------
// 입력 (키보드 / 마우스 / 터치)
// ---------------------------------------------------------------------------
const keys = new Set();
const input = { jump: false, dash: false, stickX: 0, stickY: 0 };
const cameraRig = { yaw: 0.55, pitch: 0.36, distance: 30, target: new THREE.Vector3(0, 4.5, 30) };
const MOVE_KEYS = ["KeyW", "KeyA", "KeyS", "KeyD", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"];

const statusLine = document.getElementById("status-line");
function showAutoStatus() {
	statusLine.textContent = settings.auto
		? "자동 시연 중이다. 직접 움직이면 자동 시연이 꺼진다."
		: "직접 조작 중이다. 설정에서 자동 시연을 다시 켤 수 있다.";
}
function stopAuto() {
	if (!settings.auto) return;
	settings.auto = false;
	document.getElementById("opt-auto").checked = false;
	showAutoStatus();
}

window.addEventListener("keydown", (event) => {
	if (event.target instanceof HTMLInputElement && event.target.type === "range") return;
	if (MOVE_KEYS.includes(event.code) || event.code === "Space" || event.code === "KeyQ") {
		event.preventDefault();
		stopAuto();
	}
	if (event.repeat) return;
	keys.add(event.code);
	if (event.code === "Space") input.jump = true;
	if (event.code === "KeyQ") input.dash = true;
});
window.addEventListener("keyup", (event) => keys.delete(event.code));
window.addEventListener("blur", () => keys.clear());

// 시점: 화면을 끌어서 돌리고, 휠로 당기고 민다
const drag = { id: null, x: 0, y: 0 };
canvas.addEventListener("pointerdown", (event) => {
	canvas.focus();
	if (drag.id !== null) return;
	drag.id = event.pointerId;
	drag.x = event.clientX;
	drag.y = event.clientY;
	canvas.setPointerCapture(event.pointerId);
});
canvas.addEventListener("pointermove", (event) => {
	if (event.pointerId !== drag.id) return;
	cameraRig.yaw -= (event.clientX - drag.x) * 0.0055;
	cameraRig.pitch = THREE.MathUtils.clamp(cameraRig.pitch + (event.clientY - drag.y) * 0.0045, -0.05, 1.3);
	drag.x = event.clientX;
	drag.y = event.clientY;
});
const endDrag = (event) => {
	if (event.pointerId === drag.id) drag.id = null;
};
canvas.addEventListener("pointerup", endDrag);
canvas.addEventListener("pointercancel", endDrag);
canvas.addEventListener(
	"wheel",
	(event) => {
		event.preventDefault();
		cameraRig.distance = THREE.MathUtils.clamp(cameraRig.distance * (event.deltaY > 0 ? 1.1 : 0.9), 12, 70);
	},
	{ passive: false }
);

// 터치: 왼쪽 조이스틱 + 오른쪽 버튼
const stick = document.getElementById("stick");
const knob = document.getElementById("stick-knob");
let stickPointer = null;
function moveStick(event) {
	const rect = stick.getBoundingClientRect();
	const radius = rect.width / 2;
	let x = (event.clientX - rect.left - radius) / radius;
	let y = (event.clientY - rect.top - radius) / radius;
	const length = Math.hypot(x, y);
	if (length > 1) {
		x /= length;
		y /= length;
	}
	input.stickX = x;
	input.stickY = y;
	knob.style.transform = `translate(${x * radius * 0.6}px, ${y * radius * 0.6}px)`;
}
stick.addEventListener("pointerdown", (event) => {
	stickPointer = event.pointerId;
	stick.setPointerCapture(event.pointerId);
	stopAuto();
	moveStick(event);
});
stick.addEventListener("pointermove", (event) => {
	if (event.pointerId === stickPointer) moveStick(event);
});
const endStick = (event) => {
	if (event.pointerId !== stickPointer) return;
	stickPointer = null;
	input.stickX = input.stickY = 0;
	knob.style.transform = "";
};
stick.addEventListener("pointerup", endStick);
stick.addEventListener("pointercancel", endStick);

const dashButton = document.getElementById("btn-dash");
const cooldownFill = document.getElementById("cooldown-fill");
dashButton.addEventListener("pointerdown", (event) => {
	event.preventDefault();
	stopAuto();
	input.dash = true;
});
document.getElementById("btn-jump").addEventListener("pointerdown", (event) => {
	event.preventDefault();
	stopAuto();
	input.jump = true;
});

function setupPanel() {
	const fps = document.getElementById("opt-fps");
	const fpsValue = document.getElementById("opt-fps-value");
	fps.addEventListener("input", () => {
		Config.Clock.Fps = Number(fps.value);
		fpsValue.textContent = `${fps.value}fps`;
	});

	const bindGroup = (name, apply) => {
		const buttons = document.querySelectorAll(`[data-${name}]`);
		buttons.forEach((button) => {
			button.addEventListener("click", () => {
				buttons.forEach((other) => other.setAttribute("aria-pressed", String(other === button)));
				apply(button.dataset[name]);
			});
		});
	};
	bindGroup("speed", (value) => (settings.timeScale = Number(value)));
	bindGroup("light", (value) => applyLighting(Number(value)));

	const bindCheck = (id, apply) => {
		const element = document.getElementById(id);
		element.addEventListener("change", () => apply(element.checked));
	};
	bindCheck("opt-auto", (on) => {
		settings.auto = on;
		if (on) auto.reset();
		showAutoStatus();
	});
	bindCheck("opt-invert", (on) => (Config.Afterimage.InvertLastFrame = on));
	bindCheck("opt-outline", (on) => (Config.Afterimage.Outline = on));
	bindCheck("opt-path", (on) => (settings.showPath = on));
	bindCheck("opt-cooldown", (on) => (settings.noCooldown = on));

	const pauseButton = document.getElementById("btn-pause");
	const stepButton = document.getElementById("btn-step");
	const setPaused = (paused) => {
		settings.paused = paused;
		pauseButton.setAttribute("aria-pressed", String(paused));
		pauseButton.textContent = paused ? "다시 재생" : "일시정지";
		stepButton.disabled = !paused;
	};
	pauseButton.addEventListener("click", () => setPaused(!settings.paused));
	stepButton.addEventListener("click", () => (settings.stepOnce = true));
	setPaused(false);

	const panel = document.getElementById("panel");
	const toggle = document.getElementById("panel-toggle");
	const setOpen = (open) => {
		panel.classList.toggle("closed", !open);
		toggle.setAttribute("aria-expanded", String(open));
		toggle.textContent = open ? "설정 닫기" : "설정";
	};
	toggle.addEventListener("click", () => setOpen(panel.classList.contains("closed")));
	setOpen(window.innerWidth >= 760);
}

// ---------------------------------------------------------------------------
// 자동 시연: 정해 둔 길을 걸으며 대쉬한다 (직선, 벽 앞, 계단 위로, 공중)
// ---------------------------------------------------------------------------
const auto = {
	route: [
		{ x: 0, z: 30 },
		{ x: 0, z: -28, dash: "far" },
		{ x: 6, z: -10 },
		{ x: 27, z: -10, dash: "now" },
		{ x: 14, z: 22 },
		{ x: -12, z: 10 },
		{ x: -40, z: 10, dash: "far" },
		{ x: -40, z: 11 },
		{ x: -40, z: 48, dash: "air" },
	],
	index: 1,
	time: 0,
	jumped: false,
	done: false,
	reset() {
		// 가장 가까운 지점부터 다시 시작한다
		let best = 0;
		let bestDistance = Infinity;
		this.route.forEach((point, i) => {
			const d = Math.hypot(point.x - player.position.x, point.z - player.position.z);
			if (d < bestDistance) {
				bestDistance = d;
				best = i;
			}
		});
		this.go((best + 1) % this.route.length);
	},
	go(index) {
		this.index = index;
		this.time = 0;
		this.jumped = false;
		this.done = false;
	},
	// 돌려주는 값: 이동 방향, 점프·대쉬 여부
	update(dt, now) {
		const point = this.route[this.index];
		const dx = point.x - player.position.x;
		const dz = point.z - player.position.z;
		const distance = Math.hypot(dx, dz);
		this.time += dt;
		if (distance < 1.6 || this.time > 9) {
			this.go((this.index + 1) % this.route.length);
			return { move: new THREE.Vector3(), jump: false, dash: false };
		}
		const move = new THREE.Vector3(dx / distance, 0, dz / distance);
		let jump = false;
		let dash = false;
		if (point.dash === "air" && !this.jumped && !player.canDash(now)) {
			// 공중 대쉬 구간: 쿨다운이 끝날 때까지 단 위에서 기다렸다가 달려 나간다
			return { move: new THREE.Vector3(), jump, dash };
		}
		const facingOk = player.facing.dot(move) > 0.97;
		if (player.canDash(now) && facingOk) {
			if (point.dash === "far" && distance >= Config.Dash.Distance + 0.5) dash = true;
			else if (point.dash === "now" && !this.done) dash = this.done = true;
			else if (point.dash === "air" && !this.done) {
				if (!this.jumped && player.grounded) jump = this.jumped = true;
				else if (this.jumped && !player.grounded && player.velocityY < 14) dash = this.done = true;
			}
		}
		return { move, jump, dash };
	},
};

// ---------------------------------------------------------------------------
// 시작 / 매 프레임
// ---------------------------------------------------------------------------
let player = null;
let simTime = 0;
let lastFrame = 0;

function resize() {
	const width = window.innerWidth;
	const height = window.innerHeight;
	renderer.setSize(width, height, false);
	camera.aspect = width / Math.max(1, height);
	camera.updateProjectionMatrix();
}

function readMove() {
	let x = input.stickX;
	let y = input.stickY;
	if (keys.has("KeyA") || keys.has("ArrowLeft")) x -= 1;
	if (keys.has("KeyD") || keys.has("ArrowRight")) x += 1;
	if (keys.has("KeyW") || keys.has("ArrowUp")) y -= 1;
	if (keys.has("KeyS") || keys.has("ArrowDown")) y += 1;
	const length = Math.hypot(x, y);
	if (length < 0.12) return new THREE.Vector3();
	const scale = Math.min(1, length) / length;
	// 카메라 기준 방향으로 바꾼다
	const forward = new THREE.Vector3(-Math.sin(cameraRig.yaw), 0, -Math.cos(cameraRig.yaw));
	const right = new THREE.Vector3(Math.cos(cameraRig.yaw), 0, -Math.sin(cameraRig.yaw));
	return right.multiplyScalar(x * scale).addScaledVector(forward, -y * scale);
}

function updateCamera(realDt) {
	if (settings.auto && drag.id === null) cameraRig.yaw += realDt * 0.07;
	const want = _a.copy(player.position).setY(player.position.y + 4.5);
	cameraRig.target.lerp(want, 1 - Math.exp(-realDt * 10)); // 카메라는 끊기지 않고 부드럽게 따라간다
	const cosPitch = Math.cos(cameraRig.pitch);
	camera.position.set(
		cameraRig.target.x + Math.sin(cameraRig.yaw) * cosPitch * cameraRig.distance,
		cameraRig.target.y + Math.sin(cameraRig.pitch) * cameraRig.distance,
		cameraRig.target.z + Math.cos(cameraRig.yaw) * cosPitch * cameraRig.distance
	);
	camera.lookAt(cameraRig.target);
	sunLight.position.copy(cameraRig.target).add(SUN_OFFSET);
	sunLight.target.position.copy(cameraRig.target);
}

function frame(now) {
	requestAnimationFrame(frame);
	const realDt = Math.min(0.05, Math.max(0, (now - lastFrame) / 1000));
	lastFrame = now;
	let dt = settings.paused ? 0 : realDt * settings.timeScale; // 느리게 보기: 이동과 이펙트를 함께 늦춘다
	if (settings.stepOnce) {
		settings.stepOnce = false;
		dt = 1 / THREE.MathUtils.clamp(Config.Clock.Fps, 8, 15) + 1e-6; // 한 틱 넘기기
	}
	simTime += dt;

	let move;
	let jump = input.jump;
	let dash = input.dash;
	if (settings.auto) {
		const plan = auto.update(dt, simTime);
		move = plan.move;
		jump = plan.jump;
		dash = plan.dash;
	} else {
		move = readMove();
	}
	input.jump = input.dash = false;

	if (dash) player.startDash(move.lengthSq() > 1e-4 ? move : player.facing, simTime);
	player.update(dt, move, jump && player.state === "normal");

	for (let i = activeSessions.length - 1; i >= 0; i--) activeSessions[i].advance(dt);
	if (activeSessions.length === 0 && stripFor && !stripFor.shown) {
		stripFor.shown = true;
		onSessionTick(stripFor);
	}

	updateFov(dt);
	updateDebug(dt);
	updateCamera(realDt);
	for (const ribbon of activeRibbons) ribbon.face(camera.position); // 띠의 방향만 매 프레임 카메라에 맞춘다

	const remaining = settings.noCooldown ? 0 : Math.max(0, player.cooldownUntil - simTime);
	cooldownFill.style.transform = `scaleY(${Math.min(1, remaining / Config.Dash.Cooldown)})`;

	renderer.render(scene, camera);
}

async function start() {
	const loader = new THREE.TextureLoader();
	const names = {
		splash: "01_ink_splash_flipbook_4x4.png",
		brushFull: "02_brush_stroke_full.png",
		brushHead: "02a_brush_stroke_head.png",
		brushBody: "02b_brush_stroke_body.png",
		brushTail: "02c_brush_stroke_tail.png",
		dropA: "03a_ink_drop_a.png",
		dropB: "03b_ink_drop_b.png",
		dropC: "03c_ink_drop_c.png",
		groundRadial: "04a_ground_splat_radial.png",
		groundDirectional: "04b_ground_splat_directional.png",
		groundBrush: "04c_ground_brush_mark.png",
		smoke: "05_ink_smoke_flipbook_4x4.png",
		glint: "06_glint_star.png",
		brushWhiteFull: "07_brush_white_full.png",
		brushWhiteHead: "07a_brush_white_head.png",
		brushWhiteBody: "07b_brush_white_body.png",
		brushWhiteTail: "07c_brush_white_tail.png",
	};
	await Promise.all(
		Object.entries(names).map(async ([key, file]) => {
			const texture = await loader.loadAsync(TEXTURE_DATA[file]);
			texture.colorSpace = THREE.SRGBColorSpace;
			texture.anisotropy = 4;
			textures[key] = texture;
		})
	);

	buildWorld();
	player = new Player();
	player.syncModel();
	silhouettePool = new Pool(() => new Silhouette(player.model.parts), 8);
	applyLighting(1);
	setupPanel();
	buildTickStrip(buildTimeline());
	resize();
	window.addEventListener("resize", resize);
	document.getElementById("loading").remove();

	// 시험·점검용 창구
	window.__muk = { THREE, Config, settings, player, auto, activeSessions, cameraRig, pools: { spritePool, flipbookPool, ribbonPool, groundMarkPool, silhouettePool }, get simTime() { return simTime; } };

	lastFrame = performance.now();
	requestAnimationFrame(frame);
}

start().catch((error) => {
	console.error(error);
	const loading = document.getElementById("loading");
	if (loading) loading.textContent = "시연을 시작하지 못했다: " + error.message;
});
