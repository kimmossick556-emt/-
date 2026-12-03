#!/usr/bin/env python3
"""./textures 안의 모든 PNG가 완전한 흑백(R=G=B)인지 검사한다.

검사 항목
  1) 모든 픽셀에서 R == G == B  (채도 0)
  2) 텍스처(미리보기 제외)는 RGB가 전부 255(흰색) — 색은 엔진에서 Color로 입히기 때문
  3) 붓획 조각(head/body/tail)은 이어 붙였을 때 이음매 열이 일치
  4) 크기 1024x1024 이하, 플립북(이름에 flipbook)은 정사각형 + 4x4 칸 경계 알파 0
사용법:  python3 tools/verify_textures.py   (실패 시 종료 코드 1)
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")


def check(path):
    name = os.path.basename(path)
    img = Image.open(path)
    arr = np.asarray(img.convert("RGBA"))
    r, g, b, a = (arr[..., i].astype(np.int16) for i in range(4))
    problems = []
    non_gray = int(np.count_nonzero((r != g) | (g != b)))
    if non_gray:
        problems.append(f"R=G=B 아닌 픽셀 {non_gray}개")
    h, w = arr.shape[:2]
    is_preview = "preview" in name
    if not is_preview and (w > 1024 or h > 1024):
        problems.append(f"크기 초과 {w}x{h}")
    if not is_preview:
        if img.mode != "RGBA":
            problems.append(f"모드가 RGBA가 아님({img.mode})")
        not_white = int(np.count_nonzero((r != 255) | (g != 255) | (b != 255)))
        if not_white:
            problems.append(f"RGB가 흰색이 아닌 픽셀 {not_white}개")
        if int(a.max()) < 200:
            problems.append(f"알파 최대값이 너무 낮음({int(a.max())})")
        # 붓획 조각은 이어 붙이는 쪽 테두리(머리의 오른쪽, 꼬리의 왼쪽, 몸통의 양쪽)를 일부러 채워 둔다
        sides = [a[0, :], a[-1, :]]
        if "head" not in name and "body" not in name:
            sides.append(a[:, -1])
        if "tail" not in name and "body" not in name:
            sides.append(a[:, 0])
        border = np.concatenate(sides)
        if int(border.max()) > 0:
            problems.append(f"테두리 알파가 0이 아님(max {int(border.max())})")
    if "flipbook" in name:
        if w != h:
            problems.append("플립북이 정사각형이 아님")
        cell = w // 4
        seams = max(int(a[:, k * cell - 1:k * cell + 1].max()) for k in range(1, 4))
        seams = max(seams, max(int(a[k * cell - 1:k * cell + 1, :].max()) for k in range(1, 4)))
        if seams > 0:
            problems.append(f"플립북 칸 경계 알파가 0이 아님(max {seams})")
    coverage = float((a > 0).mean()) * 100.0
    return name, (w, h), img.mode, non_gray, coverage, problems


def main():
    files = sorted(f for f in os.listdir(TEX_DIR) if f.lower().endswith(".png"))
    if not files:
        print("텍스처가 없음:", TEX_DIR)
        return 1
    failed = 0
    print(f"{'file':40s} {'size':>10s} {'mode':>5s} {'non-gray px':>12s} {'alpha>0':>8s}  result")
    for f in files:
        name, (w, h), mode, non_gray, cov, problems = check(os.path.join(TEX_DIR, f))
        status = "OK" if not problems else "FAIL: " + "; ".join(problems)
        failed += bool(problems)
        print(f"{name:40s} {f'{w}x{h}':>10s} {mode:>5s} {non_gray:12d} {cov:7.1f}%  {status}")
    # 붓획 조각 이음매: 머리 오른쪽 끝 열 = 몸통 왼쪽 끝 열(주기상 이웃), 몸통 오른쪽 = 꼬리 왼쪽
    def col(fname, idx):
        return np.asarray(Image.open(os.path.join(TEX_DIR, fname)).convert("RGBA"))[:, idx, 3].astype(np.int16)
    for label, head, body, tail in [
        ("붓획", "02a_brush_stroke_head.png", "02b_brush_stroke_body.png", "02c_brush_stroke_tail.png"),
        ("흰 바탕", "07a_brush_white_head.png", "07b_brush_white_body.png", "07c_brush_white_tail.png"),
    ]:
        try:
            d1 = int(np.abs(col(head, -1) - col(body, 0)).mean())
            d2 = int(np.abs(col(body, -1) - col(tail, 0)).mean())
            d3 = int(np.abs(col(body, -1) - col(body, 0)).mean())
            ok = max(d1, d2, d3) <= 40
            failed += (not ok)
            print(f"{label} 이음매 평균 알파 차이(0~255): 머리→몸통 {d1}, 몸통→꼬리 {d2}, 몸통→몸통 {d3}  {'OK' if ok else 'FAIL'}")
        except FileNotFoundError:
            pass
    print(f"\n{len(files)}개 검사, 실패 {failed}개")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
