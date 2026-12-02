"""Luau 소스를 표준 Lua 로 살짝 바꿔서(+=, pairs 없는 for, if 식) 가짜 로블록스 환경에서 실행하는 도구."""
import re, sys
from lupa import lua54
def luau_to_lua(src):
    out = []
    for ln in src.split('\n'):
        # 줄 끝 주석은 떼어 두었다가 다시 붙임 (괄호로 감쌀 때 주석이 닫는 괄호를 삼키지 않게)
        cut = None; q = None
        for i, ch in enumerate(ln):
            if q:
                if ch == q and ln[i - 1] != '\\': q = None
            elif ch in '"\'': q = ch
            elif ch == '-' and ln[i:i + 2] == '--': cut = i; break
        tail = ''
        if cut is not None and not ln[cut:].startswith('--[['):
            ln, tail = ln[:cut].rstrip(), '  ' + ln[cut:]
        ln = _line(ln) + tail
        out.append(ln)
    return '\n'.join(out)
def _line(ln):
    if True:
        # if 식:  x = if c then a else b
        m = re.match(r'^(\s*(?:local\s+)?[\w\.\[\]]+\s*=\s*)if (.+?) then (.+?) else (.+)$', ln)
        if m and not ln.rstrip().endswith('end'):
            ln = f"{m.group(1)}(function() if {m.group(2)} then return {m.group(3)} else return {m.group(4)} end end)()"
        # 복합 대입 (한 줄에 여러 개 있을 수 있음: "a += 1; b += 2", "if x then n += 1 end")
        def comp(mm):
            return f"{mm.group(1)} = {mm.group(1)} {mm.group(2)} ({mm.group(3)}){mm.group(4)}"
        ln = re.sub(r'([A-Za-z_][\w\.]*(?:\[[^\]]+\])?)\s*(\+|\-|\*|/|\.\.)=\s*(.+?)(\s*;|\s+end\b|\s+else\b|$)', comp, ln)
        # pairs 없는 for
        m = re.match(r'^(.*\bfor\s+[\w_,\s]+?\s+in\s+)(.+?)(\s+do\b.*)$', ln)
        if m:
            ex = m.group(2).strip()
            if not re.match(r'^(pairs|ipairs|next)\b', ex) and 'gmatch' not in ex:
                ln = f"{m.group(1)}__iter({ex}){m.group(3)}"
    return ln
def runtime():
    L = lua54.LuaRuntime(unpack_returned_tuples=True)
    mock = L.execute(open(__file__.rsplit('/', 1)[0] + '/roblox_mock.lua', encoding='utf-8').read())
    return L, mock
def load_chunk(L, src, name):
    f = L.eval('function(s, n) local f, err = load(s, n) if not f then error(err, 0) end return f end')
    return f(luau_to_lua(src), '=' + name)
