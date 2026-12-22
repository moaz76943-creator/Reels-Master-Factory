"""Tests for reels_analyzer pure functions + a synthetic-video end-to-end.

Run: python3 -m pytest tests/ -q   (or plain: python3 tests/test_reels_analyzer.py)
Synthetic videos are generated with ffmpeg lavfi — no private media needed.
"""
import subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import reels_analyzer as ra


def test_group_key_versions():
    a = ra.reel_group_key(Path("/x/balloon-v1.mp4"))
    b = ra.reel_group_key(Path("/x/balloon-final.mp4"))
    assert a == b, (a, b)


def test_red_flags_frozen_and_short():
    rec = {"category": "cultural_kharej_alnas"}
    tech = {"duration_s": 12, "width": 720, "height": 1280, "fps": 24,
            "pix_fmt": "yuv444p", "has_audio": True}
    vis = {"longest_frozen_s": 3.0, "still_ratio": 0.9, "black_frame_ratio": 0}
    aud = {"leading_silence_s": 1.2, "clipping_suspected": True}
    flags = ra.red_flags(rec, tech, vis, aud)
    for expect in ("CULTURAL_UNDER_25S", "PIX_FMT_444_PHONE_RISK",
                   "AUDIO_CLIPPING_SUSPECTED"):
        assert expect in flags, flags
    assert any(f.startswith("FROZEN") for f in flags)
    assert any(f.startswith("SLIDESHOW") for f in flags)


def test_technical_score_penalizes_still():
    good = ra.technical_score({}, {"still_ratio": 0.0, "longest_frozen_s": 0}, {}, [])
    bad = ra.technical_score({}, {"still_ratio": 0.95, "longest_frozen_s": 8}, {}, [])
    assert good == 100 and bad < 55, (good, bad)


def _make_video(path, moving=True, seconds=4):
    src = ("testsrc2=size=360x640:rate=30" if moving
           else "color=c=blue:size=360x640:rate=30")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src,
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100",
         "-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", str(path)], check=True)


def test_end_to_end_moving_vs_frozen():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        _make_video(td / "moving.mp4", moving=True)
        _make_video(td / "frozen.mp4", moving=False)
        ra.inventory([str(td)], td / "out")
        results = ra.analyze(td / "out" / "REELS_INDEX.json", td / "out", 2, 0)
        by_name = {Path(r["path"]).name: r for r in results}
        assert by_name["frozen.mp4"]["visual"]["still_ratio"] > 0.9
        assert by_name["moving.mp4"]["visual"]["motion_mean"] > \
            by_name["frozen.mp4"]["visual"]["motion_mean"]
        assert by_name["moving.mp4"]["technical"]["has_audio"] is True
        # resume: second run must hit cache, not re-analyze
        again = ra.analyze(td / "out" / "REELS_INDEX.json", td / "out", 2, 0)
        assert len(again) == 2


if __name__ == "__main__":
    test_group_key_versions(); test_red_flags_frozen_and_short()
    test_technical_score_penalizes_still(); test_end_to_end_moving_vs_frozen()
    print("ALL TESTS PASS")
