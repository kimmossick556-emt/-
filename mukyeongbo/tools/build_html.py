#!/usr/bin/env python3
"""묵영보 결과물 전체(스크립트 10개, 텍스처 17장, 설치 가이드)를 HTML 한 파일로 묶는다.

사용법:  python3 tools/build_html.py
결과물:  묵영보_전체.html  (외부 파일·인터넷 연결 없이 열린다)
"""
import base64
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "묵영보_전체.html"

# (파일 경로, 에디터에서 만들 이름, 스크립트 종류, 에디터 위치, 한 줄 설명)
SCRIPTS = [
    ("ReplicatedStorage/MukYeongBo/Config.luau", "Config", "ModuleScript", "ReplicatedStorage > MukYeongBo", "모든 설정값. 자주 고치는 파일"),
    ("ReplicatedStorage/MukYeongBo/StepClock.luau", "StepClock", "ModuleScript", "ReplicatedStorage > MukYeongBo", "끊기는 연출용 공용 스텝 클록"),
    ("ReplicatedStorage/MukYeongBo/DashSolver.luau", "DashSolver", "ModuleScript", "ReplicatedStorage > MukYeongBo", "방향·도착점 계산(서버/클라 공용)"),
    ("ReplicatedStorage/MukYeongBo/Appearance.luau", "Appearance", "ModuleScript", "ReplicatedStorage > MukYeongBo", "캐릭터 숨김과 원래 모습 복원"),
    ("ReplicatedStorage/MukYeongBo/InkFx.luau", "InkFx", "ModuleScript", "ReplicatedStorage > MukYeongBo", "먹방울·붓획·바닥 자국 부품과 풀링"),
    ("ReplicatedStorage/MukYeongBo/Afterimage.luau", "Afterimage", "ModuleScript", "ReplicatedStorage > MukYeongBo", "포즈 스냅샷 잔상"),
    ("ReplicatedStorage/MukYeongBo/Pose.luau", "Pose", "ModuleScript", "ReplicatedStorage > MukYeongBo", "돌진 자세·결정 포즈(관절에 직접 건다)"),
    ("ReplicatedStorage/MukYeongBo/DashVFX.luau", "DashVFX", "ModuleScript", "ReplicatedStorage > MukYeongBo", "연출 전체 진행(타임라인)"),
    ("ServerScriptService/MukYeongBoServer.server.luau", "MukYeongBoServer", "Script", "ServerScriptService", "쿨다운 판정, 다른 플레이어에게 신호 전달"),
    ("StarterPlayerScripts/MukYeongBoClient.client.luau", "MukYeongBoClient", "LocalScript", "StarterPlayer > StarterPlayerScripts", "입력, 실제 이동, 이펙트 재생"),
]

# (파일 이름, Config.Textures 칸, 쓰이는 곳)
TEXTURES = [
    ("01_ink_splash_flipbook_4x4.png", "SplashFlipbook", "출발·도착 먹 튀김 (4x4, 16프레임)"),
    ("02_brush_stroke_full.png", "BrushFull", "붓획 한 장짜리 (아래 3장 대신 써도 됨)"),
    ("02a_brush_stroke_head.png", "BrushHead", "붓획 머리(起筆)"),
    ("02b_brush_stroke_body.png", "BrushBody", "붓획 몸통(가로로 이어 붙는 갈필)"),
    ("02c_brush_stroke_tail.png", "BrushTail", "붓획 꼬리 + 잔상 주변 보일링 획"),
    ("03a_ink_drop_a.png", "DropA", "먹방울"),
    ("03b_ink_drop_b.png", "DropB", "먹방울"),
    ("03c_ink_drop_c.png", "DropC", "먹방울"),
    ("04a_ground_splat_radial.png", "GroundRadial", "도착 바닥 자국"),
    ("04b_ground_splat_directional.png", "GroundDirectional", "출발 바닥 자국(뒤로 쏠린 튀김)"),
    ("04c_ground_brush_mark.png", "GroundBrushMark", "출발 바닥 붓 자국"),
    ("05_ink_smoke_flipbook_4x4.png", "SmokeFlipbook", "소멸 순간 먹 번짐 (4x4, 16프레임)"),
    ("06_glint_star.png", "Glint", "흰 반짝임 (흰색으로만 쓴다)"),
    ("07_brush_white_full.png", "BrushWhiteFull", "붓획 뒤 흰 바탕 한 장짜리 (02 와 짝)"),
    ("07a_brush_white_head.png", "BrushWhiteHead", "붓획 뒤 흰 바탕 머리 (02a 와 짝)"),
    ("07b_brush_white_body.png", "BrushWhiteBody", "붓획 뒤 흰 바탕 몸통 (02b 와 짝)"),
    ("07c_brush_white_tail.png", "BrushWhiteTail", "붓획 뒤 흰 바탕 꼬리 (02c 와 짝)"),
]
PREVIEW = "00_preview_sheet.png"


