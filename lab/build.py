"""Bundle the calculator and verified Python replays for offline use."""
from pathlib import Path

ROOT = Path(__file__).parent


def render():
    def read(filename):
        return (ROOT / filename).read_text(encoding="utf-8")
    return (read("view.html").replace("/*ENGINE*/", read("economics.cjs"))
            .replace("/*DATA*/", read("traces.json").replace("<", r"\u003c")))


if __name__ == "__main__":
    (ROOT / "index.html").write_text(render(), encoding="utf-8")
