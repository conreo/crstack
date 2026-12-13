import json
from pathlib import Path

_PATH = Path(__file__).resolve().parents[2] / "config" / "limits.json"


def load():
    return json.loads(_PATH.read_text())
