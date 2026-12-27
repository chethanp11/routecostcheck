import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest
from xml.etree import ElementTree
from economics import SCENARIOS, compare_strategies
from lab.build import render
from lab.portfolio import generate


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = json.loads((ROOT/"tests/fixtures/economic_scenarios.json").read_text())


class ConsistencyTests(unittest.TestCase):
    def test_economics(self):
        self.assertEqual(set(FIXTURES),set(SCENARIOS))
        for k,x in SCENARIOS.items():
            result = compare_strategies(x)
            self.assertEqual([result["winner"]]+[round(row["first"]["monthly"],2)
                             for row in result["rows"].values()], FIXTURES[k], k)

    @unittest.skipUnless(shutil.which("node"), "Node 18+ required for JS parity")
    def test_node_ledger(self):
        program = """const {simulate}=require('./lab/economics.cjs');
const inputs=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(inputs.map(x=>simulate(x))))"""
        cases = [*SCENARIOS.values(),{"growth":12,"decline":30},{"mediumOutput":12},{"failed":100}]
        actual = json.loads(subprocess.check_output(["node","-e",program],cwd=ROOT,text=True,input=json.dumps(cases)))
        for x,result in zip(cases,actual):
            ref = compare_strategies(x)
            self.assertEqual(result["winner"],ref["winner"])
            # The JS teaching lab exposes the raw B/C scenario even when ineligible.
            raw = ref["comparison"]["diagnostics"]
            for key in ("threshold","payback"):
                self.assertEqual(result[key],raw[key],(key,x))
            for left, right in zip(result["curve"],raw["curve"]):
                self.assertAlmostEqual(left,right,places=6)
            for row in result["rows"]:
                self.assertAlmostEqual(row["total"],ref["rows"][row["id"]]["total"],places=6)

    def test_offline_build(self):
        self.assertEqual(render(),(ROOT/"lab/index.html").read_text())
        self.assertEqual(json.loads(json.dumps(generate())),json.loads((ROOT/"lab/traces.json").read_text()))

    def test_docs_and_diagrams(self):
        for file in (ROOT/"docs/diagrams").glob("*.svg"):
            ElementTree.parse(file)
        for path in [*ROOT.glob("*.md"),*ROOT.glob("docs/*.md"),ROOT/"lab/README.md",
                     ROOT/"index.html",ROOT/"lab/index.html",ROOT/"demo/template.html"]:
            links = re.findall(r'\]\(([^ )]+)\)|(?:href|src)="([^"]+)"',path.read_text())
            for md,html in links:
                ref = md or html
                if ref.startswith(("http:","https:","data:","#")):
                    continue
                target = path.parent/ref.split("#")[0]
                self.assertTrue(target.exists(),(path,ref))
                if "#" in ref and target.suffix == ".md":
                    headings = re.findall("^#+ (.*)$",target.read_text(),re.MULTILINE)
                    slugs = [re.sub(r"[^\w -]","",h.lower()).replace(" ","-") for h in headings]
                    self.assertIn(ref.split("#")[1],slugs)

    def test_guide_snippets(self):
        for filename in ["EVALUATION.md","INTEGRATION.md"]:
            body = (ROOT/"docs"/filename).read_text()
            snippet = body.split("```python\n")[1].split("```")[0]
            exec(compile(snippet,filename,"exec"),{})
