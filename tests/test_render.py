"""Tests for the Pillow side of petforge.render and the camera conventions (no Blender)."""
import numpy as np
import pytest
from PIL import Image, ImageDraw

from petforge import render


def _disc(size=200, r=60, centre=None, bg=(108, 111, 118), fg=(230, 230, 240)):
    im = Image.new("RGB", (size, size), bg)
    c = (size // 2, size // 2) if centre is None else centre
    ImageDraw.Draw(im).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=fg)
    return im


def test_camera_presets_follow_the_creature_convention():
    # the creature faces -Y, its left is +X, Z is up
    assert set(render.ORTHO_VIEWS) <= set(render.CAMERA_PRESETS)
    for name in ("hero_34", "back_34", "front_34_r"):
        assert not render.CAMERA_PRESETS[name].ortho
    axes = {k: render._camera_axes(v) for k, v in render.CAMERA_PRESETS.items()}
    right, up, back = axes["front"]
    assert np.allclose(right, (1, 0, 0)) and np.allclose(up, (0, 0, 1)) and np.allclose(back, (0, -1, 0))
    right, up, _ = axes["left"]           # camera on +X: head (-Y) on image left
    assert np.allclose(right, (0, 1, 0)) and np.allclose(up, (0, 0, 1))
    right, up, _ = axes["right"]          # head on image right
    assert np.allclose(right, (0, -1, 0))
    right, up, _ = axes["back"]
    assert np.allclose(right, (-1, 0, 0))
    right, up, _ = axes["top"]            # image up = +Y, head toward image bottom
    assert np.allclose(right, (1, 0, 0)) and np.allclose(up, (0, 1, 0))
    right, up, _ = axes["bottom"]         # image up = -Y, head toward image top
    assert np.allclose(right, (1, 0, 0)) and np.allclose(up, (0, -1, 0))
    right, up, back = axes["hero_34"]     # front-left camera: head on image left, tail right
    assert back[0] > 0 and back[1] < 0 and back[2] > 0
    assert right @ np.array([0, -1.0, 0]) < 0 and right @ np.array([0, 1.0, 0]) > 0
    right, _, back = axes["back_34"]      # behind-right camera: head on image right
    assert back[0] < 0 and back[1] > 0 and right @ np.array([0, -1.0, 0]) > 0
    for r_, u_, b_ in axes.values():
        m = np.stack([r_, u_, b_], axis=1)
        assert np.allclose(m.T @ m, np.eye(3), atol=1e-12) and np.linalg.det(m) == pytest.approx(1.0)
    custom = render.camera_preset("c", 90.0, 0.0, ortho=True)
    assert np.allclose(custom.direction, (1, 0, 0), atol=1e-12)
    with pytest.raises(ValueError, match="unknown camera preset"):
        render._resolve_view("sideways")


def test_orthographic_framing_and_projection():
    pts = np.array([[x, y, z] for x in (-0.1, 0.1) for y in (-0.2, 0.2) for z in (0.0, 0.3)])
    fr = render._frame(render.CAMERA_PRESETS["left"], pts, (400, 200), margin=0.0, ortho_scale=None, center=None)
    assert fr.ortho_scale == pytest.approx(0.6)            # height 0.3 on the short side of a 2:1 frame
    px, py, depth = fr.project(pts, (400, 200))
    assert py.min() == pytest.approx(0.0) and py.max() == pytest.approx(200.0)
    assert px.min() == pytest.approx(200 - 0.2 / 0.6 * 400) and np.all(depth > 0)
    head = fr.project(np.array([[0.0, -0.2, 0.15]]), (400, 200))[0][0]
    tail = fr.project(np.array([[0.0, 0.2, 0.15]]), (400, 200))[0][0]
    assert head < tail                                      # head (-Y) on image left
    per = render._frame(render.CAMERA_PRESETS["hero_34"], pts, (300, 300), margin=0.05, ortho_scale=None, center=None)
    px, py, depth = per.project(pts, (300, 300))
    assert px.min() >= 0 and px.max() <= 300 and py.min() >= 0 and py.max() <= 300 and np.all(depth > 0)
    assert max(px.max() - px.min(), py.max() - py.min()) > 0.75 * 300    # fills the frame


