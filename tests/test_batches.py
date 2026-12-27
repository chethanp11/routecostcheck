import json
import unittest
from pathlib import Path
from routing_decider import assess_records


def grouped():
    data = json.loads(Path("examples/config/records.json").read_text())
    data.update(cases=[], batches=[], conditional={"write": ["no-draft"]})
    for i in range(80):
        data["cases"].append(dict(id=str(i), group="a" if i < 45 else "b",
            start_ms=0, end_ms=50, strategy="x", status="delivered", accepted=i != 0,
            attempts=[], skips={"write": "no-draft"}))
    for i in range(8):
        a = dict(id=f"b{i}", kind="primary", stage="read", model="elm", revision="r1",
                 status="ok", start_ms=0, end_ms=10, billed_usd=1)
        data["batches"].append(dict(attempt=a, strategy="x",
                                    shares={str(j): .1 for j in range(i*10, i*10+10)}))
    return data


class BatchTests(unittest.TestCase):
    def test_across_cohorts(self):
        data = grouped()
        result = assess_records(data)
        self.assertEqual(len(result["batches"]), 8)
        a,b = result["groups"]
        self.assertEqual((a["accepted"], b["accepted"]), (44,35))
        self.assertEqual((a["test_cost_usd"], b["test_cost_usd"]), (4.5,3.5))
        self.assertEqual(a["attempts"], 5)
        first = data["batches"][0]
        first["attempt"]["status"] = "failed"
        data["batches"].append(dict(first, attempt=dict(first["attempt"], id="again",
                    kind="repeat", start_ms=10, end_ms=20, status="ok")))
        r = assess_records(data)
        self.assertEqual(sum(g["test_cost_usd"] for g in r["groups"]), 9)
        self.assertEqual(sum(g["support"] for g in r["groups"]), 80)

    def test_invalid_evidence(self):
        for field in ("empty", "duplicate", "uncovered", "unjustified", "allocation", "conflict", "repeat"):
            data = grouped()
            item = data["batches"][0]
            if field == "empty":
                item.pop("shares")
            elif field == "duplicate":
                data["batches"].append(item)
            elif field == "uncovered":
                data["batches"].pop()
            elif field == "unjustified":
                data["cases"][0]["skips"]["write"] = "unknown"
            elif field == "allocation":
                item["shares"]["0"] = .2
            elif field == "repeat":
                item["attempt"]["kind"] = "repeat"
            else:
                data["conditional"]["read"] = ["skip"]
                data["cases"][0]["skips"]["read"] = "skip"
            with self.subTest(field=field), self.assertRaises(ValueError):
                assess_records(data)
