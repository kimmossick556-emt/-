-- 로블록스 API 흉내 (검증용). 모르는 클래스·속성·열거형·자료형이 쓰이면 바로 에러를 내서 오타를 잡는다.
local M = {}
M.warnings = {}; M.prints = {}
warn = function(...) local t = {} for i = 1, select('#', ...) do t[#t + 1] = tostring((select(i, ...))) end table.insert(M.warnings, table.concat(t, ' ')) end
print = function(...) local t = {} for i = 1, select('#', ...) do t[#t + 1] = tostring((select(i, ...))) end table.insert(M.prints, table.concat(t, ' ')) end
typeof = function(v) local t = type(v) if t == 'table' and rawget(v, '__type') then return v.__type end return t end
local function isT(v, t) return typeof(v) == t end

-- ---------------------------------------------------------------- 자료형
local V3 = {}; V3.__index = function(v, k)
	if k == 'Magnitude' then return math.sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z) end
	if k == 'Unit' then local m = v.Magnitude; assert(m > 0, 'Unit of zero vector'); return Vector3.new(v.X / m, v.Y / m, v.Z / m) end
	if V3[k] then return V3[k] end
	error('Vector3 has no member ' .. tostring(k), 2)
end
Vector3 = {}
function Vector3.new(x, y, z) assert(type(x or 0) == 'number' and type(y or 0) == 'number' and type(z or 0) == 'number', 'Vector3.new args') return setmetatable({ __type = 'Vector3', X = x or 0, Y = y or 0, Z = z or 0 }, V3) end
V3.__add = function(a, b) assert(isT(a, 'Vector3') and isT(b, 'Vector3'), 'Vector3 + non-Vector3') return Vector3.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V3.__sub = function(a, b) assert(isT(a, 'Vector3') and isT(b, 'Vector3'), 'Vector3 - non-Vector3') return Vector3.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V3.__unm = function(a) return Vector3.new(-a.X, -a.Y, -a.Z) end
V3.__mul = function(a, b)
	if type(a) == 'number' then return Vector3.new(a * b.X, a * b.Y, a * b.Z) end
	if type(b) == 'number' then return Vector3.new(a.X * b, a.Y * b, a.Z * b) end
	assert(isT(a, 'Vector3') and isT(b, 'Vector3'), 'bad Vector3 *') return Vector3.new(a.X * b.X, a.Y * b.Y, a.Z * b.Z)
end
V3.__div = function(a, b) assert(type(b) == 'number', 'Vector3 / non-number') return Vector3.new(a.X / b, a.Y / b, a.Z / b) end
function V3.Cross(a, b) return Vector3.new(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end
function V3.Dot(a, b) return a.X * b.X + a.Y * b.Y + a.Z * b.Z end
function V3.Lerp(a, b, t) return a + (b - a) * t end
Vector3.xAxis = Vector3.new(1, 0, 0); Vector3.yAxis = Vector3.new(0, 1, 0); Vector3.zAxis = Vector3.new(0, 0, 1); Vector3.zero = Vector3.new(0, 0, 0)

local V2 = {}; V2.__index = function(v, k) if k == 'Magnitude' then return math.sqrt(v.X * v.X + v.Y * v.Y) end error('Vector2 has no member ' .. tostring(k), 2) end
V2.__sub = function(a, b) return Vector2.new(a.X - b.X, a.Y - b.Y) end
V2.__add = function(a, b) return Vector2.new(a.X + b.X, a.Y + b.Y) end
Vector2 = { new = function(x, y) return setmetatable({ __type = 'Vector2', X = x or 0, Y = y or 0 }, V2) end }

-- CFrame: 3x3 회전(행 우선) + 위치
local CF = {}
local function mkcf(p, r) return setmetatable({ __type = 'CFrame', p = p, r = r }, CF) end
local function rmul(a, b) local o = {} for i = 0, 2 do for j = 0, 2 do o[i * 3 + j + 1] = a[i * 3 + 1] * b[j + 1] + a[i * 3 + 2] * b[3 + j + 1] + a[i * 3 + 3] * b[6 + j + 1] end end return o end
local function rvec(r, v) return Vector3.new(r[1] * v.X + r[2] * v.Y + r[3] * v.Z, r[4] * v.X + r[5] * v.Y + r[6] * v.Z, r[7] * v.X + r[8] * v.Y + r[9] * v.Z) end
local ID = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }
CF.__index = function(c, k)
	if k == 'Position' then return c.p end
	if k == 'X' then return c.p.X elseif k == 'Y' then return c.p.Y elseif k == 'Z' then return c.p.Z end
	if k == 'LookVector' then return Vector3.new(-c.r[3], -c.r[6], -c.r[9]) end
	if k == 'UpVector' then return Vector3.new(c.r[2], c.r[5], c.r[8]) end
	if k == 'RightVector' then return Vector3.new(c.r[1], c.r[4], c.r[7]) end
	error('CFrame has no member ' .. tostring(k), 2)
end
CF.__mul = function(a, b)
	assert(isT(a, 'CFrame'), 'CFrame * : left is not CFrame')
	if isT(b, 'CFrame') then return mkcf(a.p + rvec(a.r, b.p), rmul(a.r, b.r)) end
	if isT(b, 'Vector3') then return a.p + rvec(a.r, b) end
	error('CFrame * bad operand', 2)
end
CF.__add = function(a, b) assert(isT(a, 'CFrame') and isT(b, 'Vector3'), 'CFrame + needs Vector3') return mkcf(a.p + b, a.r) end
CFrame = {}
function CFrame.new(a, b, c)
	if a == nil then return mkcf(Vector3.new(), ID) end
	if isT(a, 'Vector3') then assert(b == nil, 'use CFrame.lookAt for two vectors') return mkcf(a, ID) end
	assert(type(a) == 'number' and type(b) == 'number' and type(c) == 'number', 'CFrame.new(x,y,z) args')
	return mkcf(Vector3.new(a, b, c), ID)
end
function CFrame.lookAt(at, to, up)
	assert(isT(at, 'Vector3') and isT(to, 'Vector3'), 'CFrame.lookAt args')
	local f = (to - at).Unit; up = up or Vector3.yAxis
	local rgt = f:Cross(up); assert(rgt.Magnitude > 1e-4, 'CFrame.lookAt: look direction parallel to up'); rgt = rgt.Unit
	local u = rgt:Cross(f)
	return mkcf(at, { rgt.X, u.X, -f.X, rgt.Y, u.Y, -f.Y, rgt.Z, u.Z, -f.Z })
end
function CFrame.Angles(rx, ry, rz)
	assert(type(rx) == 'number' and type(ry) == 'number' and type(rz) == 'number', 'CFrame.Angles args')
	local cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
	local X = { 1, 0, 0, 0, cx, -sx, 0, sx, cx }; local Y = { cy, 0, sy, 0, 1, 0, -sy, 0, cy }; local Z = { cz, -sz, 0, sz, cz, 0, 0, 0, 1 }
	return mkcf(Vector3.new(), rmul(rmul(X, Y), Z))
end

local C3 = {}; C3.__index = C3
Color3 = {}
function Color3.new(r, g, b) assert(type(r or 0) == 'number' and type(g or 0) == 'number' and type(b or 0) == 'number', 'Color3.new args') return setmetatable({ __type = 'Color3', R = r or 0, G = g or 0, B = b or 0 }, C3) end
function Color3.fromRGB(r, g, b) return Color3.new(r / 255, g / 255, b / 255) end
function C3.Lerp(a, b, t) assert(isT(b, 'Color3') and type(t) == 'number', 'Color3:Lerp args') return Color3.new(a.R + (b.R - a.R) * t, a.G + (b.G - a.G) * t, a.B + (b.B - a.B) * t) end

NumberRange = { new = function(a, b) assert(type(a) == 'number' and (b == nil or type(b) == 'number'), 'NumberRange args'); b = b or a; assert(a <= b, 'NumberRange min > max') return { __type = 'NumberRange', Min = a, Max = b } end }
NumberSequenceKeypoint = { new = function(t, v, e) assert(type(t) == 'number' and type(v) == 'number', 'NumberSequenceKeypoint args'); assert(t >= 0 and t <= 1, 'keypoint time out of 0..1: ' .. t) return { __type = 'NumberSequenceKeypoint', Time = t, Value = v, Envelope = e or 0 } end }
NumberSequence = { new = function(a, b)
	local k
	if type(a) == 'number' then k = { NumberSequenceKeypoint.new(0, a), NumberSequenceKeypoint.new(1, b or a) }
	else assert(type(a) == 'table' and #a >= 2, 'NumberSequence needs >= 2 keypoints'); k = a end
	assert(#k <= 20, 'NumberSequence: too many keypoints')
	assert(k[1].Time == 0, 'NumberSequence must start at time 0'); assert(k[#k].Time == 1, 'NumberSequence must end at time 1')
	for i = 2, #k do assert(k[i].Time > k[i - 1].Time, 'NumberSequence times must increase (' .. k[i - 1].Time .. ' -> ' .. k[i].Time .. ')') end
	for i = 1, #k do assert(k[i].Value >= 0, 'NumberSequence negative value') end
	return { __type = 'NumberSequence', Keypoints = k }
end }
ColorSequenceKeypoint = { new = function(t, c) assert(type(t) == 'number' and isT(c, 'Color3')) return { __type = 'ColorSequenceKeypoint', Time = t, Value = c } end }
ColorSequence = { new = function(a, b)
	if isT(a, 'Color3') then assert(b == nil or isT(b, 'Color3'), 'ColorSequence args') return { __type = 'ColorSequence', Keypoints = { ColorSequenceKeypoint.new(0, a), ColorSequenceKeypoint.new(1, b or a) } } end
	assert(type(a) == 'table' and #a >= 2, 'ColorSequence args') return { __type = 'ColorSequence', Keypoints = a }
end }
Region3 = { new = function(a, b) return { __type = 'Region3', a = a, b = b } end }
RaycastParams = { new = function() return setmetatable({ __type = 'RaycastParams' }, { __newindex = function(t, k, v) assert(k == 'FilterType' or k == 'FilterDescendantsInstances' or k == 'IgnoreWater' or k == 'CollisionGroup', 'RaycastParams has no ' .. tostring(k)); rawset(t, k, v) end }) end }
Random = { new = function(seed)
	local s = (seed or 1) % 2147483647
	local r = { __type = 'Random' }
	function r:NextNumber(a, b) s = (s * 48271) % 2147483647; local u = s / 2147483647; if a then assert(b and b >= a, 'NextNumber range'); return a + (b - a) * u end return u end
	function r:NextInteger(a, b) return math.floor(self:NextNumber(a, b + 1)) end
	return r
end }

-- ---------------------------------------------------------------- 열거형
local KNOWN_ENUM = {
	NormalId = { 'Top', 'Bottom', 'Front', 'Back', 'Left', 'Right' },
	TextureMode = { 'Stretch', 'Wrap', 'Static' },
	ParticleOrientation = { 'FacingCamera', 'FacingCameraWorldUp', 'VelocityParallel', 'VelocityPerpendicular' },
	RaycastFilterType = { 'Include', 'Exclude' },
	AlphaMode = { 'Overlay', 'Transparency', 'TintMask' },
	BulkMoveMode = { 'FireAllEvents', 'FireCFrameChanged' },
	CollisionFidelity = { 'Box', 'Hull', 'Default', 'PreciseConvexDecomposition' },
	RenderFidelity = { 'Automatic', 'Precise', 'Performance' },
	PartType = { 'Ball', 'Block', 'Cylinder', 'Wedge', 'CornerWedge' },
}
Enum = setmetatable({}, { __index = function(_, et)
	return setmetatable({}, { __index = function(_, name)
		local known = KNOWN_ENUM[et]
		if known then local ok = false for _, n in ipairs(known) do if n == name then ok = true end end assert(ok, 'Enum.' .. et .. ' has no item ' .. tostring(name)) end
		return { __type = 'EnumItem', EnumType = et, Name = name }
	end })
end })

-- ---------------------------------------------------------------- 인스턴스
local T = { n = 'number', b = 'boolean', s = 'string', v3 = 'Vector3', v2 = 'Vector2', cf = 'CFrame', c3 = 'Color3', nr = 'NumberRange', ns = 'NumberSequence', cs = 'ColorSequence', e = 'EnumItem', i = 'Instance', any = 'any' }
local BASEPART = { Anchored = T.b, CanCollide = T.b, CanQuery = T.b, CanTouch = T.b, CastShadow = T.b, Transparency = T.n, Size = T.v3, CFrame = T.cf, Position = T.v3, Color = T.c3, Material = T.e, Reflectance = T.n, Massless = T.b }
local function ext(base, more) local o = {} for k, v in pairs(base) do o[k] = v end for k, v in pairs(more) do o[k] = v end return o end
local LIGHT = { Brightness = T.n, Color = T.c3, Enabled = T.b, Range = T.n, Shadows = T.b }
local CLASSES = {
	Folder = {}, Model = {}, Configuration = {},
	Part = ext(BASEPART, { Shape = T.e }),
	MeshPart = ext(BASEPART, { CollisionFidelity = T.e, RenderFidelity = T.e, DoubleSided = T.b, TextureID = T.s }),
	Attachment = { Position = T.v3, CFrame = T.cf, WorldPosition = T.v3 },
	Beam = { Attachment0 = T.i, Attachment1 = T.i, Brightness = T.n, Color = T.cs, CurveSize0 = T.n, CurveSize1 = T.n, Enabled = T.b, FaceCamera = T.b, LightEmission = T.n, LightInfluence = T.n,
		Segments = T.n, Texture = T.s, TextureLength = T.n, TextureMode = T.e, TextureSpeed = T.n, Transparency = T.ns, Width0 = T.n, Width1 = T.n, ZOffset = T.n },
	ParticleEmitter = { Acceleration = T.v3, Brightness = T.n, Color = T.cs, Drag = T.n, EmissionDirection = T.e, Enabled = T.b, Lifetime = T.nr, LightEmission = T.n, LightInfluence = T.n,
		LockedToPart = T.b, Orientation = T.e, Rate = T.n, RotSpeed = T.nr, Rotation = T.nr, Shape = T.e, ShapeInOut = T.e, ShapePartial = T.n, ShapeStyle = T.e, Size = T.ns, Speed = T.nr,
		SpreadAngle = T.v2, Squash = T.ns, Texture = T.s, TimeScale = T.n, Transparency = T.ns, VelocityInheritance = T.n, WindAffectsDrag = T.b, ZOffset = T.n },
	PointLight = LIGHT, SpotLight = ext(LIGHT, { Angle = T.n, Face = T.e }),
	SurfaceAppearance = { AlphaMode = T.e, ColorMap = T.s, NormalMap = T.s, RoughnessMap = T.s, MetalnessMap = T.s },
	MaterialVariant = { BaseMaterial = T.e, ColorMap = T.s, NormalMap = T.s, RoughnessMap = T.s, MetalnessMap = T.s, StudsPerTile = T.n, MaterialPattern = T.e },
	SunRaysEffect = { Intensity = T.n, Spread = T.n, Enabled = T.b }, DepthOfFieldEffect = { FocusDistance = T.n, InFocusRadius = T.n, NearIntensity = T.n, FarIntensity = T.n, Enabled = T.b },
	BloomEffect = { Intensity = T.n, Size = T.n, Threshold = T.n, Enabled = T.b }, ColorCorrectionEffect = { TintColor = T.c3, Saturation = T.n, Brightness = T.n, Contrast = T.n, Enabled = T.b },
	Atmosphere = { Color = T.c3, Decay = T.c3, Density = T.n, Haze = T.n, Glare = T.n, Offset = T.n }, Sky = { StarCount = T.n, CelestialBodiesShown = T.b },
	Camera = { CFrame = T.cf, Focus = T.cf },
	Humanoid = {}, ModuleScript = {}, LocalScript = {}, Script = {},
	-- 서비스
	Workspace = { GlobalWind = T.v3, CurrentCamera = T.i, Gravity = T.n },
	Terrain = { WaterColor = T.c3, WaterTransparency = T.n, WaterReflectance = T.n, WaterWaveSize = T.n, WaterWaveSpeed = T.n, Decoration = T.b },
	Lighting = { ClockTime = T.n, Brightness = T.n, Ambient = T.c3, OutdoorAmbient = T.c3, ColorShift_Top = T.c3, ExposureCompensation = T.n, GeographicLatitude = T.n },
	ReplicatedStorage = {}, ServerStorage = {}, MaterialService = {}, RunService = {}, Players = {}, Player = {}, UserInputService = { TouchEnabled = T.b, KeyboardEnabled = T.b }, DataModel = {},
}
local RANGE = { Transparency = { 0, 1 }, LightEmission = { 0, 1 }, LightInfluence = { 0, 1 }, Angle = { 0, 180 }, Reflectance = { 0, 1 } }   -- (조명 Range 는 엔진이 60 으로 알아서 자름)
M.created = {}        -- className -> 개수
M.all = {}
local Inst = {}
local function signal()
	local s = { handlers = {} }
	function s:Connect(f) assert(type(f) == 'function'); table.insert(self.handlers, f); return { Disconnect = function() end } end
	function s:Wait() return end
	function s:Fire(...) for _, f in ipairs(self.handlers) do f(...) end end
	return s
end
local function new(cls, name)
	assert(CLASSES[cls], 'unknown class ' .. tostring(cls))
	local o = { __type = 'Instance', ClassName = cls, _p = { Name = name or cls }, _ch = {}, _attr = {}, _destroyed = false }
	o._p.DescendantAdded = signal(); o._p.ChildAdded = signal()
	if cls == 'Part' or cls == 'MeshPart' then
		o._p.Anchored = false; o._p.CanCollide = true; o._p.CanQuery = true; o._p.CanTouch = true; o._p.CastShadow = true; o._p.Transparency = 0
		o._p.Size = Vector3.new(4, 1, 2); o._p.CFrame = CFrame.new(); o._p.Color = Color3.new(0.6, 0.6, 0.6); o._p.Material = Enum.Material.Plastic
	end
	if cls == 'ParticleEmitter' or cls == 'Beam' then o._p.Enabled = true; o._p.Brightness = 1; o._p.Texture = '' end
	if cls == 'PointLight' or cls == 'SpotLight' then o._p.Brightness = 1; o._p.Range = 8 end
	M.created[cls] = (M.created[cls] or 0) + 1; table.insert(M.all, o)
	return setmetatable(o, Inst)
end
M.newInstance = new
local function isA(o, c)
	if o.ClassName == c then return true end
	if c == 'BasePart' then return o.ClassName == 'Part' or o.ClassName == 'MeshPart' end
	if c == 'Instance' then return true end
	if c == 'Light' then return o.ClassName == 'PointLight' or o.ClassName == 'SpotLight' end
	return false
end
local function descendants(o, out) out = out or {} for _, c in ipairs(o._ch) do out[#out + 1] = c; descendants(c, out) end return out end
local methods = {}
function methods.IsA(o, c) return isA(o, c) end
function methods.GetChildren(o) local t = {} for i, c in ipairs(o._ch) do t[i] = c end return t end
function methods.GetDescendants(o) return descendants(o) end
function methods.FindFirstChild(o, n) for _, c in ipairs(o._ch) do if c._p.Name == n then return c end end return nil end
function methods.WaitForChild(o, n, timeout) local c = methods.FindFirstChild(o, n); if not c and not timeout then error('WaitForChild would hang: ' .. tostring(n)) end return c end
function methods.FindFirstChildOfClass(o, cls) assert(CLASSES[cls], 'unknown class ' .. tostring(cls)) for _, c in ipairs(o._ch) do if c.ClassName == cls then return c end end return nil end
function methods.FindFirstAncestorOfClass(o, cls) local p = o._p.Parent while p do if p.ClassName == cls then return p end p = p._p.Parent end return nil end
function methods.IsDescendantOf(o, a) local p = o._p.Parent while p do if p == a then return true end p = p._p.Parent end return false end
function methods.GetAttribute(o, k) return o._attr[k] end
function methods.SetAttribute(o, k, v) assert(type(k) == 'string' and #k > 0 and not k:find('[^%w_]'), 'bad attribute name ' .. tostring(k)); o._attr[k] = v end
function methods.Clone(o)
	local c = new(o.ClassName, o._p.Name)
	for k, v in pairs(o._p) do if k ~= 'Parent' and k ~= 'DescendantAdded' and k ~= 'ChildAdded' then c._p[k] = v end end
	for k, v in pairs(o._attr) do c._attr[k] = v end
	for _, ch in ipairs(o._ch) do local cc = methods.Clone(ch); cc._p.Parent = c; table.insert(c._ch, cc) end
	return c
end
function methods.Destroy(o)
	local p = o._p.Parent
	if p then for i, c in ipairs(p._ch) do if c == o then table.remove(p._ch, i) break end end end
	o._p.Parent = nil; o._destroyed = true
	for _, c in ipairs(methods.GetChildren(o)) do methods.Destroy(c) end
end
function methods.Emit(o, n) assert(o.ClassName == 'ParticleEmitter', 'Emit on non-emitter'); assert(type(n) == 'number'); rawset(o, '_emitted', (rawget(o, '_emitted') or 0) + n) end
function methods.GetService(o, n) return M.services[n] or error('unknown service ' .. tostring(n)) end
function methods.IsLoaded(o) return true end
function methods.GetSunDirection(o) assert(o.ClassName == 'Lighting'); return Vector3.new(-0.3309, 0.9125, 0.2407) end
function methods.Raycast(o, origin, dir, params) assert(o.ClassName == 'Workspace' and isT(origin, 'Vector3') and isT(dir, 'Vector3')); assert(params == nil or isT(params, 'RaycastParams')); return M.raycast and M.raycast(origin, dir, params) or nil end
function methods.BulkMoveTo(o, parts, cfs, mode) assert(#parts == #cfs) for i, p in ipairs(parts) do p.CFrame = cfs[i] end end
function methods.ReadVoxels(o, region, res) return { { { Enum.Material.Grass } } }, { { { 1 } } } end
function methods.SetBaseMaterialOverride(o, mat, name) end
Inst.__index = function(o, k)
	local m = methods[k]; if m then return m end
	local v = o._p[k]; if v ~= nil then return v end
	if k == 'Parent' then return nil end
	if k == 'Position' and o._p.CFrame then return o._p.CFrame.Position end
	local ch = methods.FindFirstChild(o, k); if ch then return ch end
	local spec = CLASSES[o.ClassName]
	if spec[k] or k == 'Character' then return nil end
	error(o.ClassName .. ' has no member "' .. tostring(k) .. '"', 2)
end
Inst.__newindex = function(o, k, v)
	assert(not o._destroyed, 'writing to destroyed ' .. o.ClassName)
	if k == 'Name' then assert(type(v) == 'string'); o._p.Name = v return end
	if k == 'Parent' then
		assert(v == nil or isT(v, 'Instance'), 'Parent must be Instance')
		local old = o._p.Parent
		if old then for i, c in ipairs(old._ch) do if c == o then table.remove(old._ch, i) break end end end
		o._p.Parent = v
		if v then
			table.insert(v._ch, o)
			local list = descendants(o); table.insert(list, 1, o)
			local a = v
			while a do for _, d in ipairs(list) do a._p.DescendantAdded:Fire(d) end a = a._p.Parent end
		end
		return
	end
	local spec = CLASSES[o.ClassName]
	local want = spec[k]
	if not want then error(o.ClassName .. ' has no settable property "' .. tostring(k) .. '"', 2) end
	if want ~= 'any' then
		local got = typeof(v)
		if not (got == want or (want == 'Instance' and v == nil)) then error(o.ClassName .. '.' .. k .. ' expects ' .. want .. ', got ' .. got, 2) end
	end
	local rg = RANGE[k]
	if rg and type(v) == 'number' then assert(v >= rg[1] - 1e-9 and v <= rg[2] + 1e-9, o.ClassName .. '.' .. k .. ' out of range: ' .. v) end
	if k == 'Transparency' and typeof(v) == 'NumberSequence' then for _, kp in ipairs(v.Keypoints) do assert(kp.Value <= 1 + 1e-9, o.ClassName .. '.Transparency keypoint > 1: ' .. kp.Value) end end
	if (k == 'Brightness' or k == 'Rate' or k == 'Width0' or k == 'Width1') and type(v) == 'number' then assert(v >= 0 and v == v, o.ClassName .. '.' .. k .. ' negative/NaN: ' .. tostring(v)) end
	if k == 'Position' and (o.ClassName == 'Part' or o.ClassName == 'MeshPart') then o._p.CFrame = CFrame.new(v) return end
	if (k == 'Attachment0' or k == 'Attachment1') and v then assert(v.ClassName == 'Attachment', 'Beam attachment must be Attachment') end
	o._p[k] = v
end
Instance = { new = function(cls) return new(cls) end }

-- ---------------------------------------------------------------- 서비스·전역
M.services = {}
for _, s in ipairs({ 'Workspace', 'Lighting', 'ReplicatedStorage', 'ServerStorage', 'MaterialService', 'RunService', 'Players', 'UserInputService' }) do M.services[s] = new(s, s) end
game = new('DataModel', 'game')
for _, s in pairs(M.services) do s.Parent = game end
game._p.Loaded = signal()
workspace = M.services.Workspace
workspace._p.Gravity = 196.2
local terrain = new('Terrain', 'Terrain'); terrain.Parent = workspace
local cam = new('Camera', 'Camera'); cam.CFrame = CFrame.new(0, 20, 120); cam.Focus = CFrame.new(0, 12, 110); cam.Parent = workspace; workspace.CurrentCamera = cam
M.services.Lighting._p.ClockTime = 13.5
M.services.RunService._p.RenderStepped = signal(); M.services.RunService._p.Heartbeat = signal()
M.services.UserInputService._p.TouchEnabled = false; M.services.UserInputService._p.KeyboardEnabled = true
local plr = new('Player', 'LocalPlayer'); plr.Parent = M.services.Players; M.services.Players._p.LocalPlayer = plr
plr._p.CharacterAdded = signal()
M.quality = 0
UserSettings = function() return { GameSettings = { SavedQualityLevel = { Value = M.quality } } } end
task = { spawn = function(f, ...) local co = coroutine.create(f); local ok, err = coroutine.resume(co, ...); if not ok then error('task.spawn: ' .. tostring(err) .. '\n' .. debug.traceback(co), 0) end return co end,
	wait = function() return 0 end, defer = function(f, ...) return f(...) end, delay = function(_, f, ...) return f(...) end }
math.clamp = function(x, a, b) assert(a <= b, 'math.clamp min > max') if x < a then return a elseif x > b then return b end return x end
math.noise = function(x, y, z) x = x or 0; y = y or 0 return 0.5 * math.sin(x * 2.3 + y * 1.7) * math.cos(x * 0.9 - y * 2.9) end
table.clear = function(t) for k in pairs(t) do t[k] = nil end end
table.find = function(t, v) for i, x in ipairs(t) do if x == v then return i end end return nil end
unpack = table.unpack
-- Luau 의 "for k, v in 테이블 do" (pairs 없이 순회) 흉내
function __iter(x)
	if type(x) == 'function' then return x end
	assert(type(x) == 'table', 'cannot iterate ' .. type(x))
	local n = #x; local i = 0; local k = nil; local arrDone = false
	return function()
		if not arrDone then i = i + 1; if i <= n then return i, x[i] end arrDone = true end
		repeat k = next(x, k) until k == nil or not (math.type(k) == 'integer' and k >= 1 and k <= n)
		if k ~= nil then return k, x[k] end
	end
end
return M
