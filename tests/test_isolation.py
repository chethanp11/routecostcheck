"""Check both public Python paths in clean interpreters."""
import subprocess
import sys
import unittest


class Isolation(unittest.TestCase):
    def test_nomination_without_legacy_engines(self):
        code = """
import sys
import routing_decider as api
from routing_decider.studio import Workspace
from tests.test_workspace import sample
assert api.assess_plan(sample())["status"] == "gather evidence"
for name in ('report', 'trial', 'assessment', 'pilot', 'release', 'handoff'):
    assert 'routing_decider.' + name not in sys.modules, name
assert all(callable(getattr(api, name)) for name in api.__all__)
from routing_decider.pilot import pin
assert pin is api.evidence_pin
assert 'teaching' not in sys.modules
"""
        subprocess.run([sys.executable, "-c", code], check=True)
