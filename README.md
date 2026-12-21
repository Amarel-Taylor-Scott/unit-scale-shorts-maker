# `unit-scale-shorts-maker`

MIT-licensed procedural `9:16` vertical comparison Shorts renderer with animated unit counters, bouncing stick-figure silhouettes, standalone ASS karaoke subtitle cue export (`export_ass_karaoke_subtitles`), zero-CDN browser HTML/SVG storyboard preview manifests (`export_html_svg_storyboard`), and 100% original synthesized audio (zero copyrighted clips/music). Every rendered asset carries `approval_required_before_post: true`.

```bash
pip install -e .
pytest -q
unit-scale-shorts-maker --episode-json episode.json --output-mp4 demo.mp4
unit-scale-shorts-maker --episode-json episode.json --output-ass demo.ass --storyboard-dir ./preview
```
