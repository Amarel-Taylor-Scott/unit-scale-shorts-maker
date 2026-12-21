"""CLI entrypoint for procedural 9:16 vertical unit-comparison Shorts, ASS karaoke, and HTML/SVG storyboards."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

from .renderer import load_grid, render_episode_mp4
from .storyboard import export_ass_karaoke_subtitles, export_html_svg_storyboard


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render an original 9:16 unit-comparison Short MP4, ASS karaoke cues, or browser HTML/SVG storyboard."
    )
    parser.add_argument("--episode-json", required=True)
    parser.add_argument("--output-mp4", default=None)
    parser.add_argument("--output-ass", default=None)
    parser.add_argument("--storyboard-dir", default=None)
    parser.add_argument("--grid")
    args = parser.parse_args()

    if not args.output_mp4 and not args.output_ass and not args.storyboard_dir:
        raise SystemExit("Provide at least one of --output-mp4, --output-ass, or --storyboard-dir.")

    episode = json.loads(Path(args.episode_json).read_text(encoding="utf-8"))
    grid = load_grid(args.grid)
    results: Dict[str, Any] = {}
    if args.output_ass:
        ass_res = export_ass_karaoke_subtitles(episode, args.output_ass, grid=grid)
        ass_res.pop("ass_text", None)
        results["ass_karaoke"] = ass_res
    if args.storyboard_dir:
        results["storyboard"] = export_html_svg_storyboard(episode, args.storyboard_dir, grid=grid)
    if args.output_mp4:
        results["mp4"] = render_episode_mp4(episode, args.output_mp4, grid=grid)
    print(json.dumps(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
