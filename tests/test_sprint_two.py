"""Run documented examples with bundled resources, including from installed wheels."""
from pathlib import Path
import unittest


class Walkthroughs(unittest.TestCase):
    def test_installed_journeys(self):
        for guide, heading in (("PILOT","Installed final-answer gate"),
                               ("PORTFOLIO_WALKTHROUGH","Inspect an installed trial"),
                               ("EVALUATION","Installed incremental release checks")):
            with self.subTest(guide=guide):
                text = Path("docs",guide+".md").read_text(encoding="utf8")
                snippet = text.split("## "+heading)[1].split("```python\n")[1].split("```")[0]
                exec(compile(snippet,guide,"exec"),{})
