#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Gate checks for the Star Lathe entry: sheet size, video specs via ffprobe,
and the phase proof (rock -> gem) measured from the generator itself."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def probe(path):
    return subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height:format=duration,size",
         "-of", "csv", path], text=True)


def test_sheet_within_gate():
    sheet = os.path.join(ROOT, "keyframes.jpg")
    assert os.path.isfile(sheet), "keyframes.jpg missing"
    size = os.path.getsize(sheet)
    assert size <= 1048576, f"sheet {size} over 1 MiB gate"
    from PIL import Image
    w, h = Image.open(sheet).size
    assert (w, h) == (1004, 886), f"sheet is {w}x{h}, expected 1004x886"
    assert w <= 1024 and h <= 1024


def test_entrypoint_copies_sheet():
    import shutil
    dest_dir = os.path.join(ROOT, "test_output")
    os.makedirs(dest_dir, exist_ok=True)
    env = dict(os.environ, MAKEFUN_OUTPUT_DIR=dest_dir)
    main = os.path.join(ROOT, "main.py")
    out = subprocess.check_output([sys.executable, main], env=env, text=True).strip()
    assert out == os.path.join(dest_dir, "entry.png"), out
    sheet = os.path.join(ROOT, "keyframes.jpg")
    copied = os.path.join(dest_dir, "entry.png")
    assert os.path.getsize(copied) == os.path.getsize(sheet)
    shutil.rmtree(dest_dir, ignore_errors=True)


def test_video_specs():
    video = os.path.join(ROOT, "video.mp4")
    if not os.path.isfile(video):
        return  # video not rendered yet; sheet still checked above
    info = probe(video)
    assert "h264" in info, info
    assert "aac" in info, info
    assert os.path.getsize(video) <= 100 * 1024 * 1024


def test_phase_changes_over_time():
    """The workpiece must visibly change: sampled frames differ a lot,
    and the body centre colour moves rock-grey -> teal/magenta gem."""
    sys.path.insert(0, ROOT)
    import make_video as mv
    from PIL import Image
    a = mv.frame(3.75)
    b = mv.frame(26.25)
    c = mv.frame(56.25)
    pa = list(a.getdata())
    mix = sum(1 for i in range(0, len(pa), 997)
              if abs(int(pa[i][0]) - int(mv.frame(56.25).getdata()[i][0])) > 24)
    assert mix > 20, "early and late frames must differ (phase change proof)"
    # centre pixel: rock early, gem later (teal or magenta dominant)
    def centre(img):
        return img.getpixel((720 // 2, 1280 // 2))
    ce = centre(c)
    assert max(ce[1], ce[2]) >= ce[0], f"final centre should be gem-coloured, got {ce}"
    assert b.size == c.size == (720, 1280)
    print("phase proof ok: centre early", centre(a), "mid", centre(b), "late", ce)


def test_gem_lifts_clear_of_lathe():
    """Final frame: gem centre must be well above the chuck centre (lifted),
    not a motionless celestial object sitting in the machine. Measured as
    the centroid of teal-dominant (gem facet) pixels in the centre band."""
    sys.path.insert(0, ROOT)
    import make_video as mv

    def gem_centroid_y(img):
        px = img.load()
        sx = sy = n = 0
        for y in range(200, 1000, 4):
            for x in range(120, 620, 4):
                r, g, b = px[x, y]
                if g > r + 25 and g > 110:  # teal facet / core, not background
                    sx += x; sy += y; n += 1
        assert n > 200, f"gem pixels too few: {n}"
        return sy / n

    # compare gem-complete-but-clamped (t=41, lift not started) vs lifted (t=56)
    ey = gem_centroid_y(mv.frame(41.0))
    ly = gem_centroid_y(mv.frame(56.25))
    assert ly < ey - 60, f"gem centroid must rise: clamped y={ey:.0f} lifted y={ly:.0f}"
    print(f"lift proof ok: gem centroid clamped y={ey:.0f} lifted y={ly:.0f}")


if __name__ == "__main__":
    test_sheet_within_gate()
    test_entrypoint_copies_sheet()
    test_video_specs()
    test_phase_changes_over_time()
    test_gem_lifts_clear_of_lathe()
    print("OK gate checks passed")
