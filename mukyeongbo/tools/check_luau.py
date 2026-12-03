#!/usr/bin/env python3
"""Luau 소스 간이 정적 검사 (정식 문법/타입 검사기가 아니다 — luau-lsp 가 없을 때 쓰는 보조 도구).

검사 항목
  1) 블록 짝: function / if / do / repeat  ↔  end / until   (if-식은 제외)
  2) 괄호 짝: () [] {}
  3) '(' 로 시작하는 줄(앞 문장과 붙어 함수 호출로 해석될 수 있는 모호한 문법)
  4) Luau에 없는 연산자(!=, &&, ||, ++) 와 닫히지 않은 문자열/주석
  5) 모듈 간 API: 다른 모듈의 함수를 부르는 곳이 실제 정의와 맞는지
  6) Config.섹션.키 참조가 Config.luau 에 실제로 있는지 (cfg 같은 별칭 포함)
  7) (선택) Enum.X.Y 가 Roblox 타입 정의에 있는지:  check_luau.py --types globalTypes.d.luau

사용법:  python3 tools/check_luau.py [--types <globalTypes.d.luau 경로>]
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXPR_PREV = {"=", "(", ",", "{", "[", "return", "and", "or", "not", "+", "-", "*", "/", "..", "==", "~=", "<", ">",
             "<=", ">=", "+=", "-=", "*=", "/=", "..=", "^", "%", "//", ":", "::"}


def tokenize(src, problems, name):
    """주석·문자열을 걸러 (토큰, 줄번호) 목록을 만든다."""
    tokens = []
    i, n, line = 0, len(src), 1
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
        elif c in " \t\r":
            i += 1
        elif src.startswith("--", i):
            m = re.match(r"--\[(=*)\[", src[i:])
            if m:
                close = "]" + m.group(1) + "]"
                j = src.find(close, i)
                if j < 0:
                    problems.append(f"{name}:{line}: 닫히지 않은 블록 주석")
                    return tokens
                line += src.count("\n", i, j)
                i = j + len(close)
            else:
                j = src.find("\n", i)
                i = n if j < 0 else j
        elif c in "\"'`":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                if j < n and src[j] == "\n" and c != "`":
                    problems.append(f"{name}:{line}: 닫히지 않은 문자열")
                    break
                j += 1
            tokens.append(("<string>", line))
            line += src.count("\n", i, j)
            i = j + 1
        elif re.match(r"\[=*\[", src[i:]):
            m = re.match(r"\[(=*)\[", src[i:])
            close = "]" + m.group(1) + "]"
            j = src.find(close, i)
            if j < 0:
                problems.append(f"{name}:{line}: 닫히지 않은 긴 문자열")
                return tokens
            tokens.append(("<string>", line))
            line += src.count("\n", i, j)
            i = j + len(close)
        else:
            m = re.match(r"[A-Za-z_][A-Za-z0-9_]*|\d[\w.]*|\.\.\.|\.\.=|\.\.|::|->|==|~=|<=|>=|\+=|-=|\*=|/=|//|!=|&&|\|\||\+\+|.", src[i:])
            tok = m.group(0)
            tokens.append((tok, line))
            i += len(tok)
    return tokens


def check_syntax(name, src, problems):
    tokens = tokenize(src, problems, name)
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    prev = None
    for idx, (tok, line) in enumerate(tokens):
        if tok in ("!=", "&&", "||", "++"):
            problems.append(f"{name}:{line}: Luau에 없는 연산자 '{tok}'")
        if tok in "([{" and len(tok) == 1:
            stack.append((tok, line))
        elif tok in pairs:
            if not stack or stack[-1][0] != pairs[tok]:
                problems.append(f"{name}:{line}: 괄호 짝이 안 맞음 '{tok}'")
                return
            stack.pop()
        elif tok in ("function", "do", "repeat"):
            stack.append((tok, line))
        elif tok == "if":
            if prev not in EXPR_PREV:          # 문장 if 만 end 가 필요하다(if-식은 제외)
                stack.append((tok, line))
        elif tok == "end":
            if not stack or stack[-1][0] not in ("function", "do", "if"):
                problems.append(f"{name}:{line}: 짝 없는 end")
                return
            stack.pop()
        elif tok == "until":
            if not stack or stack[-1][0] != "repeat":
                problems.append(f"{name}:{line}: 짝 없는 until")
                return
            stack.pop()
        prev = tok
    for tok, line in stack:
        problems.append(f"{name}:{line}: 닫히지 않은 '{tok}'")
    # '(' 로 시작하는 줄
    for lineno, text in enumerate(src.split("\n"), 1):
        if re.match(r"\s*\(", text):
            problems.append(f"{name}:{lineno}: '(' 로 시작하는 줄(모호한 문법 가능)")


def config_schema(src):
    schema = {}
    for m in re.finditer(r"^Config\.(\w+) = \{\n(.*?)^\}", src, re.S | re.M):
        schema[m.group(1)] = set(re.findall(r"^\t(\w+) = ", m.group(2), re.M))
    funcs = set(re.findall(r"^function Config\.(\w+)", src, re.M))
    return schema, funcs


def strip_comments(src):
    src = re.sub(r"--\[(=*)\[.*?\]\1\]", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    return re.sub(r"--[^\n]*", "", src)


def main():
    types_path = None
    if "--types" in sys.argv:
        types_path = sys.argv[sys.argv.index("--types") + 1]
    files = {}
    for base, _, names in os.walk(ROOT):
        for f in names:
            if f.endswith(".luau"):
                path = os.path.join(base, f)
                files[os.path.relpath(path, ROOT)] = open(path, encoding="utf-8").read()
    problems = []
    for name, src in sorted(files.items()):
        check_syntax(name, src, problems)

    # 모듈 API
    modules = {os.path.basename(n)[:-5]: s for n, s in files.items() if "ReplicatedStorage" in n}
    defs = {}
    for mod, src in modules.items():
        defs[mod] = set(re.findall(rf"^function {mod}\.(\w+)", src, re.M)) | set(re.findall(rf"^{mod}\.(\w+) = ", src, re.M))
    schema, config_funcs = config_schema(modules["Config"])
    api_refs = 0
    for name, raw in sorted(files.items()):
        src = strip_comments(raw)
        for mod in modules:
            if mod == "Config":
                continue
            for m in re.finditer(rf"(?<![\w.]){mod}\.(\w+)", src):
                api_refs += 1
                if m.group(1) not in defs[mod]:
                    line = src.count("\n", 0, m.start()) + 1
                    problems.append(f"{name}:{line}: {mod}.{m.group(1)} 가 정의되어 있지 않음")
        # Config 직접 참조
        for m in re.finditer(r"\bConfig\.(\w+)(?:\.(\w+))?", src):
            section, key = m.group(1), m.group(2)
            line = src.count("\n", 0, m.start()) + 1
            if section in config_funcs:
                continue
            if section not in schema:
                problems.append(f"{name}:{line}: Config.{section} 섹션 없음")
            elif key and key not in schema[section]:
                problems.append(f"{name}:{line}: Config.{section}.{key} 키 없음")
        # 별칭 참조: local cfg = Config.Section  →  cfg.Key
        if os.path.basename(name) != "Config.luau":
            aliases = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r"local (\w+)(?:: \w+)? = Config\.(\w+)\s*\n", src)]
            for pos, alias, section in aliases:
                if section not in schema:
                    continue
                # 같은 별칭이 다시 정의되기 전까지, 그리고 함수가 끝나기 전까지(들여쓰기 0의 end)만 본다
                nxt = [p for p, a, _ in aliases if a == alias and p > pos]
                end_fn = re.search(r"^end\b", src[pos:], re.M)
                stop = min(nxt[0] if nxt else len(src), pos + end_fn.start() if end_fn else len(src))
                for m in re.finditer(rf"(?<![\w.]){alias}\.(\w+)", src[pos:stop]):
                    if m.group(1) not in schema[section]:
                        line = src.count("\n", 0, pos + m.start()) + 1
                        problems.append(f"{name}:{line}: {alias}.{m.group(1)} → Config.{section}.{m.group(1)} 키 없음")

    # Enum 검사(선택)
    enum_refs = 0
    if types_path:
        types = open(types_path, encoding="utf-8").read()
        for name, raw in sorted(files.items()):
            src = strip_comments(raw)
            for m in re.finditer(r"\bEnum\.(\w+)\.(\w+)", src):
                enum_refs += 1
                block = re.search(rf"declare (?:extern type|class) Enum{m.group(1)}_INTERNAL[^\n]*\n(.*?)\nend", types, re.S)
                line = src.count("\n", 0, m.start()) + 1
                if not block:
                    problems.append(f"{name}:{line}: Enum.{m.group(1)} 없음")
                elif not re.search(rf"^\s*{m.group(2)}: ", block.group(1), re.M):
                    problems.append(f"{name}:{line}: Enum.{m.group(1)}.{m.group(2)} 없음")

    total_lines = sum(s.count("\n") + 1 for s in files.values())
    print(f"파일 {len(files)}개, {total_lines}줄 검사 / 모듈 API 참조 {api_refs}곳" + (f" / Enum 참조 {enum_refs}곳" if types_path else ""))
    for p in problems:
        print("  문제:", p)
    print("문제 0개" if not problems else f"문제 {len(problems)}개")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
