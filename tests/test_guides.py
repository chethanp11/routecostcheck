"""Keep the checkout's Markdown index, local links and Python examples usable."""
import re
import subprocess
import sys
import unittest
from decimal import Decimal
import json
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
GUIDES = sorted(ROOT.glob("*.md")) + sorted((ROOT / "docs").rglob("*.md"))
LINK = re.compile(r'\]\(([^\s)]+)\)')
PYTHON = re.compile(r"^```python\n(.*?)^```$", re.MULTILINE | re.DOTALL)


def headings(markdown):
    """Match simple ATX headings used by these guides, including repeated IDs."""
    used = set()
    for title in re.findall(r"^#{1,6} (.+)$", markdown, re.MULTILINE):
        base = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
        slug = base
        count = 0
        while slug in used:
            count += 1
            slug = f"{base}-{count}"
        used.add(slug)
    return used


class Documentation(unittest.TestCase):
    def test_readme_indexes_active_guides(self):
        links = {urlsplit(link).path for link in LINK.findall(README.read_text(encoding="utf8"))}
        for path in [*GUIDES, ROOT / "LICENSE"]:
            if path != README:
                self.assertIn(path.relative_to(ROOT).as_posix(), links)

    def test_flowcharts_have_visual_guide_links(self):
        guide = ROOT / "docs/VISUALS.md"
        index = guide.read_text(encoding="utf8")
        for page in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md")]:
            if page == guide:
                continue
            for section in re.split(r"^#{1,6} ", page.read_text(encoding="utf8"), flags=re.MULTILINE):
                if "```mermaid" in section:
                    title = section.splitlines()[0]
                    anchor = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                    self.assertIn(f"{page.name}#{anchor})", index)

    def test_local_links_and_sections(self):
        for path in GUIDES:
            source = path.read_text(encoding="utf8")
            self.assertEqual(source.count("```") % 2, 0, path)
            for link in LINK.findall(source):
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                with self.subTest(guide=path.name, link=link):
                    target = (path.parent / unquote(url.path)).resolve() if url.path else path
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), link)
                    if url.fragment and target.suffix == ".md":
                        self.assertIn(unquote(url.fragment), headings(target.read_text(encoding="utf8")))

    def test_local_documentation_and_names(self):
        from urllib.parse import urlsplit
        for path in [ROOT / "README.md", *ROOT.glob("docs/*.md")]:
            for link in re.findall(r"\[[^\]\n]*\]\(([^)\s]+)\)", path.read_text()):
                parsed = urlsplit(link)
                if parsed.scheme or not parsed.path:
                    continue
                self.assertTrue((path.parent / parsed.path).exists(), (path,link))
        for path in (ROOT / "README.md", ROOT / "pyproject.toml",
                     ROOT / "routing_decider/web/index.html", ROOT / "docs/HANDOFF.md"):
            self.assertIn("Optimized Routing",path.read_text())
            self.assertIn("Routing Decider",path.read_text())
        for path in (ROOT / "README.md",ROOT / "docs/WORKSPACE.md"):
            self.assertNotRegex(path.read_text(),r"Langflow|Open Deep Research|Princeton HAL")

    def test_documented_pair(self):
        workflow = (ROOT / ".github/workflows/tests.yml").read_text()
        pin, = re.findall(r"ref: ([0-9a-f]{40})", workflow)
        for guide in ("HANDOFF", "INTEGRATIONS"):
            text = (ROOT / ("docs/" + guide + ".md")).read_text()
            pins = re.findall(r"routing-optimizer(?:\.git@|/(?:tree|blob)/)([0-9a-f]{40})", text)
            self.assertEqual(set(pins), {pin})
        self.assertIn("routing-optimizer.git@" + pin, (ROOT / "docs/HANDOFF.md").read_text())

    def test_api_walkthrough(self):
        from tests.test_workspace import sample, assumptions
        plan = sample()
        code, = PYTHON.findall((ROOT / "docs/API.md").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            for name, content in (("plan.json", plan), ("costs.json", assumptions(plan))):
                path = Path(tmp, name)
                path.write_text(json.dumps(content), encoding="utf8")
                code = code.replace('"' + name + '"', repr(str(path)))
            exec(compile(code, "API.md", "exec"), {"print": lambda *_: None})

    def test_measured_example_math(self):
        text = (ROOT / "docs/HANDOFF.md").read_text()
        d = Decimal
        saving = (d("0.00284550") - d("0.00195090")) / 4
        self.assertIn(f"${saving.normalize():f}", text)
        monthly = saving * 1000000 - 2 * d("65.375")
        for hours in (8, 40):
            net = 12 * monthly - hours * d("65.375")
            self.assertIn(("+" if net > 0 else "−") + f"${abs(net):,.2f}", text)

    def test_primary_help(self):
        help_text = subprocess.check_output([sys.executable, "-m", "routing_decider", "--help"], text=True)
        for command in ("studio", "--nomination", "--inputs", "--ledger", "--output"):
            self.assertLess(help_text.index(command), help_text.index("Compatibility"))
