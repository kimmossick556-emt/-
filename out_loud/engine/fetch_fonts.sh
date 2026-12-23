#!/bin/sh
# OFL-1.1 Korean fonts used on the signs and in the letter, from the npm @fontsource packages (needs node, python3 + fonttools + brotli)
set -e; cd "$(dirname "$0")"; mkdir -p fonts; T=$(mktemp -d); cd "$T"; npm init -y >/dev/null
npm i --silent @fontsource/jua @fontsource/do-hyeon @fontsource/yeon-sung @fontsource/song-myung @fontsource/black-han-sans @fontsource/nanum-pen-script @fontsource/east-sea-dokdo @fontsource/nanum-brush-script @fontsource/gaegu @fontsource/gamja-flower @fontsource/kirang-haerang @fontsource/gowun-batang
OUT="$OLDPWD/fonts" python3 - <<'P'
import glob,os,re
from fontTools.ttLib import TTFont
from fontTools.merge import Merger
for d in glob.glob('node_modules/@fontsource/*'):
    n=os.path.basename(d)
    for w in ('400','700'):
        fs=[f for f in glob.glob(f'{d}/files/{n}-*-{w}-normal.woff2')]
        if not fs: continue
        t=[]
        for i,f in enumerate(fs): x=TTFont(f); x.flavor=None; p=f'{n}{w}{i}.ttf'; x.save(p); t.append(p)
        (Merger().merge(t) if len(t)>1 else TTFont(t[0])).save(f"{os.environ['OUT']}/{n}-{w}.ttf"); print(n,w)
P
