"""SetupHQMap(설치 도구) + ZoneLighting 을 가짜 로블록스 환경에서 실행해 본다.
    python extract_scripts.py <플레이스.rbxlx> <스크립트 폴더>      (배치 데이터·WorldConfig 를 꺼냄)
    python test_setup.py <lua 폴더> <스크립트 폴더>
"""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import run_mock
N = (sys.argv[1] if len(sys.argv) > 1 else 'PetRPG_HQ_v5.2/Source/WorldTreeHoly/lua').rstrip('/') + '/'
S = (sys.argv[2] if len(sys.argv) > 2 else 'scripts').rstrip('/') + '/'
rd = lambda p: open(p, encoding='utf-8').read()
L, mock = run_mock.runtime()
L.globals().LUAU = lambda s: run_mock.luau_to_lua(s)
L.execute('''
local cache = {}
function require(m)
    assert(typeof(m) == "Instance" and m.ClassName == "ModuleScript", "require needs ModuleScript")
    if cache[m] == nil then
        local f, err = load(LUAU(rawget(m, "_src")), "=" .. m.Name); if not f then error(err, 0) end
        cache[m] = { f() }
    end
    return cache[m][1]
end
function MOD(parent, name, src) local m = Instance.new("ModuleScript"); m.Name = name; rawset(m, "_src", src); m.Parent = parent; return m end
function FOLDER(parent, name) local f = Instance.new("Folder"); f.Name = name; f.Parent = parent; return f end
''')
G = L.globals()
SS = L.eval('game:GetService("ServerStorage")'); RS = L.eval('game:GetService("ReplicatedStorage")')
root = G.FOLDER(SS, 'PetRPG'); hq = G.FOLDER(root, 'HQ'); tools = G.FOLDER(root, 'Tools'); pls = G.FOLDER(hq, 'Placements')
G.MOD(hq, 'Manifest', rd(N + 'Manifest.lua'))
for n in ('P01', 'P02', 'P03'): G.MOD(pls, n, rd(S + f'ServerStorage/PetRPG/HQ/Placements/{n}.ModuleScript.lua'))
tool = G.MOD(tools, 'SetupHQMap', rd(N + 'SetupHQMap.lua'))
prg = G.FOLDER(RS, 'PetRPG'); G.MOD(prg, 'WorldConfig', rd(S + 'ReplicatedStorage/PetRPG/WorldConfig.ModuleScript.lua'))
# 3D 가져오기 결과 흉내: 목록의 모든 메시 이름을 Workspace 의 모델 안에 만들어 둠 (+ 옛 세계수 빛 템플릿을 보관함에 미리 넣어 둠)
L.execute('''
local Manifest = require(game:GetService("ServerStorage").PetRPG.HQ.Manifest)
local models = {}
local n, id = 0, 5000
for name, asset in pairs(Manifest.parts) do
    local m = models[asset]
    if not m then m = Instance.new("Model"); m.Name = asset; m.Parent = workspace; models[asset] = m end
    local p = Instance.new("MeshPart"); p.Name = name; p.Parent = m
    local isNeon = false
    for _, P in ipairs(Manifest.assets[asset].parts) do if name:find("^" .. asset .. "_" .. P.n .. "_LOD%d$") and P.k == "neon" then isNeon = true end end
    if not isNeon then
        local sa = Instance.new("SurfaceAppearance"); id = id + 1
        sa.ColorMap = "rbxassetid://" .. id; sa.NormalMap = "rbxassetid://1"; sa.RoughnessMap = "rbxassetid://2"; sa.MetalnessMap = "rbxassetid://3"; sa.Parent = p
    end
    n = n + 1
end
local tpl = Instance.new("Folder"); tpl.Name = "PetRPG_HQ_Templates"; tpl.Parent = game:GetService("ServerStorage")
local old = Instance.new("Folder"); old.Name = "WT_HolyLight"; old.Parent = tpl
for _, nm in ipairs({"Rays", "RaysCore", "Circle"}) do for l = 0, 2 do local p = Instance.new("MeshPart"); p.Name = "WT_HolyLight_" .. nm .. "_LOD" .. l; p.Parent = old end end
NIMPORT = n
''')
print('imported mesh parts:', G.NIMPORT)
L.execute('require(game:GetService("ServerStorage").PetRPG.Tools.SetupHQMap)()')
res = L.eval('''function(mock)
    local out = {}
    for _, p in ipairs(mock.prints) do out[#out + 1] = "PRINT " .. p end
    for _, p in ipairs(mock.warnings) do out[#out + 1] = "WARN  " .. p end
    local RS = game:GetService("ReplicatedStorage")
    local fx = RS:FindFirstChild("PetRPG_HQ_FX")
    local a = {}
    for k, v in pairs(fx._attr) do a[#a + 1] = k .. "=" .. v end
    table.sort(a); out[#out + 1] = "FX attributes (" .. #a .. "): " .. table.concat(a, ", ")
    local hq = workspace:FindFirstChild("PetRPG_HQ")
    local holy, fxtex, oldrays, total = {}, 0, 0, 0
    for _, d in ipairs(hq:GetDescendants()) do
        if d.ClassName == "MeshPart" then
            total = total + 1
            if d.Name:find("FXTex_") then fxtex = fxtex + 1 end
            if d.Name:find("WT_HolyLight_Rays") or d.Name:find("WT_HolyLight_Circle") then oldrays = oldrays + 1 end
            if d.Name:find("^WT_HolyLight_") then
                holy[#holy + 1] = string.format("%s mat=%s tr=%.2f size=(%.1f,%.2f,%.1f) pos=(%.1f,%.3f,%.1f) collide=%s shadow=%s", d.Name, d.Material.Name, d.Transparency,
                    d.Size.X, d.Size.Y, d.Size.Z, d.CFrame.Position.X, d.CFrame.Position.Y, d.CFrame.Position.Z, tostring(d.CanCollide), tostring(d.CastShadow))
            end
        end
    end
    table.sort(holy)
    for _, h in ipairs(holy) do out[#out + 1] = "PLACED " .. h end
    out[#out + 1] = string.format("placed LOD0 mesh parts=%d, FXTex placed=%d, old rays placed=%d", total, fxtex, oldrays)
    local lod = RS:FindFirstChild("PetRPG_HQ_LOD"); local nl = 0
    for _, d in ipairs(lod:GetDescendants()) do if d.ClassName == "MeshPart" and d.Name:find("^WT_HolyLight_") then nl = nl + 1 end end
    out[#out + 1] = "WT_HolyLight LOD1/2 parts in ReplicatedStorage: " .. nl
    local tpl = game:GetService("ServerStorage").PetRPG_HQ_Templates.WT_HolyLight
    local names = {}
    for _, c in ipairs(tpl:GetChildren()) do names[#names + 1] = c.Name:gsub("WT_HolyLight_", "") end
    table.sort(names); out[#out + 1] = "templates kept in WT_HolyLight folder (" .. #names .. "): " .. table.concat(names, " ")
    local lf = workspace:FindFirstChild("PetRPG_WorldTreeLight"); out[#out + 1] = "fill lights: " .. #lf:GetChildren()
    return table.concat(out, "\\n")
end''')(mock)
print(res)
# ---- 두 번 실행해도 되는지 (다시 배치)
L.execute('require(game:GetService("ServerStorage").PetRPG.Tools.SetupHQMap)()')
print('second run OK; last print:', L.eval('function(m) return m.prints[#m.prints - 1] end')(mock))

