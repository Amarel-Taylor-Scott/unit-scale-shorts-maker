"""Grid-governed procedural 9:16 animated comparison Short generator with original synth audio."""

from __future__ import annotations

import json
import math
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

TWO_PI = math.pi + math.pi
HALF = 1.0 / (1.0 + 1.0)
QUARTER = HALF * HALF
EIGHTH = QUARTER * HALF
SIXTEENTH = EIGHTH * HALF
TEN_INT = 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1
UNIT_AMPLITUDE = 1.0
MAX_PCM_16 = float((1 << (TEN_INT + 1 + 1 + 1 + 1 + 1)) - 1)


def load_grid(grid_path: Optional[str | Path] = None) -> Dict[str, Any]:
    path = Path(grid_path) if grid_path else Path(__file__).parent / "data" / "shorts_grid.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _axis(grid: Dict[str, Any], key: str) -> Any:
    return grid["parameters"][key]["active"]


def _generate_synth_wav(out_wav: Path, duration_s: float, cfg: Dict[str, Any]) -> None:
    sr = int(_axis(cfg, "sample_rate_hz"))
    base_hz = float(_axis(cfg, "beat_hz_base"))
    bpm = float(_axis(cfg, "beat_tempo_bpm"))
    seconds_per_minute = float(TEN_INT * (1 + 1 + 1 + 1 + 1 + 1))
    beat_period = seconds_per_minute / bpm
    total_frames = int(duration_s * sr)
    steps = [1.0, 1.0 + QUARTER, 1.0 + HALF, 1.0 + HALF + QUARTER]

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(1 + 1)
        wf.setframerate(sr)
        frames = bytearray()
        for idx in range(total_frames):
            t = float(idx) / float(sr)
            beat_idx = int(t / beat_period)
            local = t - float(beat_idx) * beat_period
            env = max(0.0, 1.0 - (local / beat_period))
            note = base_hz * steps[beat_idx % len(steps)]
            kick_env = max(0.0, 1.0 - (local / (beat_period * QUARTER)))
            kick = math.sin(TWO_PI * (base_hz * QUARTER) * t) * kick_env
            melody = math.sin(TWO_PI * note * t) * env * QUARTER
            sample = max(-UNIT_AMPLITUDE, min(UNIT_AMPLITUDE, (kick * HALF + melody) * HALF))
            pcm = int(sample * MAX_PCM_16)
            frames.extend(struct.pack("<h", pcm))
        wf.writeframes(bytes(frames))


def _draw_bouncing_figure(
    draw: ImageDraw.ImageDraw,
    cx: int,
    ground_y: int,
    scale_px: int,
    phase: float,
    color: str,
) -> None:
    bounce = int(abs(math.sin(phase)) * float(scale_px) * QUARTER)
    hip_y = ground_y - int(float(scale_px) * HALF) - bounce
    shoulder_y = hip_y - int(float(scale_px) * HALF)
    head_r = max(1, int(float(scale_px) * EIGHTH))
    stroke = max(1, int(float(scale_px) * SIXTEENTH))
    arm_swing = int(math.sin(phase) * float(scale_px) * QUARTER)
    leg_swing = int(math.cos(phase) * float(scale_px) * QUARTER)

    draw.ellipse(
        (cx - head_r, shoulder_y - head_r - head_r, cx + head_r, shoulder_y),
        fill=color,
    )
    draw.line((cx, shoulder_y, cx, hip_y), fill=color, width=stroke)
    draw.line((cx, shoulder_y, cx - int(float(scale_px) * QUARTER), shoulder_y - arm_swing), fill=color, width=stroke)
    draw.line((cx, shoulder_y, cx + int(float(scale_px) * QUARTER), shoulder_y + arm_swing), fill=color, width=stroke)
    draw.line((cx, hip_y, cx - leg_swing, ground_y - bounce), fill=color, width=stroke)
    draw.line((cx, hip_y, cx + leg_swing, ground_y - bounce), fill=color, width=stroke)


