import sys, os, re
import xml.etree.ElementTree as ET
src = sys.argv[1]; out = sys.argv[2]
tree = ET.parse(src); root = tree.getroot()
def name_of(item):
    props = item.find('Properties')
    if props is None: return '?'
    for p in props:
        if p.get('name') == 'Name': return p.text or ''
    return '?'
rows = []
def walk(item, path):
    cls = item.get('class'); nm = name_of(item)
    p = path + [nm]
    if cls in ('Script','LocalScript','ModuleScript'):
        props = item.find('Properties'); s = ''
        extra = {}
        for q in props:
            if q.get('name') == 'Source': s = q.text or ''
            if q.get('name') in ('RunContext','Disabled','Enabled'): extra[q.get('name')] = q.text
        fn = os.path.join(out, '/'.join(p) + '.' + cls + '.lua')
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        open(fn,'w').write(s)
        rows.append((len(s), cls, '/'.join(p), extra))
    for ch in item.findall('Item'):
        walk(ch, p)
for it in root.findall('Item'):
    walk(it, [])
for r in sorted(rows, key=lambda r: r[2]): print(r)
# class histogram of top-level services
import collections
c = collections.Counter()
for it in root.iter('Item'): c[it.get('class')] += 1
print(c.most_common(40))