# ---- ZoneLighting
L2, mock2 = run_mock.runtime()
L2.globals().LUAU = lambda s: run_mock.luau_to_lua(s)
L2.execute('''
local cache = {}
function require(m) if cache[m] == nil then local f, err = load(LUAU(rawget(m, "_src")), "=" .. m.Name); if not f then error(err, 0) end cache[m] = { f() } end return cache[m][1] end
''')
L2.eval('function(src) local f = Instance.new("Folder"); f.Name = "PetRPG"; f.Parent = game:GetService("ReplicatedStorage"); local m = Instance.new("ModuleScript"); m.Name = "WorldConfig"; rawset(m, "_src", src); m.Parent = f end')(rd(S + 'ReplicatedStorage/PetRPG/WorldConfig.ModuleScript.lua'))
run_mock.load_chunk(L2, rd(N + 'ZoneLighting.lua'), 'ZoneLighting')()
probe = L2.eval('''function(x, z)
    local plr = game:GetService("Players").LocalPlayer
    local ch = Instance.new("Model"); ch.Name = "Char"; local hrp = Instance.new("Part"); hrp.Name = "HumanoidRootPart"; hrp.CFrame = CFrame.new(x, 5, z); hrp.Parent = ch
    plr._p.Character = ch
    for i = 1, 400 do game:GetService("RunService")._p.RenderStepped:Fire(1 / 60) end
    local Lg = game:GetService("Lighting")
    local b = Lg:FindFirstChildOfClass("BloomEffect"); local a = Lg:FindFirstChildOfClass("Atmosphere"); local c = Lg:FindFirstChildOfClass("ColorCorrectionEffect")
    return string.format("clock=%.2f expo=%.3f amb=(%.2f,%.2f,%.2f) haze=%.2f glare=%.2f dens=%.3f bloom=%.2f size=%.1f thr=%.2f sat=%.2f con=%.3f", Lg.ClockTime, Lg.ExposureCompensation,
        Lg.Ambient.R, Lg.Ambient.G, Lg.Ambient.B, a.Haze, a.Glare, a.Density, b.Intensity, b.Size, b.Threshold, c.Saturation, c.Contrast)
end''')
for nm, (x, z) in {'world tree (0,60)': (0, 60), 'holy edge (0,215)': (0, 215), 'lobby (0,845)': (0, 845), 'ice arena': (-437.6, -486), 'lava arena': (510.5, -510.5)}.items():
    print(f'{nm:20s}', probe(x, z))
print('ZoneLighting warnings:', list(mock2.warnings.values()) or 'none')