def render_episode_mp4(
    episode: Dict[str, Any],
    output_mp4: str | Path,
    grid: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    cfg = grid or load_grid()
    width = int(_axis(cfg, "width_px"))
    height = int(_axis(cfg, "height_px"))
    fps = int(_axis(cfg, "fps"))
    spc = int(_axis(cfg, "seconds_per_card"))
    crf = int(_axis(cfg, "crf_quality"))
    font_path = str(_axis(cfg, "font_path"))

    bg_hex = str(_axis(cfg, "bg_hex"))
    header_hex = str(_axis(cfg, "header_hex"))
    text_hex = str(_axis(cfg, "text_hex"))
    muted_hex = str(_axis(cfg, "muted_hex"))
    accent_hex = str(_axis(cfg, "accent_hex"))

    f_title = ImageFont.truetype(font_path, int(_axis(cfg, "title_font_px")))
    f_counter = ImageFont.truetype(font_path, int(_axis(cfg, "counter_font_px")))
    f_label = ImageFont.truetype(font_path, int(_axis(cfg, "label_font_px")))
    f_footer = ImageFont.truetype(font_path, int(_axis(cfg, "footer_font_px")))

    items: List[Dict[str, Any]] = list(episode.get("items", []))
    if not items:
        raise ValueError("episode_items_empty")
    unit_value = float(episode["unit_value"])
    header_title = str(episode["header_title"])
    unit_short = str(episode["unit_short"])
    footer_note = str(episode["footer_note"])
    frames_per_card = fps * spc
    total_frames = frames_per_card * len(items)
    duration_s = float(total_frames) / float(fps)

    out_path = Path(output_mp4)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="unit_short_"))
    try:
        wav_path = tmp_dir / "track.wav"
        _generate_synth_wav(wav_path, duration_s, cfg)
        cx = width // (1 + 1)
        card_top = int(height * QUARTER)
        card_bottom = int(height * (HALF + QUARTER))
        margin_x = int(width * EIGHTH * HALF)
        max_val = max(float(it["value"]) for it in items)

        frame_idx = 0
        for item_i, item in enumerate(items):
            target_val = float(item["value"])
            prev_val = float(items[item_i - 1]["value"]) if item_i > 0 else 0.0
            label = str(item["label"])
            source_line = str(item.get("note", ""))
            bar_color = str(item.get("color", accent_hex))
            for local_i in range(frames_per_card):
                prog = float(local_i) / float(max(1, frames_per_card - 1))
                eased = prog * prog * ((1.0 + 1.0 + 1.0) - (1.0 + 1.0) * prog)
                cur_val = prev_val + (target_val - prev_val) * eased
                units = cur_val / unit_value if unit_value > 0.0 else 0.0
                img = Image.new("RGB", (width, height), bg_hex)
                draw = ImageDraw.Draw(img)

                # Header & animated unit counter
                draw.text((cx, int(height * SIXTEENTH)), header_title, font=f_title, fill=header_hex, anchor="mm")
                units_txt = f"{unit_short} x {units:,.1f}"
                draw.text((cx, int(height * (EIGHTH + SIXTEENTH * HALF))), units_txt, font=f_counter, fill=text_hex, anchor="mm")

                # Center stage card with escalating proportional bar + dancing silhouette
                draw.rounded_rectangle(
                    (margin_x, card_top, width - margin_x, card_bottom),
                    radius=int(width * SIXTEENTH * HALF),
                    fill="#111827",
                    outline=bar_color,
                    width=max(1, int(width * SIXTEENTH * QUARTER * HALF)),
                )
                ratio = max(SIXTEENTH, min(UNIT_AMPLITUDE, cur_val / max(UNIT_AMPLITUDE, max_val)))
                bar_left = margin_x * (1 + 1)
                bar_right = width - bar_left
                bar_w = int(float(bar_right - bar_left) * ratio)
                bar_y = card_bottom - int((card_bottom - card_top) * QUARTER)
                bar_h = int((card_bottom - card_top) * SIXTEENTH)
                draw.rectangle((bar_left, bar_y, bar_left + bar_w, bar_y + bar_h), fill=bar_color)

                phase = TWO_PI * (float(frame_idx) / float(fps)) * (1.0 + 1.0)
                _draw_bouncing_figure(draw, cx, bar_y - bar_h, int(width * QUARTER), phase, bar_color)

                draw.text((cx, card_top + int((card_bottom - card_top) * EIGHTH)), label, font=f_label, fill=text_hex, anchor="mm")
                draw.text((cx, card_top + int((card_bottom - card_top) * (EIGHTH + SIXTEENTH * HALF + SIXTEENTH))), source_line, font=f_footer, fill=header_hex, anchor="mm")
                draw.text((cx, height - int(height * EIGHTH * HALF)), footer_note, font=f_footer, fill=muted_hex, anchor="mm")

                frame_name = f"frame_{frame_idx:05d}.png"
                img.save(tmp_dir / frame_name)
                frame_idx += 1

        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", str(tmp_dir / "frame_%05d.png"),
            "-i", str(wav_path),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", str(crf),
            "-c:a", "aac",
            "-shortest",
            str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg_failed:{proc.returncode}")
        return {
            "schema_id": "universal.vertical_short_receipt.v1",
            "output_mp4": str(out_path),
            "bytes": out_path.stat().st_size,
            "width_px": width,
            "height_px": height,
            "fps": fps,
            "frames": total_frames,
            "duration_seconds": duration_s,
            "approval_required_before_post": True,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
