"""플레이스 파일(.rbxlx)에 이 패치의 스크립트 4개(Manifest, SetupHQMap, HQ_ZoneFX, ZoneLighting)만 덮어쓴다.
나머지 내용은 한 글자도 건드리지 않는다.

    python apply_to_place.py <원본.rbxlx> <결과.rbxlx> [lua 폴더]

lua 폴더를 생략하면 이 파일 옆의 lua/ 를 쓴다.
"""
import os, sys

NAMES = ('Manifest', 'SetupHQMap', 'HQ_ZoneFX', 'ZoneLighting')
OPEN = '<ProtectedString name="Source"><![CDATA['
CLOSE = ']]></ProtectedString>'

def main(src, dst, lua_dir):
    text = open(src, 'rb').read().decode('utf-8')
    for name in NAMES:
        key = f'<string name="Name">{name}</string>'
        if text.count(key) != 1:
            raise SystemExit(f'{name}: 플레이스 안에서 이름이 {text.count(key)}번 나옴 (1번이어야 함)')
        i = text.index(key)
        a = text.index(OPEN, i)
        if a - (i + len(key)) > 200:
            raise SystemExit(f'{name}: Name 바로 뒤에 Source 가 없음')
        a += len(OPEN)
        b = text.index(CLOSE, a)
        new = open(os.path.join(lua_dir, name + '.lua'), encoding='utf-8').read()
        if ']]>' in new:
            raise SystemExit(f'{name}: 소스에 CDATA 끝 표시가 들어 있음')
        print(f'{name:13s} {b - a:7d} -> {len(new):7d} 글자')
        text = text[:a] + new + text[b:]
    open(dst, 'wb').write(text.encode('utf-8'))

if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    here = os.path.dirname(os.path.abspath(__file__))
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, 'lua'))
