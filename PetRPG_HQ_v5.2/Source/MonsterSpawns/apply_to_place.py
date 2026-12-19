"""플레이스 파일(.rbxlx)에 몬스터 자리 패치를 넣는다: MonsterStats · LabelData 소스 교체 + Workspace.MonsterSpawns 에 새 자리 표시 추가.

    python apply_to_place.py <원본.rbxlx> <결과.rbxlx> [이 폴더]
"""
import json, os, re, sys
OPEN = '<ProtectedString name="Source"><![CDATA['; CLOSE = ']]></ProtectedString>'
def main(src, dst, here):
    t = open(src, 'rb').read().decode('utf-8')
    for name in ('MonsterStats', 'LabelData'):
        key = f'<string name="Name">{name}</string>'
        assert t.count(key) == 1, (name, t.count(key))
        a = t.index(OPEN, t.index(key)) + len(OPEN); b = t.index(CLOSE, a)
        new = open(os.path.join(here, 'lua', name + '.lua'), encoding='utf-8').read(); assert ']]>' not in new
        print(f'{name:13s} {b - a:6d} -> {len(new):6d} 글자'); t = t[:a] + new + t[b:]
    added = json.load(open(os.path.join(here, 'added_spawns.json'), encoding='utf-8'))['added']
    if '<string name="Name">MonsterSpawns</string>' in t:
        ref = max(int(x) for x in re.findall(r'referent="R(\d+)"', t))
        have = re.findall(r'<string name="Name">((?:rabbit|boar|insect|worm|plant)_(\d+))</string>', t)
        n = max(int(i) for _, i in have); items = ''
        for s in added:
            n += 1; ref += 1
            m = re.search(r'<Item class="Part" referent="R\d+"><Properties><string name="Name">%s_\d+</string>.*?</Properties></Item>' % s['key'], t, re.S)
            x = m.group(0)
            x = re.sub(r'referent="R\d+"', f'referent="R{ref}"', x, count=1)
            x = re.sub(r'<string name="Name">\w+</string>', '<string name="Name">%s_%02d</string>' % (s['key'], n), x, count=1)
            cf = '<X>%s</X><Y>%s</Y><Z>%s</Z><R00>%s</R00><R01>0</R01><R02>%s</R02><R10>0</R10><R11>1</R11><R12>0</R12><R20>%s</R20><R21>0</R21><R22>%s</R22>' % (
                s['x'], s['y'], s['z'], s['cos'], s['sin'], -s['sin'], s['cos'])
            x = re.sub(r'(<CoordinateFrame name="CFrame">).*?(</CoordinateFrame>)', lambda mm: mm.group(1) + cf + mm.group(2), x, count=1, flags=re.S)
            items += x
        i = t.index('<string name="Name">MonsterSpawns</string>'); j = t.index('</Item></Item>', i) + len('</Item>')
        t = t[:j] + items + t[j:]
        print('자리 표시', len(added), '개 추가')
    else:
        print('MonsterSpawns 폴더가 없음 (이미 몬스터를 설치한 플레이스): 자리 표시는 건너뜀')
    open(dst, 'wb').write(t.encode('utf-8'))
if __name__ == '__main__':
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(__file__)))
