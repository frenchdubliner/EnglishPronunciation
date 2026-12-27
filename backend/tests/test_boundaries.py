"""Enforces the import rules in AGENTS.md."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
ML_PACKAGES = {
    "torch",
    "torchaudio",
    "transformers",
    "numpy",
    "soundfile",
    "scipy",
    "librosa",
    "phonemizer",
    "espeakng_loader",
}


def imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"{path}: use absolute imports"
            # Include names, so `from app.modules import srs` is seen as app.modules.srs.
            found |= {f"{node.module}.{alias.name}" for alias in node.names}
    return found


def within(name: str, *packages: str) -> bool:
    return any(name == p or name.startswith(p + ".") for p in packages)


FILES = sorted(p for p in APP.rglob("*.py") if "tests" not in p.relative_to(APP).parts)


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(APP)))
def test_import_rules(path: Path) -> None:
    parts = path.relative_to(APP).parts
    names = imports(path)
    app_names = {n for n in names if within(n, "app")}
    module = parts[1] if parts[0] == "modules" and len(parts) > 2 else None

    if module != "grading":
        assert not {n for n in names if n.split(".")[0] in ML_PACKAGES}, "ML belongs in grading"

    if parts[0] == "contracts":
        allowed = ("app.contracts",)
    elif parts[0] == "core":
        allowed = ("app.contracts", "app.core")
    elif module == "grading":
        allowed = ("app.contracts", "app.core.config", "app.modules.grading")
        assert not {n for n in names if within(n, "sqlalchemy", "fastapi")}
    elif module:
        allowed = ("app.contracts", "app.core", "app.wiring", f"app.modules.{module}")
    else:
        return  # main.py, models.py and wiring.py assemble everything

    illegal = {n for n in app_names if not within(n, *allowed)}
    assert not illegal, f"{path.relative_to(APP)} may not import {illegal}"
