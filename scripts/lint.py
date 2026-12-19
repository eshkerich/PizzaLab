"""Fallback static linter used when Ruff is not installed in the runner."""

from __future__ import annotations

import ast
import compileall
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_DIRS = [ROOT / "app", ROOT / "tests", ROOT / "scripts"]
ERRORS: list[str] = []
WARNINGS: list[str] = []


def check_file(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as error:
        ERRORS.append(f"{path.relative_to(ROOT)}:{error.lineno}: syntax error: {error.msg}")
        return
    for number, line in enumerate(source.splitlines(), start=1):
        if line.rstrip("\r\n") != line.rstrip():
            ERRORS.append(f"{path.relative_to(ROOT)}:{number}: trailing whitespace")
        if len(line) > 160:
            WARNINGS.append(f"{path.relative_to(ROOT)}:{number}: long line ({len(line)} chars)")
        marker_one, marker_two = "TO" + "DO", "FIX" + "ME"
        if marker_one in line or marker_two in line:
            WARNINGS.append(f"{path.relative_to(ROOT)}:{number}: unresolved marker")
    imported: dict[str, int] = {}
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported[alias.asname or alias.name.split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name != "*":
                    imported[alias.asname or alias.name] = node.lineno
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used.add(node.id)
    for name, line_number in imported.items():
        if name not in used and name != "annotations":
            ERRORS.append(f"{path.relative_to(ROOT)}:{line_number}: unused import '{name}'")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            ERRORS.append(f"{path.relative_to(ROOT)}:{node.lineno}: dynamic {node.func.id}() is forbidden")
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            ERRORS.append(f"{path.relative_to(ROOT)}:{node.lineno}: bare except is forbidden")


def main() -> int:
    files = [path for folder in PYTHON_DIRS for path in folder.rglob("*.py") if "__pycache__" not in path.parts]
    for path in files:
        check_file(path)
    compiled = compileall.compile_dir(str(ROOT / "app"), quiet=1)
    if not compiled:
        ERRORS.append("compileall: app compilation failed")
    print(f"Static lint: {len(files)} Python files checked; compileall={'OK' if compiled else 'FAILED'}")
    for warning in WARNINGS:
        print("WARNING", warning)
    for error in ERRORS:
        print("ERROR", error)
    if ERRORS:
        print(f"FAILED: {len(ERRORS)} errors, {len(WARNINGS)} warnings")
        return 1
    print(f"PASSED: 0 errors, {len(WARNINGS)} non-blocking warnings")
    return 0


if __name__ == "__main__":
    sys.exit(main())
