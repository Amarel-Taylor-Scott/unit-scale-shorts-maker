import ast
from pathlib import Path
from unit_scale_shorts_maker import load_grid

ALLOWED_NUMBERS = {0, 1, -1, 0.0, 1.0}


def test_grid_loads_vertical_aspect():
    grid = load_grid()
    w = grid["parameters"]["width_px"]["active"]
    h = grid["parameters"]["height_px"]["active"]
    assert h > w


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
