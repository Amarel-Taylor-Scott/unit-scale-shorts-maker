import ast
import json
import subprocess
import sys
from pathlib import Path
from unit_scale_shorts_maker import (
    export_ass_karaoke_subtitles,
    export_html_svg_storyboard,
    load_grid,
)

ALLOWED_NUMBERS = {0, 1, -1, 0.0, 1.0}


def test_grid_loads_vertical_aspect():
    grid = load_grid()
    w = grid["parameters"]["width_px"]["active"]
    h = grid["parameters"]["height_px"]["active"]
    assert h > w


def test_ass_karaoke_and_html_svg_storyboard_export(tmp_path):
    episode = {
        "header_title": "Storage Scale Comparison",
        "unit_value": 100.0,
        "unit_label": "blocks",
        "items": [
            {"label": "Cluster A", "value": 500, "caption": "Cluster A holds five blocks"},
            {"label": "Cluster B", "value": 2500, "caption": "Cluster B holds twenty five blocks"},
        ],
    }

    ass_out = tmp_path / "cues.ass"
    ass_res = export_ass_karaoke_subtitles(episode, ass_out)
    assert ass_res["approval_required_before_post"] is True
    assert ass_res["cue_count"] == 2
    assert ass_out.is_file()
    ass_text = ass_out.read_text(encoding="utf-8")
    assert "[V4+ Styles]" in ass_text
    assert "{\\kf" in ass_text
    assert "Dialogue: 0,0:00:00.00,0:00:03.00,Karaoke" in ass_text

    sb_dir = tmp_path / "storyboard"
    sb_res = export_html_svg_storyboard(episode, sb_dir)
    assert sb_res["approval_required_before_post"] is True
    assert sb_res["card_count"] == 2
    assert (sb_dir / "storyboard.html").is_file()
    assert (sb_dir / "storyboard_manifest.json").is_file()
    assert (sb_dir / "subtitles.ass").is_file()
    html_text = (sb_dir / "storyboard.html").read_text(encoding="utf-8")
    assert "<svg" in html_text
    assert "Cluster B" in html_text
    assert "approval_required_before_post=true" in html_text

    # CLI dry-preview roundtrip without invoking ffmpeg
    ep_file = tmp_path / "ep.json"
    ep_file.write_text(json.dumps(episode), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "unit_scale_shorts_maker.cli",
            "--episode-json",
            str(ep_file),
            "--output-ass",
            str(tmp_path / "cli.ass"),
            "--storyboard-dir",
            str(tmp_path / "cli_sb"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    cli_out = json.loads(proc.stdout)
    assert cli_out["ass_karaoke"]["cue_count"] == 2
    assert cli_out["storyboard"]["card_count"] == 2


def test_zero_hardcoded_numeric_literals_ast_gate():
    src_dir = Path(__file__).parent.parent / "src" / "unit_scale_shorts_maker"
    offenders = []
    for py_file in src_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if node.value not in ALLOWED_NUMBERS:
                    offenders.append(f"{py_file.name}:{node.lineno}:{node.value}")
    assert not offenders, f"Hardcoded numeric literals found: {offenders}"
