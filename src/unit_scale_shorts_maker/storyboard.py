"""Standalone ASS karaoke subtitle cue exporter and browser HTML/SVG storyboard preview builder."""

from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .renderer import load_grid


def _axis(grid: Dict[str, Any], key: str) -> Any:
    return grid["parameters"][key]["active"]


def _format_ass_timestamp(seconds: float, cfg: Dict[str, Any]) -> str:
    sec_per_hr = int(_axis(cfg, "seconds_per_hour"))
    sec_per_min = int(_axis(cfg, "seconds_per_minute"))
    cs_per_sec = int(_axis(cfg, "ass_centiseconds_per_second"))
    total_cs = max(0, int(round(seconds * float(cs_per_sec))))
    cs = total_cs % cs_per_sec
    total_sec = total_cs // cs_per_sec
    hrs = total_sec // sec_per_hr
    rem = total_sec % sec_per_hr
    mins = rem // sec_per_min
    secs = rem % sec_per_min
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", " ")


def _build_karaoke_line(text: str, duration_s: float, cfg: Dict[str, Any]) -> str:
    cs_per_sec = int(_axis(cfg, "ass_centiseconds_per_second"))
    total_cs = max(1, int(round(duration_s * float(cs_per_sec))))
    words = [w for w in _escape_ass_text(text).split(" ") if w]
    if not words:
        return ""
    base_cs = max(1, total_cs // len(words))
    remainder = max(0, total_cs - (base_cs * len(words)))
    segments: List[str] = []
    for idx, word in enumerate(words):
        word_cs = base_cs + (1 if idx < remainder else 0)
        suffix = " " if idx < len(words) - 1 else ""
        segments.append(f"{{\\kf{word_cs}}}{word}{suffix}")
    return "".join(segments)


def _compute_card_descriptors(episode: Dict[str, Any], cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = list(episode.get("items", []))
    if not items:
        raise ValueError("episode_items_empty")
    spc = float(_axis(cfg, "seconds_per_card"))
    unit_value = float(episode["unit_value"])
    unit_label = str(episode.get("unit_label", "units"))
    max_val = max((float(item.get("value", 0.0)) for item in items), default=1.0)
    if max_val <= 0.0:
        max_val = 1.0

    cards: List[Dict[str, Any]] = []
    for idx, item in enumerate(items):
        val = float(item["value"])
        label = str(item["label"])
        start_s = float(idx) * spc
        end_s = float(idx + 1) * spc
        ratio = max(0.0, min(1.0, val / max_val))
        units_count = int(round(val / unit_value)) if unit_value > 0.0 else 0
        spoken = str(item.get("caption") or f"{label}: {units_count:,} {unit_label}")
        cards.append(
            {
                "index": idx,
                "label": label,
                "value": val,
                "units_count": units_count,
                "unit_label": unit_label,
                "normalized_ratio": ratio,
                "start_s": start_s,
                "end_s": end_s,
                "duration_s": spc,
                "caption_text": spoken,
            }
        )
    return cards


def export_ass_karaoke_subtitles(
    episode: Dict[str, Any],
    output_ass: Optional[str | Path] = None,
    *,
    grid: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build standalone ASS karaoke subtitle cues timed to each unit-comparison card."""
    cfg = grid or load_grid()
    width = int(_axis(cfg, "width_px"))
    height = int(_axis(cfg, "height_px"))
    font_name = str(_axis(cfg, "ass_font_name"))
    font_px = int(_axis(cfg, "ass_font_px"))
    primary = str(_axis(cfg, "ass_primary_color"))
    secondary = str(_axis(cfg, "ass_secondary_color"))
    outline = str(_axis(cfg, "ass_outline_color"))
    margin_v = int(_axis(cfg, "ass_margin_v_px"))
    outline_px = int(_axis(cfg, "ass_outline_px"))
    shadow_px = int(_axis(cfg, "ass_shadow_px"))
    alignment = int(_axis(cfg, "ass_alignment"))

    header_title = _escape_ass_text(str(episode.get("header_title", "Unit Comparison")))
    cards = _compute_card_descriptors(episode, cfg)
    duration_s = cards[-1]["end_s"] if cards else 0.0

    lines = [
        "[Script Info]",
        f"Title: {header_title}",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        (
            f"Style: Karaoke,{font_name},{font_px},{primary},{secondary},{outline},{outline},"
            f"-1,0,0,0,100,100,0,0,1,{outline_px},{shadow_px},{alignment},40,40,{margin_v},1"
        ),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    cues: List[Dict[str, Any]] = []
    for card in cards:
        start_ts = _format_ass_timestamp(card["start_s"], cfg)
        end_ts = _format_ass_timestamp(card["end_s"], cfg)
        k_text = _build_karaoke_line(card["caption_text"], card["duration_s"], cfg)
        lines.append(f"Dialogue: 0,{start_ts},{end_ts},Karaoke,,0,0,0,,{k_text}")
        cues.append(
            {
                "index": card["index"],
                "start_ts": start_ts,
                "end_ts": end_ts,
                "caption_text": card["caption_text"],
                "karaoke_markup": k_text,
            }
        )

    ass_text = "\n".join(lines) + "\n"
    sha = hashlib.sha256(ass_text.encode("utf-8")).hexdigest()
    written_path = ""
    if output_ass is not None:
        dest = Path(output_ass)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(ass_text, encoding="utf-8")
        written_path = str(dest)

    return {
        "schema_id": "universal.vertical_short_ass_karaoke.v1",
        "approval_required_before_post": True,
        "cue_count": len(cues),
        "duration_s": duration_s,
        "sha256": sha,
        "output_ass": written_path,
        "cues": cues,
        "ass_text": ass_text,
    }


def _render_card_svg(
    card: Dict[str, Any],
    header_title: str,
    cfg: Dict[str, Any],
) -> str:
    w = int(_axis(cfg, "storyboard_card_width_px"))
    h = int(_axis(cfg, "storyboard_card_height_px"))
    bar_max = int(_axis(cfg, "storyboard_bar_max_px"))
    bg = str(_axis(cfg, "bg_hex"))
    hdr = str(_axis(cfg, "header_hex"))
    txt = str(_axis(cfg, "text_hex"))
    muted = str(_axis(cfg, "muted_hex"))
    accent = str(_axis(cfg, "accent_hex"))

    half_w = w // (1 + 1)
    bar_w = max(1, int(round(float(bar_max) * float(card["normalized_ratio"]))))
    bar_x = (w - bar_max) // (1 + 1)
    y_title = h // (1 + 1 + 1 + 1 + 1 + 1 + 1 + 1)
    y_count = h // (1 + 1 + 1)
    y_label = h // (1 + 1)
    y_bar = y_label + (y_title // (1 + 1))
    y_cap = h - y_title
    bar_h = max(1, y_title // (1 + 1 + 1 + 1))

    esc_title = html.escape(header_title)
    esc_label = html.escape(str(card["label"]))
    esc_count = html.escape(f"{card['units_count']:,} {card['unit_label']}")
    esc_cap = html.escape(str(card["caption_text"]))
    esc_time = html.escape(f"{card['start_s']:.1f}s - {card['end_s']:.1f}s")

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc_label}">'
        f'<rect width="{w}" height="{h}" rx="12" fill="{bg}" />'
        f'<text x="{half_w}" y="{y_title}" fill="{hdr}" font-family="sans-serif" font-size="14" '
        f'font-weight="700" text-anchor="middle">{esc_title}</text>'
        f'<text x="{half_w}" y="{y_count}" fill="{accent}" font-family="sans-serif" font-size="24" '
        f'font-weight="700" text-anchor="middle">{esc_count}</text>'
        f'<text x="{half_w}" y="{y_label}" fill="{txt}" font-family="sans-serif" font-size="18" '
        f'font-weight="700" text-anchor="middle">{esc_label}</text>'
        f'<rect x="{bar_x}" y="{y_bar}" width="{bar_max}" height="{bar_h}" rx="4" fill="{muted}" opacity="0.25" />'
        f'<rect x="{bar_x}" y="{y_bar}" width="{bar_w}" height="{bar_h}" rx="4" fill="{accent}" />'
        f'<text x="{half_w}" y="{y_cap}" fill="{muted}" font-family="sans-serif" font-size="12" '
        f'text-anchor="middle">{esc_cap} ({esc_time})</text>'
        f"</svg>"
    )


def export_html_svg_storyboard(
    episode: Dict[str, Any],
    output_dir: str | Path,
    *,
    grid: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Export zero-CDN browser HTML/SVG storyboard preview, ASS cues, and SHA-256 manifest."""
    cfg = grid or load_grid()
    out_base = Path(output_dir)
    out_base.mkdir(parents=True, exist_ok=True)
    indent = int(_axis(cfg, "json_indent_spaces"))
    header_title = str(episode.get("header_title", "Unit Comparison"))
    cards = _compute_card_descriptors(episode, cfg)

    ass_path = out_base / "subtitles.ass"
    ass_result = export_ass_karaoke_subtitles(episode, ass_path, grid=cfg)

    card_sections: List[str] = []
    manifest_cards: List[Dict[str, Any]] = []
    for card in cards:
        svg_markup = _render_card_svg(card, header_title, cfg)
        svg_sha = hashlib.sha256(svg_markup.encode("utf-8")).hexdigest()
        card_sections.append(
            f'<figure class="card">{svg_markup}'
            f"<figcaption>#{card['index'] + 1}: {html.escape(card['label'])} "
            f"({card['start_s']:.1f}s - {card['end_s']:.1f}s)</figcaption></figure>"
        )
        manifest_cards.append({**card, "svg_sha256": svg_sha})

    bg = str(_axis(cfg, "bg_hex"))
    txt = str(_axis(cfg, "text_hex"))
    accent = str(_axis(cfg, "accent_hex"))
    muted = str(_axis(cfg, "muted_hex"))

    html_doc = (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8" />\n'
        f"<title>{html.escape(header_title)} - Storyboard Preview</title>\n"
        "<style>"
        f"body{{margin:0;padding:24px;background:{bg};color:{txt};font-family:system-ui,sans-serif;}}"
        f"h1{{margin:0 0 8px 0;color:{accent};font-size:22px;}}"
        f".meta{{color:{muted};margin-bottom:20px;font-size:14px;}}"
        ".grid{display:flex;flex-wrap:wrap;gap:16px;}"
        f".card{{margin:0;padding:10px;border:1px solid {muted};border-radius:14px;}}"
        f"figcaption{{margin-top:8px;font-size:13px;color:{muted};text-align:center;}}"
        "</style>\n</head>\n<body>\n"
        f"<h1>{html.escape(header_title)}</h1>\n"
        f'<div class="meta">DRAFT PREVIEW (approval_required_before_post=true) | '
        f"Cards: {len(cards)} | Duration: {ass_result['duration_s']:.1f}s | "
        f"ASS cues: {ass_result['cue_count']}</div>\n"
        f'<div class="grid">{"".join(card_sections)}</div>\n'
        "</body>\n</html>\n"
    )
    html_path = out_base / "storyboard.html"
    html_path.write_text(html_doc, encoding="utf-8")
    html_sha = hashlib.sha256(html_doc.encode("utf-8")).hexdigest()

    manifest = {
        "schema_id": "universal.vertical_short_storyboard_manifest.v1",
        "approval_required_before_post": True,
        "header_title": header_title,
        "card_count": len(manifest_cards),
        "duration_s": ass_result["duration_s"],
        "html_path": str(html_path),
        "html_sha256": html_sha,
        "ass_path": str(ass_path),
        "ass_sha256": ass_result["sha256"],
        "cards": manifest_cards,
    }
    manifest_path = out_base / "storyboard_manifest.json"
    manifest_text = json.dumps(manifest, indent=indent, sort_keys=True) + "\n"
    manifest_path.write_text(manifest_text, encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    manifest["manifest_sha256"] = hashlib.sha256(manifest_text.encode("utf-8")).hexdigest()
    return manifest
