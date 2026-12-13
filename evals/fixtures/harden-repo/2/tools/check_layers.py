#!/usr/bin/env python3
"""Fails when anything under src/core imports from src/api."""
import ast
import pathlib
import sys

problems = []
for path in sorted(pathlib.Path("src/core").rglob("*.py")):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            continue
        for name in names:
            if name == "src.api" or name.startswith("src.api."):
                problems.append(f"{path}:{node.lineno}: core must not import {name}; pass what you need in as an argument")
if problems:
    sys.exit("\n".join(problems))
