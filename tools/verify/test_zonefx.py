"""HQ_ZoneFX 를 가짜 로블록스 환경에서 실행 (품질 3단계 + 모바일 + 텍스처 없는 경우).
    python test_zonefx.py <lua 폴더>
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import run_mock
LUA = sys.argv[1] if len(sys.argv) > 1 else 'PetRPG_HQ_v5.2/Source/WorldTreeHoly/lua'
def run(quality, with_tex, touch=False, label=''):
    L, mock = run_mock.runtime()
    G = L.globals()
    L.execute(f"MOCKQ = {quality}")
    mock.quality = quality
    setup = L.eval('''function(mock, withTex, touch)
        local RS = game:GetService("ReplicatedStorage")
        game:GetService("UserInputService")._p.TouchEnabled = touch
        game:GetService("UserInputService")._p.KeyboardEnabled = not touch
        if withTex then
            local f = Instance.new("Folder"); f.Name = "PetRPG_HQ_FX"; f.Parent = RS
            for i, n in ipairs({"ShaftSoft","ShaftStreak","ShaftSoftR","ShaftStreakR","Glow","Spark","Petal","Dapple","Ring"}) do f:SetAttribute(n, "rbxassetid://" .. (1000 + i)) end
        end
        -- 배치된 맵 흉내: 문양·심장·결 부품 + 떠 있는 바위
        local hq = Instance.new("Folder"); hq.Name = "PetRPG_HQ"
        local cells = Instance.new("Folder"); cells.Name = "Cells"; cells.Parent = hq
        local c = Instance.new("Folder"); c.Name = "0_0"; c.Parent = cells
        local l0 = Instance.new("Folder"); l0.Name = "LOD0"; l0.Parent = c
        local function mp(name, y, tr, neon)
            local p = Instance.new("MeshPart"); p.Name = name; p.Anchored = true; p.CFrame = CFrame.new(0, y, 0); p.Transparency = tr
            p.Material = Enum.Material.Neon; p.Color = Color3.new(1, 0.9255, 0.5882); p.Parent = l0; return p
        end
        mp("WT_HolyLight_SigilUpper_LOD0", 23.775, 0.12); mp("WT_HolyLight_RunesUpper_LOD0", 23.775, 0.05)
        mp("WT_HolyLight_SigilInner_LOD0", 13.775, 0.12); mp("WT_HolyLight_SigilStar_LOD0", 13.775, 0.1)
        mp("WT_HolyLight_RunesLower_LOD0", 13.775, 0.05); mp("WT_HolyLight_SigilOuter_LOD0", 13.775, 0.12)
        local h = mp("WT_TreeBase_Heart_LOD0", 44.27, 0); h.CFrame = CFrame.new(1.68, 44.27, 7.96)
        local pl = Instance.new("PointLight"); pl.Range = 60; pl.Brightness = 2.2; pl.Parent = h
        mp("WT_TreeBase_Veins_LOD0", 82.6, 0.1)
        local fr = mp("VO2_FloatRock_A_Rock_LOD0", 70, 0); fr:SetAttribute("BobPhase", 1.2)
        mp("IC3_Waterfall_Foam_LOD0", 5, 0); mp("VO2_Fumarole_Glow_LOD0", 61, 0); mp("VO2_Lavafall_Lava_LOD0", 61, 0)
        hq.Parent = workspace
        return hq
    end''')
    hq = setup(mock, with_tex, touch)
    src = open(os.path.join(LUA, 'HQ_ZoneFX.lua'), encoding='utf-8').read()
    chunk = run_mock.load_chunk(L, src, 'HQ_ZoneFX')
    chunk()
    step = L.eval('''function(mock, frames, cx, cy, cz, dt)
        local RS = game:GetService("RunService")
        workspace.CurrentCamera.CFrame = CFrame.new(cx, cy, cz)
        for i = 1, frames do RS._p.RenderStepped:Fire(dt); RS._p.Heartbeat:Fire(dt) end
    end''')
    # 가까이(성소), 중간(잔디밭), 로비, 아주 멀리
    L.execute("local c = os.clock; local t = c(); os.clock = function() t = t + 0.021; return t end")   # 프레임마다 시간이 흐르게
    for (cx, cy, cz) in [(0, 30, 100), (60, 20, 40), (0, 12, 845), (4000, 50, 4000), (0, 30, 100)]:
        step(mock, 240, cx, cy, cz, 1 / 60)
    stats = L.eval('''function(mock)
        local out = { created = {}, warnings = {}, beams = {}, emit = 0, enabled = 0, emitters = 0 }
        for k, v in pairs(mock.created) do out.created[k] = v end
        for i, w in ipairs(mock.warnings) do out.warnings[i] = w end
        local fx = workspace:FindFirstChild("HQ_HolyFX")
        out.hasRoot = fx ~= nil
        local nb, tex, notex, wmax, bmin, bmax, lights = 0, 0, 0, 0, 1e9, 0, 0
        if fx then
            for _, d in ipairs(fx:GetDescendants()) do
                if d.ClassName == "Beam" then
                    nb = nb + 1; if d.Texture ~= "" then tex = tex + 1 else notex = notex + 1 end
                    wmax = math.max(wmax, d.Width0, d.Width1); bmin = math.min(bmin, d.Brightness); bmax = math.max(bmax, d.Brightness)
                    assert(d.Attachment0 and d.Attachment1 and d.Attachment0.Parent and d.Attachment1.Parent, "beam without attachments")
                elseif d.ClassName == "ParticleEmitter" then
                    out.emitters = out.emitters + 1; out.emit = out.emit + (rawget(d, '_emitted') or 0); if d.Enabled then out.enabled = out.enabled + 1 end
                    assert(d.Texture ~= "", "emitter without texture")
                elseif d.ClassName == "SpotLight" or d.ClassName == "PointLight" then lights = lights + 1 end
            end
        end
        out.nb = nb; out.tex = tex; out.notex = notex; out.wmax = wmax; out.bmin = bmin; out.bmax = bmax; out.lights = lights
        local s = {}
        for _, n in ipairs({"WT_HolyLight_RunesLower_LOD0", "WT_HolyLight_RunesUpper_LOD0", "WT_HolyLight_SigilStar_LOD0", "WT_TreeBase_Veins_LOD0", "WT_TreeBase_Heart_LOD0"}) do
            local p = workspace.PetRPG_HQ.Cells["0_0"].LOD0:FindFirstChild(n)
            s[#s + 1] = string.format("%s tr=%.3f pos=(%.2f,%.2f,%.2f) look=(%.3f,%.3f,%.3f)", n:sub(4), p.Transparency, p.CFrame.Position.X, p.CFrame.Position.Y, p.CFrame.Position.Z, p.CFrame.LookVector.X, p.CFrame.LookVector.Y, p.CFrame.LookVector.Z)
        end
        out.parts = table.concat(s, " | ")
        local hl = workspace.PetRPG_HQ.Cells["0_0"].LOD0.WT_TreeBase_Heart_LOD0:FindFirstChildOfClass("PointLight")
        out.heartLight = hl.Brightness
        local L = game:GetService("Lighting")
        out.rays = L.HQ_SunRays.Intensity .. "/" .. L.HQ_SunRays.Spread
        return out
    end''')(mock)
    cr = dict(stats.created.items())
    print(f"[{label}] root={stats.hasRoot} beams={stats.nb} (textured {stats.tex}, plain {stats.notex}) maxWidth={stats.wmax:.0f} brightness {stats.bmin:.2f}..{stats.bmax:.2f} "
          f"emitters={stats.emitters} (enabled {stats.enabled}, prefilled {stats.emit}) lights={stats.lights}")
    print('   created:', {k: cr[k] for k in sorted(cr) if k in ('Beam', 'ParticleEmitter', 'SpotLight', 'PointLight', 'Attachment', 'Part')})
    print('   parts  :', stats.parts)
    print('   heart light brightness:', round(stats.heartLight, 3), '| sunrays', stats.rays)
    ws = list(stats.warnings.values())
    print('   warnings:', ws if ws else 'none')
    return ws
bad = []
bad += run(0, True, label='high + textures')
bad += [w for w in run(5, True, label='medium + textures')]
bad += [w for w in run(2, True, label='low + textures')]
bad += [w for w in run(0, True, touch=True, label='mobile + textures')]
w = run(0, False, label='high, NO textures (fallback)')
bad += [x for x in w if '기본 모양' not in x]
print('UNEXPECTED WARNINGS:', bad if bad else 'none')
