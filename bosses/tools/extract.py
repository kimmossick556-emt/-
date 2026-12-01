import re, base64, sys, json, struct
src, out_prefix = sys.argv[1], sys.argv[2]
html = open(src, encoding='utf8').read()
for m in re.finditer(r'<script([^>]*)type="application/octet-stream"([^>]*)>(.*?)</script>', html, re.S):
    attrs = m.group(1) + m.group(2)
    idm = re.search(r'id="([^"]+)"', attrs)
    name = idm.group(1)
    data = base64.b64decode(re.sub(r'\s+', '', m.group(3)))
    fn = f'{out_prefix}{name}.bin'
    open(fn, 'wb').write(data)
    print(name, len(data), data[:4])
    if data[:4] == b'glTF':
        jl = struct.unpack('<I', data[12:16])[0]
        j = json.loads(data[20:20+jl])
        json.dump(j, open(f'{out_prefix}{name}.json', 'w'), indent=1)
        print(' keys', list(j.keys()))
        print(' ext', j.get('extensionsUsed'), j.get('extensionsRequired'))
        print(' nodes', len(j.get('nodes', [])), 'meshes', len(j.get('meshes', [])), 'skins', len(j.get('skins', [])), 'anims', len(j.get('animations', [])), 'mats', len(j.get('materials', [])), 'tex', len(j.get('textures', [])), 'images', len(j.get('images', [])))
        for a in j.get('animations', []):
            print('  anim', a.get('name'), 'channels', len(a['channels']))
        for s in j.get('skins', []):
            print('  skin', s.get('name'), 'joints', len(s['joints']))
        for me in j.get('meshes', []):
            print('  mesh', me.get('name'), 'prims', len(me['primitives']), [ (list(p['attributes'].keys()), p.get('material')) for p in me['primitives']][:2])