def test_contact_sheet(tmp_path):
    paths = []
    for i in range(5):
        p = tmp_path / f"im{i}.png"
        _disc(100 + 20 * i).save(p)
        paths.append((f"view {i}", p))
    out = render.contact_sheet(paths, tmp_path / "sheets" / "sheet.png", columns=3, cell=120, title="t")
    im = Image.open(out)
    assert im.size == (8 + 3 * 128, 44 + 8 + 2 * (120 + 30 + 8))
    with pytest.raises(ValueError):
        render.contact_sheet([], tmp_path / "x.png")


def test_subject_mask_keeps_largest_blob():
    im = _disc()
    ImageDraw.Draw(im).text((5, 185), "label", fill=(255, 255, 255))      # stray caption
    mask = render.subject_mask(im)
    assert render.mask_bbox(mask) == (40, 40, 161, 161)
    assert mask.sum() == pytest.approx(np.pi * 60 ** 2, rel=0.02)
    both = render.subject_mask(im, keep="all")
    assert both.sum() > mask.sum()
    rgba = Image.new("RGBA", (50, 50), (0, 0, 0, 0))
    ImageDraw.Draw(rgba).rectangle([10, 20, 29, 39], fill=(255, 255, 255, 255))
    assert render.mask_bbox(render.subject_mask(rgba)) == (10, 20, 30, 40)
    white = _disc(bg=(255, 255, 255), fg=(170, 190, 240))
    assert render.subject_mask(white).sum() == pytest.approx(np.pi * 60 ** 2, rel=0.02)
    with pytest.raises(ValueError):
        render.mask_bbox(np.zeros((4, 4), bool))


def test_mask_iou_alignment():
    big = np.asarray(_disc(400, 150).convert("L")) > 200
    small = np.asarray(_disc(200, 40, centre=(60, 130)).convert("L")) > 200
    assert render.mask_iou(big, big) == pytest.approx(1.0)
    assert render.mask_iou(big, small) > 0.97                 # same shape, different size and place
    square = np.zeros((200, 200), bool)
    square[50:150, 50:150] = True
    assert 0.7 < render.mask_iou(big, square) < 0.82          # disc vs square: pi/4
    wide = np.zeros((200, 400), bool)
    wide[50:150, 50:350] = True
    assert render.mask_iou(square, wide) == pytest.approx(1 / 3, abs=0.02)      # proportions penalised
    assert render.mask_iou(square, wide, align="stretch") > 0.97
    assert 0.3 < render.mask_iou(square, wide, align="fit") < 0.6
    overlay = render.silhouette_overlay(big, square)                  # disc inside the square
    colors = {c for _, c in overlay.getcolors()}
    assert overlay.size[1] == 512 and colors == {(235, 235, 235), (60, 130, 240)}   # agree / missing
    colors = {c for _, c in render.silhouette_overlay(square, big).getcolors()}
    assert colors == {(235, 235, 235), (240, 140, 40)}                               # agree / too much
    with pytest.raises(ValueError):
        render.mask_iou(big, square, align="nope")


def test_comparison_sheet(tmp_path):
    ours = tmp_path / "blockout_front_clay.png"
    _disc(300, 100).save(ours)
    mask = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(mask).ellipse([50, 50, 250, 250], fill=(255, 255, 255, 255))
    mask.save(tmp_path / "blockout_front_mask.png")          # picked up automatically
    ref_sheet = Image.new("RGB", (600, 400), (108, 111, 118))
    ImageDraw.Draw(ref_sheet).ellipse([350, 100, 550, 300], fill=(200, 215, 250))
    ImageDraw.Draw(ref_sheet).rectangle([20, 20, 120, 380], fill=(250, 250, 250))    # another panel
    ref = tmp_path / "ref.png"
    ref_sheet.save(ref)
    res = render.comparison_sheet(
        [("front", ours, (ref, (300, 50, 600, 350))), ("front again", ours, (ref, (300, 50, 600, 350)), tmp_path / "blockout_front_mask.png")],
        tmp_path / "out" / "cmp.png", height=200, title="cmp",
    )
    assert set(res["iou"]) == {"front", "front again"}
    assert res["iou"]["front"] > 0.95 and res["iou"]["front again"] == pytest.approx(res["iou"]["front"])
    im = Image.open(res["path"])
    assert im.width > 3 * 200 and im.height > 2 * 200
    plain = render.comparison_sheet([("v", ours, ref)], tmp_path / "plain.png", overlay=False)
    assert plain["iou"] == {}
    assert render.load_mask(tmp_path / "blockout_front_mask.png").sum() == pytest.approx(np.pi * 100 ** 2, rel=0.02)
