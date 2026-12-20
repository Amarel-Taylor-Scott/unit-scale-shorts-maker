---
name: unit-scale-shorts-maker
description: Procedural 9:16 vertical unit-comparison Shorts renderer with animated unit counters, bouncing stick-figure silhouettes, and original synthesized copyright-free audio.
---

# unit-scale-shorts-maker

Render deterministic 9:16 vertical comparison Shorts from an episode JSON spec using `Pillow>=10.0` procedural frames and original synthesized audio, outputting JSON metadata carrying `approval_required_before_post: true`.

## Guardrails
- Use only procedural visuals and synthesized audio; never bundle or sample copyrighted clips or music.
- Always honor `approval_required_before_post: true` and obtain human review before publishing rendered videos.
- Override layout or rendering settings through `--grid` JSON rather than editing runtime defaults.
- Verify output JSON printed to stdout after each render before promoting the MP4 downstream.

## Workflow
1. Install editable (requires Python 3.10+ and `Pillow>=10.0`): `pip install -e .`.
2. Prepare an episode configuration JSON matching the renderer schema.
3. Render an MP4 and inspect the printed JSON result: `unit-scale-shorts-maker --episode-json episode.json --output-mp4 demo.mp4` (optional `--grid custom_grid.json`).
4. Verify the rendered asset carries `approval_required_before_post: true` before human review.
5. Run unit tests: `pytest -q` (executes `tests/test_shorts_maker.py`).
