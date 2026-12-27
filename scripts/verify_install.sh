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
python3 -m pip wheel --no-deps --no-build-isolation routecostcheck-*.tar.gz -w .
python3 - <<'CHECK'
import email
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

out = Path.cwd()
archive, = out.glob("*.tar.gz")
licence = Path("source/LICENSE").read_bytes()
with tarfile.open(archive) as source:
    notice, = [p for p in source.getmembers() if p.name.endswith("/LICENSE")]
    assert source.extractfile(notice).read() == licence
wheel, = out.glob("routecostcheck*.whl")
with zipfile.ZipFile(wheel) as z:
    assert all(x.startswith(("routecostcheck/", "routecostcheck-")) for x in z.namelist())
    assert not any(x.endswith((".env",".pyc",".key")) for x in z.namelist())
    meta, = [n for n in z.namelist() if n.endswith("/METADATA")]
    m = email.message_from_bytes(z.read(meta))
    assert m["Name"] == "routecostcheck" and m["Version"] in wheel.name
    assert m["Requires-Python"] == ">=3.10"
    assert "Documentation, https://github.com/chethanp11/routecostcheck#guide-index" in m.get_all("Project-URL")
    assert m["License-Expression"] == "MIT"
    assert m.get_all("License-File") == ["LICENSE"]
    assert z.read(str(PurePosixPath(meta).parent / "licenses" / "LICENSE")) == licence
    print(m["Version"], "Licence:", m["License-Expression"])
CHECK
cp -r source/tests source/examples source/docs .
python3 -m venv standalone
standalone/bin/python -m pip install routecostcheck-*.whl
standalone/bin/python -m pip check
standalone/bin/routecostcheck --example-profile > profile.json
standalone/bin/routecostcheck --decision --profile profile.json --json --output decision.json
standalone/bin/routecostcheck --example-records > records.json
standalone/bin/routecostcheck --records records.json --json > evidence.json
standalone/bin/python - <<'PY'
from importlib.util import find_spec
from pathlib import Path
import json
import subprocess
import routecostcheck as rc
assert find_spec("routepathopt") is None
assert "site-packages" in rc.__file__
assert rc.decision_report("profile.json") == json.load(open("decision.json"))
assert rc.assess_records("records.json") == json.load(open("evidence.json"))
for name, expected in [("default","C"),("analyst","A"),("medium-half-price","B"),
                       ("three-releases","B"),("quality-failure","B")]:
    cmd = ["standalone/bin/routecostcheck","--decision","--scenario",name,"--json"]
    record = json.loads(subprocess.check_output(cmd))
    assert record == rc.decision_report(scenario=name) and record["winner"]==expected
print("Standalone CLI and Python passed")
PY
standalone/bin/python -m unittest -q tests.test_billing tests.test_entrypoints tests.test_templates \
  tests.test_isolation tests.test_records tests.test_batches tests.test_paired tests.test_trial \
  tests.test_impact tests.test_payments tests.test_sprint_two tests.test_finance \
  tests.test_investment tests.test_report tests.test_journey \
  tests.test_handoff.Exchange.test_pinned_return tests.test_handoff.Exchange.test_unmapped_and_unknown_effort
if [[ -n "${1:-}" ]]; then
  companion=$1
  tree=$(git -C "$companion" rev-parse HEAD^{tree})
  test "$tree" = 911378ac9ac15758ceb47a19a6552cfbee21a255 || { echo 'Wrong companion tree'; exit 1; }
  mkdir companion
  git -C "$companion" archive HEAD | tar -x -C companion
  python3 -m pip wheel --no-deps --no-build-isolation ./companion -w .
  python3 -m venv paired
  paired/bin/python -m pip install routepathopt-*.whl
  paired/bin/python -c 'from importlib.util import find_spec; assert find_spec("routecostcheck") is None'
  paired/bin/routepathopt example card_portfolio card.json
  paired/bin/routepathopt simulate --config card.json > simulation.json
  paired/bin/python -m pip install routecostcheck-*.whl
  paired/bin/python -m pip check
  paired/bin/python -m unittest -v tests.test_handoff.Exchange.test_real_companion tests.test_journey
  paired/bin/python companion/scripts/check_bridge.py
  paired/bin/python companion/scripts/check_lifecycle.py >/dev/null
  echo "Pinned independent and joint installations passed"
fi
