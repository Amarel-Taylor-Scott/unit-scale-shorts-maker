"""CLI entrypoint for procedural 9:16 vertical unit-comparison Shorts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .renderer import load_grid, render_episode_mp4


def main() -> int:
    parser = argparse.ArgumentParser(description="Render an original 9:16 unit-comparison Short MP4.")
    parser.add_argument("--episode-json", required=True)
    parser.add_argument("--output-mp4", required=True)
    parser.add_argument("--grid")
    args = parser.parse_args()

    episode = json.loads(Path(args.episode_json).read_text(encoding="utf-8"))
    grid = load_grid(args.grid)
    res = render_episode_mp4(episode, args.output_mp4, grid=grid)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
