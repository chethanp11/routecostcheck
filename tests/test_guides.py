"""Keep the guide index and the worked decision aligned with the checkout."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class GuideTests(unittest.TestCase):
    def test_index_and_visual_guide(self):
        readme = (ROOT / "README.md").read_text(encoding="utf8")
        index = set(re.findall(r"\]\(([^# )]+)", readme))
        for path in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), ROOT / "lab/README.md", ROOT / "LICENSE"]:
            if path != ROOT / "README.md":
                self.assertIn(path.relative_to(ROOT).as_posix(), index)
        visuals = (ROOT / "docs/VISUALS.md").read_text(encoding="utf8")
        for path in ROOT.glob("docs/diagrams/*.svg"):
            self.assertIn(f"(diagrams/{path.name})", visuals)

    def test_flowcharts_have_visual_guide_links(self):
        guide = ROOT / "docs/VISUALS.md"
        index = guide.read_text(encoding="utf8")
        for page in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("lab/*.md")]:
            if page == guide:
                continue
            for section in re.split(r"^#{1,6} ", page.read_text(encoding="utf8"), flags=re.MULTILINE):
                if "```mermaid" in section:
                    title = section.splitlines()[0]
                    anchor = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                    self.assertIn(f"{page.name}#{anchor})", index)

    def test_quick_start_and_recovery_chart(self):
        with tempfile.TemporaryDirectory() as directory:
            sample = Path(directory) / "sample.json"
            raw = subprocess.check_output([sys.executable, "-m", "routing_decider", "--example-profile"], cwd=ROOT)
            sample.write_bytes(raw)
            for guide in ("README.md", "docs/VISUALS.md"):
                text = (ROOT / guide).read_text(encoding="utf8")
                code = text.split("```python\n", 1)[1].split("```", 1)[0]
                exec(compile(code.replace('"sample.json"', repr(str(sample))), guide, "exec"), {})
