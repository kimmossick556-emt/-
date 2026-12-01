import json, sys
j = json.load(open(sys.argv[1]))
nodes = j['nodes']
parent = {}
for i, n in enumerate(nodes):
    for c in n.get('children', []):
        parent[c] = i
joints = set(j['skins'][0]['joints']) if j.get('skins') else set()
def show(i, d):
    n = nodes[i]
    tags = []
    if i in joints: tags.append('J')
    if 'mesh' in n: tags.append('mesh%d' % n['mesh'])
    if 'skin' in n: tags.append('skin')
    t = n.get('translation')
    ts = (' t=[%s]' % ','.join('%.3f' % x for x in t)) if t else ''
    print('  ' * d + f"{i}:{n.get('name')} {' '.join(tags)}{ts}")
    for c in n.get('children', []):
        show(c, d + 1)
for r in j['scenes'][j.get('scene', 0)]['nodes']:
    show(r, 0)
