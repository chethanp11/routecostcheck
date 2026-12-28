#!/usr/bin/env bash
# Offline once the build tools and optional pinned companion checkout are available.
set -euo pipefail
source_root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
unset PYTHONPATH
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONNOUSERSITE=1
mkdir "$work/source"
git -C "$source_root" archive HEAD | tar -x -C "$work/source"
cd "$work/source"
python3 -c "import setuptools.build_meta as b; b.build_sdist('..')" > "$work/build.log" 2>&1 || { tail -50 "$work/build.log"; exit 1; }
cd "$work"
python3 -m pip wheel --no-deps --no-build-isolation routing_decider-*.tar.gz -w .
python3 - <<'CHECK'
import email
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

out = Path.cwd()
archive, = out.glob("*.tar.gz")
licence = Path("source/LICENSE").read_bytes()
with tarfile.open(archive) as source:
    assert not any("/"+k+"/" in n for n in source.getnames() for k in ("teaching","tests","examples","config","demo","lab"))
    notice, = [p for p in source.getmembers() if p.name.endswith("/LICENSE")]
    assert source.extractfile(notice).read() == licence
wheel, = out.glob("routing_decider*.whl")
with zipfile.ZipFile(wheel) as z:
    assert not any(x.endswith((".json","/hal.py","/hal_scicode.py","/economics.py","/policy.py","/router.py")) for x in z.namelist())
    assert all("routing_decider/web/"+name in z.namelist() for name in ("app.js","style.css","index.html"))
    assert all(x.startswith(("routing_decider/", "routing_decider-")) for x in z.namelist())
    assert not any(x.endswith((".env",".pyc",".key")) for x in z.namelist())
    meta, = [n for n in z.namelist() if n.endswith("/METADATA")]
    m = email.message_from_bytes(z.read(meta))
    assert m["Name"] == "routing-decider" and m["Version"] in wheel.name
    assert m["Requires-Python"] == ">=3.10"
    assert "Documentation, https://github.com/chethanp11/routing-decider#guide-index" in m.get_all("Project-URL")
    assert m["License-Expression"] == "MIT"
    assert m.get_all("License-File") == ["LICENSE"]
    assert z.read(str(PurePosixPath(meta).parent / "licenses" / "LICENSE")) == licence
    print(m["Version"], "Licence:", m["License-Expression"])
CHECK
cp -r source/tests source/docs .
python3 -m venv standalone
standalone/bin/python -m pip install routing_decider-*.whl
standalone/bin/python -m pip check
standalone/bin/routing-decider --blank-profile > profile.json
standalone/bin/routing-decider --profile profile.json --json > decision.json
if standalone/bin/routing-decider --scenario default 2>/dev/null; then exit 1; fi
standalone/bin/python -c 'import importlib.util,json; assert not importlib.util.find_spec("routing_optimizer"); assert not json.load(open("decision.json"))["winner"]'
standalone/bin/python -m unittest -q tests.test_workspace tests.test_p0 tests.test_intake tests.test_evidence_import tests.test_templates tests.test_handoff tests.test_owner_paths tests.test_entry tests.test_receipt_audit tests.test_scenarios
if [[ -n "${1:-}" ]]; then
  expected=$(awk '/ref: [0-9a-f]+/ {print $2}' source/.github/workflows/tests.yml)
  test "$(git -C "$1" rev-parse HEAD)" = "$expected" || { echo "Expected Optimizer revision $expected"; exit 1; }
  mkdir companion
  git -C "$1" archive HEAD | tar -x -C companion
  cmp source/routing_decider/_contract.py companion/src/routing_optimizer/nomination.py
  python3 -m pip wheel --no-deps --no-build-isolation ./companion -w .
  python3 -m venv paired
  paired/bin/python -m pip install routing_optimizer-*.whl
  paired/bin/python -c 'from importlib.util import find_spec; assert find_spec("routing_decider") is None'
  python3 companion/scripts/independence.py paired/bin/python standalone/bin/python
  PYTHONPATH="$work/companion/tests" paired/bin/python -c 'from owner_app import run;import json;print(json.dumps(run()))' > recorded.json
  paired/bin/routing-optimizer nominate --config recorded.json --output nomination.json
  standalone/bin/routing-decider --nomination nomination.json --json > assessment.json
  PYTHONPATH="$work/companion/tests" paired/bin/python -c 'from owner_app import run;import json;print(json.dumps(run(paths=True)))' > paths.json
  paired/bin/routing-optimizer nominate --config paths.json --output dynamic.json
  standalone/bin/routing-decider --nomination dynamic.json --json > dynamic-result.json
  PYTHONPATH="$work/companion/tests" paired/bin/python -c 'from entry_app import capture;import json;print(json.dumps(capture()))' > entry.json
  paired/bin/routing-optimizer nominate --config entry.json --output entry-packet.json
  standalone/bin/routing-decider --nomination entry-packet.json --json > entry-review.json
  PYTHONPATH="$work/companion/tests" paired/bin/python -c 'from test_handoff_audit import priced;import json;print(json.dumps(priced()))' > priced.json
  paired/bin/routing-optimizer nominate --config priced.json --output priced-packet.json
  standalone/bin/routing-decider --nomination priced-packet.json --output audit.json --json
  paired/bin/python -m pip install routing_decider-*.whl
  paired/bin/python -m pip check
  paired/bin/python -m unittest -v tests.test_entry tests.test_receipt_audit tests.test_workspace tests.test_p0 tests.test_intake tests.test_evidence_import
  paired/bin/python - <<'PY'
from tests.test_workspace import assumptions
from routing_decider import assess_plan
import json
packet=json.load(open("nomination.json"))
assert json.load(open("assessment.json")) == assess_plan(packet)
assert assess_plan(packet,assumptions(packet))["status"] == "gather evidence"
entry=json.load(open("entry-packet.json"))
assert entry["schema"] == "routing-nomination/3"
assert assess_plan(entry,assumptions(entry))["comparisons"]["current"]["net"] == 4800
PY
  standalone/bin/python - <<'CHECK'
import json
from routing_decider import assess_plan
from routing_decider.ledger import attempts
from tests.test_workspace import assumptions
p = json.load(open("dynamic.json"))
assert p["schema"] == "routing-nomination/2"
assert json.load(open("dynamic-result.json")) == assess_plan(p)
assert len(list(attempts(p))) == 78
assert assess_plan(p, assumptions(p))["status"] == "gather evidence"
p=json.load(open("entry-packet.json"))
assert json.load(open("entry-review.json")) == assess_plan(p)
r=assess_plan(p, assumptions(p))
assert r["policy"]["policy_id"] == p["result"]["entry"]["policy_id"]
assert r["incremental"]["versus_fixed"] == 4800
assert r["experiment"]["holdout"]["entry_count"] == 4
p=json.load(open("priced-packet.json"))
audit=json.load(open("audit.json"))
assert p["schema"] == "routing-nomination/4"
assert audit["result"]["plan_id"] == p["id"]
assert audit["handoff"] == p["result"]["handoff"]
assert audit["quality"] == p["result"]["validation"]
assert audit["result"]["experiment"] == p["result"]["experiment"]
CHECK
  echo "Pinned independent and joint installations passed"
fi
