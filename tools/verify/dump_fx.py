"""HQ_ZoneFX 가 실제로 만드는 Beam·입자·조명을 가짜 환경에서 뽑아 JSON 으로 저장 (미리보기 렌더용)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import run_mock
LUA = sys.argv[1] if len(sys.argv) > 1 else 'PetRPG_HQ_v5.2/Source/WorldTreeHoly/lua'
OUTJ = sys.argv[2] if len(sys.argv) > 2 else 'fx_dump.json'
L, mock = run_mock.runtime()
L.execute('''
local f = Instance.new("Folder"); f.Name = "PetRPG_HQ_FX"; f.Parent = game:GetService("ReplicatedStorage")
for _, n in ipairs({"ShaftSoft","ShaftStreak","ShaftSoftR","ShaftStreakR","Glow","Spark","Petal","Dapple","Ring"}) do f:SetAttribute(n, "tex:" .. n) end
local hq = Instance.new("Folder"); hq.Name = "PetRPG_HQ"; hq.Parent = workspace
''')
run_mock.load_chunk(L, open(os.path.join(LUA, 'HQ_ZoneFX.lua'), encoding='utf-8').read(), 'HQ_ZoneFX')()
out = L.eval('''function()
    local function v3(v) return { v.X, v.Y, v.Z } end
    local function c3(c) return { c.R, c.G, c.B } end
    local function ns(s, def) if not s then return { { 0, def }, { 1, def } } end local t = {} for i, k in ipairs(s.Keypoints) do t[i] = { k.Time, k.Value } end return t end
    local function cf(c) return { p = v3(c.p), r = { c.r[1], c.r[2], c.r[3], c.r[4], c.r[5], c.r[6], c.r[7], c.r[8], c.r[9] } } end
    local res = { beams = {}, emitters = {}, spots = {}, points = {} }
    for _, d in ipairs(workspace.HQ_HolyFX:GetDescendants()) do
        if d.ClassName == "Beam" then
            table.insert(res.beams, { p0 = v3(d.Attachment0.Position), p1 = v3(d.Attachment1.Position), w0 = d.Width0, w1 = d.Width1, tex = d.Texture,
                c0 = c3(d.Color.Keypoints[1].Value), c1 = c3(d.Color.Keypoints[2].Value), tr = ns(d.Transparency, 0), bright = d.Brightness })
        elseif d.ClassName == "ParticleEmitter" then
            local p = d.Parent
            local e = { cf = cf(p.CFrame), size = v3(p.Size), tex = d.Texture, rate = d.Rate, life = { d.Lifetime.Min, d.Lifetime.Max }, speed = { d.Speed.Min, d.Speed.Max },
                dir = d.EmissionDirection and d.EmissionDirection.Name or "Top", sizeSeq = ns(d.Size, 1), tr = ns(d.Transparency, 0),
                c0 = c3(d.Color.Keypoints[1].Value), c1 = c3(d.Color.Keypoints[2].Value), bright = d.Brightness,
                orient = d.Orientation and d.Orientation.Name or "FacingCamera", acc = d.Acceleration and v3(d.Acceleration) or { 0, 0, 0 },
                squash = d.Squash and d.Squash.Keypoints[1].Value or 0 }
            table.insert(res.emitters, e)
        elseif d.ClassName == "SpotLight" then
            local c = d.Parent.CFrame
            table.insert(res.spots, { p = v3(c.p), look = v3(c.LookVector), angle = d.Angle, bright = d.Brightness, color = c3(d.Color), range = d.Range })
        elseif d.ClassName == "PointLight" then
            table.insert(res.points, { p = v3(d.Parent.CFrame.p), bright = d.Brightness, color = c3(d.Color), range = d.Range })
        end
    end
    return res
end''')()
def conv(x):
    if hasattr(x, 'items'):
        d = dict(x.items())
        if d and all(isinstance(k, int) for k in d): return [conv(d[k]) for k in sorted(d)]
        return {k: conv(v) for k, v in d.items()}
    return x
data = conv(out)
json.dump(data, open(OUTJ, 'w'))
print({k: len(v) for k, v in data.items()}, 'warnings:', list(mock.warnings.values()))
b = data['beams']
import math
for i in [0, 1, 2, 3, 4]:
    x = b[i]; print(i, [round(v, 1) for v in x['p0']], '->', [round(v, 1) for v in x['p1']], 'w', round(x['w0'], 1), round(x['w1'], 1), x['tex'], 'tr', [[round(a, 2), round(c, 3)] for a, c in x['tr']], 'B', round(x['bright'], 2))