def data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def png_size(path: Path) -> str:
    raw = path.read_bytes()[16:24]
    return f"{int.from_bytes(raw[:4], 'big')}×{int.from_bytes(raw[4:], 'big')}"


# ---------------------------------------------------------------- 마크다운(가이드에 쓰인 문법만)
def inline(text: str) -> str:
    out = []
    for i, chunk in enumerate(text.split("`")):
        chunk = html.escape(chunk, quote=False)
        if i % 2 == 1:
            out.append(f"<code>{chunk}</code>")
        else:
            out.append(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", chunk))
    return "".join(out)


def slug(text: str) -> str:
    return "g-" + re.sub(r"[^0-9a-z가-힣]+", "-", text.lower()).strip("-")


def render_markdown(source: str) -> str:
    lines = source.split("\n")
    out: list[str] = []
    i = 0
    list_stack: list[str] = []  # 열려 있는 목록 태그

    def close_lists(depth: int = 0) -> None:
        while len(list_stack) > depth:
            out.append(f"</li></{list_stack.pop()}>")

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            close_lists()
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            out.append("<pre class=\"snippet\"><code>" + html.escape("\n".join(block), quote=False) + "</code></pre>")
            continue

        item = re.match(r"^(\s*)(- \[[ x]\] |- |\d+\. )(.*)$", line)
        if item:
            depth = len(item.group(1)) // 2 + 1
            marker = item.group(2)
            tag = "ol" if marker[0].isdigit() else "ul"
            body = inline(item.group(3))
            if marker.startswith("- ["):
                body = f"<label class=\"check\"><input type=\"checkbox\"><span>{body}</span></label>"
            if len(list_stack) >= depth:
                close_lists(depth)
                out.append("</li><li>" + body)
            else:
                while len(list_stack) < depth:
                    list_stack.append(tag)
                    cls = " class=\"checks\"" if marker.startswith("- [") else ""
                    out.append(f"<{tag}{cls}><li>" + (body if len(list_stack) == depth else ""))
            i += 1
            continue

        # 목록 항목에 딸린 들여쓴 줄
        if list_stack and line.startswith("  ") and stripped:
            out.append("<br>" + inline(stripped))
            i += 1
            continue

        close_lists()

        if not stripped:
            i += 1
            continue
        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue
        heading = re.match(r"^(#{1,4}) (.*)$", stripped)
        if heading:
            level = len(heading.group(1)) + 1  # 문서 제목이 따로 있으므로 한 단계 내린다
            text = heading.group(2)
            out.append(f"<h{level} id=\"{slug(text)}\">{inline(text)}</h{level}>")
            i += 1
            continue
        if stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body_rows = rows[0], rows[2:]
            out.append("<div class=\"table-wrap\"><table><thead><tr>")
            out.extend(f"<th>{inline(cell)}</th>" for cell in head)
            out.append("</tr></thead><tbody>")
            for row in body_rows:
                out.append("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>")
            out.append("</tbody></table></div>")
            continue

        paragraph = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", "|", "```", "- ", "---")) or re.match(r"^\d+\. ", nxt):
                break
            paragraph.append(nxt)
            i += 1
        out.append("<p>" + "<br>".join(inline(p) for p in paragraph) + "</p>")

    close_lists()
    return "\n".join(out)


# ---------------------------------------------------------------- 조립
def build() -> None:
    scripts = []
    for rel, name, kind, place, note in SCRIPTS:
        text = (ROOT / rel).read_text(encoding="utf-8")
        scripts.append({
            "file": rel.split("/")[-1],
            "path": rel,
            "name": name,
            "kind": kind,
            "place": place,
            "note": note,
            "lines": text.count("\n") + 1,
            "code": text,
        })

    script_cards = []
    for index, s in enumerate(scripts):
        kind_class = {"ModuleScript": "module", "Script": "server", "LocalScript": "client"}[s["kind"]]
        script_cards.append(f"""
<details class="file" id="file-{index}">
  <summary>
    <span class="file-name">{html.escape(s["name"])}</span>
    <span class="tag {kind_class}">{s["kind"]}</span>
    <span class="file-meta">{html.escape(s["place"])} · {s["lines"]}줄</span>
    <span class="file-note">{html.escape(s["note"])}</span>
  </summary>
  <div class="file-actions">
    <button type="button" class="primary" data-copy="{index}">코드 복사</button>
    <button type="button" data-save="{index}">{html.escape(s["file"])} 내려받기</button>
    <button type="button" data-select="{index}">전체 선택</button>
    <span class="status" role="status" aria-live="polite"></span>
  </div>
  <pre class="code" tabindex="0"><code data-code="{index}"></code></pre>
</details>""")

    texture_cards = []
    for file, slot, use in TEXTURES:
        path = ROOT / "textures" / file
        texture_cards.append(f"""
<figure class="texture">
  <div class="swatch"><img loading="lazy" src="{data_uri(path)}" alt="{html.escape(use)}"></div>
  <figcaption>
    <code>{file}</code>
    <span>{png_size(path)} · <code>Config.Textures.{slot}</code></span>
    <span class="muted">{html.escape(use)}</span>
    <a class="button" download="{file}" href="{data_uri(path)}">내려받기</a>
  </figcaption>
</figure>""")

    guide_source = (ROOT / "설치가이드.md").read_text(encoding="utf-8")
    # 문서 제목 줄은 이 페이지의 섹션 제목과 겹치므로 뺀다
    guide_source = re.sub(r"\A# .*\n", "", guide_source)
    guide_html = render_markdown(guide_source)
    payload = json.dumps([{"file": s["file"], "code": s["code"]} for s in scripts], ensure_ascii=False).replace("</", "<\\/")
    preview_uri = data_uri(ROOT / "textures" / PREVIEW)

    page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>묵영보(墨影步) 대쉬 VFX — 전체 묶음</title>
<style>
:root {{
  --paper: #f3f1ec;
  --paper-2: #e9e6df;
  --paper-3: #dcd8cf;
  --ink: #141414;
  --ink-2: #3a3a3a;
  --ink-3: #6b6b6b;
  --line: #c9c5bb;
  --code-bg: #171717;
  --code-fg: #e8e6e1;
  --mono: ui-monospace, "SF Mono", "Cascadia Mono", Consolas, "D2Coding", monospace;
  --sans: system-ui, -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", sans-serif;
  --serif: var(--sans); /* 기기마다 한글 명조가 달라 글자가 섞여 보이므로 제목도 같은 글꼴을 쓴다 */
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; scroll-padding-top: 4.5rem; }}
body {{ margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.65 var(--sans); -webkit-text-size-adjust: 100%; }}
a {{ color: inherit; }}
code {{ font-family: var(--mono); font-size: 0.88em; background: var(--paper-3); padding: 0.08em 0.35em; border-radius: 3px; word-break: break-word; }}

header.top {{ background: var(--ink); color: var(--paper); padding: 2.75rem 0 2.25rem; }}
header.top .inner {{ padding: 0 1.25rem; }}
header.top .inner, main, nav.toc .inner {{ max-width: 68rem; margin: 0 auto; }}
header.top h1 {{ font: 700 clamp(1.9rem, 5vw, 3rem)/1.15 var(--serif); margin: 0 0 0.6rem; letter-spacing: -0.01em; }}
header.top h1 span {{ font-weight: 400; opacity: 0.6; }}
header.top p {{ margin: 0; max-width: 46rem; color: #cfccc5; }}

nav.toc {{ position: sticky; top: 0; z-index: 5; background: var(--paper); border-bottom: 1px solid var(--line); }}
nav.toc .inner {{ display: flex; gap: 0.25rem; overflow-x: auto; padding: 0.5rem 1.25rem; }}
nav.toc a {{ flex: none; text-decoration: none; padding: 0.4rem 0.8rem; border-radius: 4px; font-weight: 600; font-size: 0.95rem; }}
nav.toc a:first-child {{ margin-left: -0.8rem; }}
nav.toc a:hover {{ background: var(--paper-3); }}

main {{ padding: 0 1.25rem 5rem; }}
section {{ padding-top: 2.75rem; }}
h2 {{ font: 700 1.6rem/1.3 var(--serif); margin: 0 0 0.4rem; padding-bottom: 0.5rem; border-bottom: 3px solid var(--ink); }}
h3 {{ font-size: 1.2rem; margin: 2.2rem 0 0.6rem; }}
h4, h5 {{ font-size: 1.02rem; margin: 1.6rem 0 0.5rem; }}
.lead {{ color: var(--ink-2); margin: 0.6rem 0 1.25rem; max-width: 50rem; }}
.muted {{ color: var(--ink-3); }}
hr {{ border: 0; border-top: 1px solid var(--line); margin: 2rem 0; }}

.notice {{ border: 2px solid var(--ink); padding: 1rem 1.15rem; margin: 1.5rem 0 0; background: #fff; }}
.notice strong {{ display: block; margin-bottom: 0.25rem; }}

ol.steps {{ list-style: none; counter-reset: step; padding: 0; margin: 1.25rem 0 0; display: grid; gap: 0.75rem; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); }}
ol.steps li {{ counter-increment: step; background: var(--paper-2); padding: 1rem 1.1rem; border-top: 3px solid var(--ink); }}
ol.steps li::before {{ content: counter(step); display: block; font: 700 1.5rem/1 var(--serif); margin-bottom: 0.4rem; }}

button, a.button {{ font: 600 0.9rem/1 var(--sans); padding: 0.6rem 0.9rem; border: 1.5px solid var(--ink); background: transparent; color: var(--ink); border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }}
button:hover, a.button:hover {{ background: var(--paper-3); }}
button.primary {{ background: var(--ink); color: var(--paper); }}
button.primary:hover {{ background: var(--ink-2); }}
button:focus-visible, a:focus-visible, summary:focus-visible, pre:focus-visible {{ outline: 3px solid var(--ink); outline-offset: 2px; }}
button[aria-pressed="true"] {{ background: var(--ink); color: var(--paper); }}

details.file {{ border: 1px solid var(--line); background: #fbfaf7; margin-top: 0.6rem; }}
details.file[open] {{ border-color: var(--ink); }}
details.file summary {{ cursor: pointer; padding: 0.85rem 1rem; display: grid; grid-template-columns: auto auto 1fr; gap: 0.2rem 0.7rem; align-items: center; list-style: none; }}
details.file summary::-webkit-details-marker {{ display: none; }}
details.file summary::before {{ content: "+"; grid-row: 1 / span 2; font: 700 1.3rem/1 var(--mono); width: 1.2rem; }}
details.file[open] summary::before {{ content: "−"; }}
details.file summary {{ grid-template-columns: 1.2rem auto auto 1fr; }}
.file-name {{ font: 700 1.05rem var(--mono); }}
.file-meta {{ color: var(--ink-3); font-size: 0.88rem; text-align: right; }}
.file-note {{ grid-column: 2 / -1; color: var(--ink-2); font-size: 0.92rem; }}
.tag {{ font: 700 0.72rem/1 var(--sans); padding: 0.3rem 0.5rem; border: 1.5px solid var(--ink); border-radius: 3px; white-space: nowrap; }}
.tag.server {{ background: var(--ink); color: var(--paper); }}
.tag.client {{ background: var(--paper-3); }}
.file-actions {{ display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; padding: 0.75rem 1rem; border-top: 1px solid var(--line); }}
.status {{ font-size: 0.9rem; font-weight: 600; }}
pre {{ margin: 0; }}
pre.code {{ background: var(--code-bg); color: var(--code-fg); padding: 1rem; overflow: auto; max-height: 32rem; font: 0.8rem/1.55 var(--mono); tab-size: 4; -moz-tab-size: 4; }}
pre.code code, pre.snippet code {{ background: none; padding: 0; font-size: inherit; word-break: normal; white-space: pre; }}
pre.snippet {{ background: var(--code-bg); color: var(--code-fg); padding: 0.9rem 1rem; overflow-x: auto; font: 0.82rem/1.55 var(--mono); margin: 0.75rem 0; }}

.toolbar {{ display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; margin: 1rem 0; }}
.textures {{ display: grid; gap: 0.9rem; grid-template-columns: repeat(auto-fill, minmax(14.5rem, 1fr)); }}
figure.texture {{ margin: 0; border: 1px solid var(--line); background: #fbfaf7; display: flex; flex-direction: column; }}
.swatch {{ background: #808080; aspect-ratio: 1; display: grid; place-items: center; padding: 0.6rem; }}
.swatch img {{ max-width: 100%; max-height: 100%; display: block; }}
.textures.as-ink .swatch img {{ filter: brightness(0); }}
figcaption {{ padding: 0.75rem 0.85rem 0.9rem; display: flex; flex-direction: column; gap: 0.3rem; font-size: 0.88rem; flex: 1; }}
figcaption a.button {{ margin-top: auto; align-self: flex-start; }}
.preview {{ display: block; width: 100%; height: auto; border: 1px solid var(--line); margin-top: 1rem; }}

.guide ul, .guide ol {{ padding-left: 1.35rem; }}
.guide li {{ margin: 0.3rem 0; }}
.guide ul.checks {{ list-style: none; padding-left: 0; }}
label.check {{ display: flex; gap: 0.6rem; align-items: flex-start; cursor: pointer; }}
label.check input {{ width: 1.1rem; height: 1.1rem; margin-top: 0.3rem; accent-color: var(--ink); flex: none; }}
label.check input:checked + span {{ color: var(--ink-3); text-decoration: line-through; }}
.table-wrap {{ overflow-x: auto; margin: 0.9rem 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 0.92rem; }}
th, td {{ border: 1px solid var(--line); padding: 0.5rem 0.65rem; text-align: left; vertical-align: top; }}
th {{ background: var(--ink); color: var(--paper); border-color: var(--ink); white-space: nowrap; }}
tbody tr:nth-child(even) {{ background: var(--paper-2); }}

footer {{ border-top: 1px solid var(--line); padding: 1.5rem 1.25rem 3rem; color: var(--ink-3); font-size: 0.88rem; text-align: center; }}

@media (max-width: 40rem) {{
  details.file summary {{ grid-template-columns: 1.2rem auto 1fr; }}
  .file-meta {{ grid-column: 2 / -1; text-align: left; }}
  pre.code {{ max-height: 24rem; }}
}}
@media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
</style>
</head>
<body>
<header class="top">
  <div class="inner">
    <h1>묵영보 <span>墨影步</span></h1>
    <p>무협 흑백 먹 스타일 대쉬 VFX. 스크립트 10개, 텍스처 17장(+미리보기 1장), 설치 가이드를 이 파일 하나에 담았다. 인터넷 연결 없이 열린다.</p>
  </div>
</header>

<nav class="toc" aria-label="목차">
  <div class="inner">
    <a href="#start">시작</a>
    <a href="#scripts">스크립트</a>
    <a href="#textures">텍스처</a>
    <a href="#guide">설치 가이드</a>
  </div>
</nav>

<main>
<section id="start">
  <h2>시작</h2>
  <ol class="steps">
    <li><strong>폴더 만들기</strong><br>ReplicatedStorage 안에 <code>MukYeongBo</code> 폴더를 만든다.</li>
    <li><strong>스크립트 10개 붙여넣기</strong><br>아래 목록에서 종류와 위치를 보고 같은 이름으로 만든 뒤 코드를 복사해 넣는다.</li>
    <li><strong>텍스처 올리기</strong><br>17장을 내려받아 직접 업로드하고, 받은 ID를 <code>Config.Textures</code> 칸에 넣는다. 비워 둬도 기본 도형으로 동작한다.</li>
    <li><strong>테스트</strong><br>설치 가이드 끝의 체크리스트를 따라 혼자, 그리고 2명 이상으로 확인한다.</li>
  </ol>
  <div class="notice">
    <strong>아직 에디터에서 실행해 본 적이 없는 코드다.</strong>
    문법·모듈 간 참조·Enum 이름은 정적 검사로 확인했고 텍스처는 R=G=B 검사를 통과했지만, 실제 화면은 확인하지 못했다. 처음 넣으면 체크리스트부터 돌려 보고, 붓획 방향(<code>Stroke.FlipTexture</code>)과 바닥 자국 방향(<code>Ground.YawOffset</code>)을 먼저 본다.
  </div>
</section>

<section id="scripts">
  <h2>스크립트</h2>
  <p class="lead">줄을 누르면 코드가 펼쳐진다. 에디터에서 만드는 <strong>이름이 정확해야</strong> 한다(모듈끼리 이름으로 서로를 찾는다). 확장자는 이름에 넣지 않는다.</p>
  <div class="toolbar">
    <button type="button" id="toggle-all" aria-pressed="false">전부 펼치기</button>
  </div>
  {"".join(script_cards)}
</section>

<section id="textures">
  <h2>텍스처</h2>
  <p class="lead">전부 '흰색 + 알파'로 만들었다. 게임 안에서는 색을 입혀 검정으로도, 흰색으로도 쓴다. 붓획은 한 장짜리(<code>02</code>)만 넣어도 되고, 머리·몸통·꼬리 3장(<code>02a/b/c</code>)을 넣으면 그쪽을 쓴다.</p>
  <div class="toolbar" role="group" aria-label="미리보기 색">
    <button type="button" data-tint="ink" aria-pressed="true">검정으로 보기</button>
    <button type="button" data-tint="paper" aria-pressed="false">흰색으로 보기</button>
  </div>
  <div class="textures as-ink" id="texture-grid">
    {"".join(texture_cards)}
  </div>
  <h3>미리보기 시트</h3>
  <p class="muted">회색 배경 위에 검정 버전과 흰색 버전을 나란히 놓은 것. 업로드할 필요는 없다.</p>
  <img class="preview" loading="lazy" src="{preview_uri}" alt="전체 텍스처를 회색 배경에 검정과 흰색으로 나란히 놓은 미리보기 시트">
  <p><a class="button" download="{PREVIEW}" href="{preview_uri}">미리보기 시트 내려받기</a></p>
</section>

<section id="guide" class="guide">
  <h2>설치 가이드</h2>
  {guide_html}
</section>
</main>

<footer>묵영보(墨影步) 대쉬 VFX · 파일 하나로 묶은 묶음</footer>

<script id="payload" type="application/json">{payload}</script>
<script>
(function () {{
  var files = JSON.parse(document.getElementById("payload").textContent);
  var filled = {{}};

  function fill(index) {{
    if (filled[index]) return;
    document.querySelector('[data-code="' + index + '"]').textContent = files[index].code;
    filled[index] = true;
  }}

  function say(button, message) {{
    var status = button.parentNode.querySelector(".status");
    status.textContent = message;
    clearTimeout(status._timer);
    status._timer = setTimeout(function () {{ status.textContent = ""; }}, 4000);
  }}

  function selectCode(index) {{
    fill(index);
    var node = document.querySelector('[data-code="' + index + '"]');
    var range = document.createRange();
    range.selectNodeContents(node);
    var selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }}

  function legacyCopy(text) {{
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "0";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try {{ ok = document.execCommand("copy"); }} catch (error) {{ ok = false; }}
    document.body.removeChild(area);
    return ok;
  }}

  function copy(button, index) {{
    var text = files[index].code;
    function done() {{ say(button, "복사했다"); }}
    function fallback() {{
      if (legacyCopy(text)) {{ done(); return; }}
      selectCode(index);
      say(button, "자동 복사가 막혀 있다. 코드를 전체 선택해 뒀으니 직접 복사하면 된다");
    }}
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(done, fallback);
    }} else {{
      fallback();
    }}
  }}

  function save(button, index) {{
    try {{
      var blob = new Blob([files[index].code], {{ type: "text/plain;charset=utf-8" }});
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = files[index].file;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      setTimeout(function () {{ URL.revokeObjectURL(url); }}, 2000);
      say(button, "내려받기를 시작했다");
    }} catch (error) {{
      say(button, "내려받기가 막혀 있다. 코드 복사를 쓰면 된다");
    }}
  }}

  document.querySelectorAll("details.file").forEach(function (details, index) {{
    details.addEventListener("toggle", function () {{ if (details.open) fill(index); }});
  }});

  document.addEventListener("click", function (event) {{
    var button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.copy !== undefined) copy(button, Number(button.dataset.copy));
    else if (button.dataset.save !== undefined) save(button, Number(button.dataset.save));
    else if (button.dataset.select !== undefined) {{ selectCode(Number(button.dataset.select)); say(button, "전체 선택했다"); }}
    else if (button.dataset.tint) {{
      var ink = button.dataset.tint === "ink";
      document.getElementById("texture-grid").classList.toggle("as-ink", ink);
      document.querySelectorAll("[data-tint]").forEach(function (other) {{
        other.setAttribute("aria-pressed", String(other === button));
      }});
    }} else if (button.id === "toggle-all") {{
      var open = button.getAttribute("aria-pressed") !== "true";
      document.querySelectorAll("details.file").forEach(function (details) {{ details.open = open; }});
      button.setAttribute("aria-pressed", String(open));
      button.textContent = open ? "전부 접기" : "전부 펼치기";
    }}
  }});
}})();
</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"{OUT.name}: {OUT.stat().st_size / 1024 / 1024:.2f} MB, 스크립트 {len(scripts)}개, 텍스처 {len(TEXTURES) + 1}장")


if __name__ == "__main__":
    build()
