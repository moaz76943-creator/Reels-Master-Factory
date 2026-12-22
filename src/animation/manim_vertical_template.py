#!/usr/bin/env python3
"""Manim Community template for a vertical (1080x1920) curiosity reel scene.

HONEST STATUS: Manim was NOT installed in the environment where this file
was written, so this template is syntax-checked (py_compile) and written
against the documented Manim Community API, but NOT render-tested locally.
Treat the first render on a machine with Manim as the real test; fix any
API drift here, in the template, not per-reel.

Design notes baked in from pipeline rules:
  * 1080x1920 at 30 fps (config below);
  * continuous real motion in every beat — nothing sits static;
  * a visual change roughly every 2.5 s (three beats in ~8 s here);
  * diagrammatic shapes only: no people, faces, animals or sharp tools;
  * text is a placeholder — Arabic shaping in Manim needs a proper
    text path (e.g. Pango via Text with an Arabic font) and must be
    verified visually before any real use.

Render (on a machine with manim installed):
    manim render -qm manim_vertical_template.py VerticalCuriosityScene
Then verify the output with src/quality/video_probe.py,
src/quality/freeze_detect.py and src/quality/critic_scene_check.py.
"""
from __future__ import annotations

try:
    from manim import (  # noqa: F401
        DOWN, UP, Circle, Create, Dot, FadeIn, FadeOut, Scene, Text,
        Transform, VGroup, config,
    )
    MANIM_AVAILABLE = True
except ImportError:  # keep import safe for linting / --help without manim
    MANIM_AVAILABLE = False

if MANIM_AVAILABLE:
    config.pixel_width = 1080
    config.pixel_height = 1920
    config.frame_rate = 30
    # Manim frame units: keep the 9:16 ratio explicit.
    config.frame_width = 9.0
    config.frame_height = 16.0


if MANIM_AVAILABLE:

    class VerticalCuriosityScene(Scene):
        """Three beats: question hook -> mechanism -> payoff loop-back."""

        def construct(self) -> None:
            # Beat 1 (0-2.5 s): hook — a pulsing circle, never static.
            ring = Circle(radius=1.6, color="#FFCC33")
            dot = Dot(color="#33CCFF").scale(2.0)
            hook = VGroup(ring, dot).shift(UP * 2)
            self.play(Create(ring), FadeIn(dot), run_time=1.2)
            self.play(ring.animate.scale(1.25), dot.animate.scale(0.6),
                      run_time=1.3)

            # Beat 2 (2.5-5 s): mechanism — orbit shows the process.
            orbit_dot = Dot(color="#FFCC33").scale(1.6)
            orbit_dot.move_to(ring.point_at_angle(0))
            self.play(FadeIn(orbit_dot), run_time=0.4)
            self.play(orbit_dot.animate.move_to(ring.point_at_angle(3.14)),
                      ring.animate.rotate(3.14), run_time=2.1)

            # Beat 3 (5-8 s): payoff — shrink back to the opening state
            # so the reel loops seamlessly.
            self.play(Transform(ring, Circle(radius=1.6, color="#FFCC33")
                                .shift(UP * 2)),
                      FadeOut(orbit_dot), run_time=1.5)
            self.play(dot.animate.scale(1.0 / 0.6), run_time=1.0)
            # Placeholder caption position (lower third). Replace with the
            # verified Arabic text path before production use.
            caption = Text("caption placeholder", font_size=36).shift(DOWN * 5)
            self.play(FadeIn(caption), run_time=0.5)


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        description="Vertical 1080x1920 Manim scene template. Rendering is "
                    "done by the manim CLI; this entry point only reports "
                    "whether manim is available.")
    ap.parse_args(argv)
    if not MANIM_AVAILABLE:
        print("manim is not installed in this environment; template is "
              "syntax-checked only, NOT render-tested. Install Manim "
              "Community, then: manim render -qm "
              "manim_vertical_template.py VerticalCuriosityScene")
        return 2
    print("Render with: manim render -qm manim_vertical_template.py "
          "VerticalCuriosityScene")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
