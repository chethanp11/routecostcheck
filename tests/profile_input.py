import json
from pathlib import Path


def sample():
    """Unmarked unit inputs for exercising the owner profile interface in tests only."""
    raw = json.loads(Path("examples/config/assessment.json").read_text())
    return {k: v for k, v in raw.items() if k not in ("synthetic", "example_origin")}
