"""Exercise two installed packages with a fresh local application run and Chromium.
Use the interpreter running Playwright plus a clean paired venv as argument.
"""

from pathlib import Path
import math, os, sys, tempfile, subprocess, time, json, signal
from playwright.sync_api import sync_playwright, expect

env = Path(sys.argv[1]).resolve()
companion = Path(sys.argv[2]).resolve()


def command(args, work, extra=None):
    return subprocess.Popen(
        [str(env / "bin" / args[0]), *args[1:]],
        cwd=work,
        env={**os.environ, **(extra or {})},
        stdout=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )


with tempfile.TemporaryDirectory() as name, sync_playwright() as pw:
    work = Path(name)
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROME"), args=["--disable-gpu"]
    )
    helper = work / "capture"
    helper.write_text('#!/bin/sh\numask 077\nprintf "%s" "$1" > receiver\n')
    helper.chmod(0o700)
    for width in [360, 1280]:
        capture = work / "receiver"
        capture.unlink(missing_ok=True)
        app = command(
            [
                "python",
                "-c",
                "from test_handoff_audit import priced;import json;print(json.dumps(priced()))",
            ],
            work,
            {"PYTHONPATH": str(companion / "tests")},
        )
        recording = app.communicate(timeout=10)[0]
        assert app.returncode == 0
        root = str(work / str(width))
        optimizer = command(
            ["routing-optimizer", "studio", "--no-browser", "--workspace", root + "-o"],
            work,
            {"BROWSER": str(helper) + " %s", "ROUTING_DECIDER_HOME": root},
        )
        processes = [optimizer]
        errors = []

        def tab(url):
            p = browser.new_page(
                viewport={"width": width, "height": 850}, accept_downloads=True
            )
            p.set_default_timeout(5000)
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("dialog", lambda d: d.accept())
            p.add_init_script("window.showSaveFilePicker = undefined")
            p.goto(url)
            return p

        try:
            page = tab(optimizer.stdout.readline().split()[-1])
            page.fill("#title", "observations")
            page.set_input_files(
                "#file",
                dict(
                    name="measurements.json",
                    mimeType="application/json",
                    buffer=recording.encode(),
                ),
            )
            page.click("#import")
            with page.expect_download() as event:
                page.click("#export")
            path = event.value.path()
            packet = json.loads(path.read_bytes())
            page.click("#send")
            for i in range(100):
                if capture.exists() and capture.stat().st_size:
                    break
                time.sleep(0.05)
            assert capture.exists(), page.inner_text("#notice")
            q = tab(capture.read_text())
            expect(q.locator("h2").first).to_have_text("Review before saving")
            q.click("#cancel")
            expect(q.locator("#home")).to_contain_text("Cancelled")
            expect(page.locator("#receipt")).to_have_text("cancelled", timeout=10000)
            q.close()
            capture.unlink()
            page.click("#send")
            for i in range(200):
                if capture.exists() and capture.stat().st_size:
                    break
                time.sleep(0.05)
            assert capture.exists(), page.inner_text("#notice")
            q = tab(capture.read_text())
            expect(q.locator(".assignments")).to_contain_text("Changed vs fixed")
            expect(q.locator(".slots").first).to_contain_text("Locked")
            expect(q.locator(".assignments")).to_contain_text("sql")
            expect(q.locator("#home")).to_contain_text("routing-nomination/4")
            expect(q.locator("#home")).to_contain_text("Pricing revision · owner-test-1")
            expect(q.locator("#home")).to_contain_text("total-only")
            expect(q.locator("#home")).to_contain_text("2 attempts")
            diagram = q.locator(".assignments").text_content()
            q.click("#accept")
            expect(page.locator("#receipt")).to_have_text("received")
            capture.unlink()
            page.click("#send")
            expect(page.locator("#receipt")).to_have_text("received")
            assert not capture.exists()
            expect(q.locator("#calculate")).to_be_disabled()
            for k, v in dict(
                source="finance-v1",
                as_of="2026-12-27",
                volume=100000,
                months=24,
                start=1,
                hours=80,
                integration=0,
                migration=0,
                qualification=0,
                release=0,
                evaluation=0,
                reevaluation=0,
                maintenance=0,
                monitoring=0,
                rework=0,
                support=800,
            ).items():
                q.fill("#f-" + k, str(v))
            q.check("#f-confirmed")
            q.check("#f-current")
            q.press("#again", "Enter")
            expect(q.locator("#dash")).to_contain_text("gather evidence")
            q.click('#missing a[href="#f-rate"]')
            expect(q.locator("#f-rate")).to_be_focused()
            q.fill("#f-rate", "-1")
            expect(q.locator("#missing")).to_contain_text("USD / engineering hour")
            expect(q.locator("#calculate")).to_be_disabled()
            q.fill("#f-rate", "60")
            expect(q.locator("#calculate")).to_be_enabled()
            q.click("#pin")
            expect(q.locator("#dash")).to_contain_text("$4,800")
            expect(q.locator("#dash")).to_contain_text("Shared entry work")
            expect(q.get_by_role("main",name="Routing Decider investment assessment")).to_be_visible()
            q.fill("#f-rate", "150")
            expect(q.locator("#draftState")).to_contain_text("Unsaved")
            q.click("#again")
            expect(q.locator("#dash")).to_contain_text("$-2,400")
            assert q.locator(".assignments").text_content() == diagram
            q.select_option("#hist", index=1)
            q.click("#compare")
            expect(q.locator("#comparison")).to_contain_text("$4,800")
            expect(q.locator("#comparison")).to_contain_text("$-2,400")
            q.fill("#name", "branch")
            q.click("#fork")
            expect(q.locator("#hist")).to_contain_text("branch")
            q.click("#undo")
            expect(q.locator("#hist")).to_contain_text("undo-")
            q.click("#restore")
            expect(q.locator("#f-rate")).to_have_value("60")
            q.fill("#unitProjection", "0.02")
            q.click("#again")
            expect(q.locator("#dash")).to_contain_text("Projection only")
            q.click("#restore")
            expect(q.locator("#unitProjection")).to_have_value("")
            q.click("#report")
            q.click("#close")
            q.click("#report")
            q.evaluate("() => {window.showSaveFilePicker = async () => {throw new DOMException('stop','AbortError')};}")
            q.click("#csv")
            expect(q.locator("#saveStatus")).to_contain_text("Cancelled")
            q.evaluate("() => {window.showSaveFilePicker = async () => ({createWritable:async()=>{throw Error('write')}});}")
            q.click("#csv")
            expect(q.locator("#saveStatus")).to_contain_text("Could not save")
            q.evaluate("window.showSaveFilePicker = undefined")
            with q.expect_download() as csv_file:
                q.press("#csv", "Enter")
            assert "USD over horizon,4800" in csv_file.value.path().read_text()
            with q.expect_download() as event:
                q.click("#json")
            saved_doc = json.loads(event.value.path().read_bytes())
            assert saved_doc["handoff"] == packet["result"]["handoff"]
            result = saved_doc["result"]
            assert set(result["units"]) == set(packet["result"]["validation"])
            for key, unit in result["units"].items():
                assert math.isclose(unit, packet["result"]["validation"][key]["usd_per_accepted"],
                                    rel_tol=1e-12)
            assert result["policy"]["policy_id"] == packet["result"]["entry"]["policy_id"]
            assert result["experiment"] == packet["result"]["experiment"]
            assert result["preferred"] == packet["result"]["candidate"]
            assert (
                result["plan_id"] == packet["id"]
                and result["comparisons"]["current"]["net"] == 4800
            )
            with q.expect_download() as event:
                q.click("#html")
            saved = work / event.value.suggested_filename
            event.value.save_as(saved)
            offline = tab(saved.as_uri())
            expect(offline.locator("h1")).to_contain_text("controlled pilot")
            assert "holdout0" not in offline.content()
            offline.emulate_media(media="print")
            assert len(offline.pdf(format="A4")) > 10000
            offline.close()
            assert not q.evaluate("document.documentElement.scrollWidth>innerWidth")
            q.close()
            app = command(
                ["routing-decider", "studio", "--no-browser", "--workspace", root], work
            )
            processes.append(app)
            q = tab(app.stdout.readline().split()[-1])
            q.set_input_files(
                "#file",
                dict(
                    name="valid.json",
                    mimeType="application/json",
                    buffer=path.read_bytes(),
                ),
            )
            owner = dict(packet)
            owner["observations"] = owner.pop("evidence")
            q.set_input_files("#file", dict(name="owner.json", mimeType="application/json",
                                             buffer=json.dumps(owner).encode()))
            q.click("#aliases summary")
            q.fill("#alias-evidence", "result")
            q.click("#preview")
            expect(q.locator("#notice")).to_contain_text("distinct")
            q.fill("#alias-evidence", "observations")
            q.click("#preview")
            expect(q.locator("#home")).to_contain_text("observations → evidence")
            q.click("#cancel")
            bad = dict(packet, schema="unknown")
            q.set_input_files("#file", dict(name="unknown.json", mimeType="application/json",
                                             buffer=json.dumps(bad).encode()))
            q.click("#preview")
            expect(q.locator("#notice")).to_contain_text("Unsupported version")
            q.set_input_files(
                "#file",
                dict(
                    name="valid.json",
                    mimeType="application/json",
                    buffer=path.read_bytes(),
                ),
            )
            q.click("#preview")
            q.click("#accept")
            expect(q.locator("#f-rate")).to_have_value("60")
            with q.expect_download() as saved_again:
                q.click("#report")
                q.click("#json")
            after = json.loads(saved_again.value.path().read_bytes())
            assert after["handoff"] == saved_doc["handoff"]
            assert after["result"]["plan_id"] == packet["id"]
            assert after["quality"] == packet["result"]["validation"]
            assert after["result"] == result
            q.click("#back")
            expect(q.locator("button[id^=open]")).to_have_count(1)
            q.click("#open0")
            q.click("#proof summary")
            q.click("#inspect")
            expect(q.locator("#attempts")).to_contain_text("planner")
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from tests.test_evidence_import import tabular
            q.click("#billing summary")
            def upload(text):
                q.set_input_files("#ledger", dict(name="ledger.csv", mimeType="text/csv",
                                                   buffer=text.encode()))
                expect(q.locator("#columns select")).to_have_count(12)
                q.click("#checkLedger")
            upload(tabular(packet, lambda rows: rows.append(rows[0])))
            expect(q.locator("#reconciled")).to_contain_text("Duplicate attempt")
            q.click("#confirmLedger")
            expect(q.locator("#dash")).to_contain_text("gather evidence")
            q.click("#billing summary")
            upload(tabular(packet))
            expect(q.locator("#reconciled")).to_contain_text("Matched attempts")
            q.click("#confirmLedger")
            expect(q.locator("#dash")).to_contain_text("$4,800")
            q.click("#addRole")
            for k, v in dict(role="engineer", hours=80, source="ops", as_of="2026-12-27").items():
                q.fill("#f-role-0-" + k, str(v))
            expect(q.locator("#missing")).to_contain_text("USD / hour")
            q.click('#missing a[href="#f-role-0-rate"]')
            expect(q.locator("#f-role-0-rate")).to_be_focused()
            q.fill("#f-role-0-rate", "0")
            expect(q.locator("#calculate")).to_be_enabled()
            q.click("#calculate")
            expect(q.locator("#dash")).to_contain_text("$9,600")
            assert not q.evaluate("document.documentElement.scrollWidth>innerWidth")
            q.click("#back")
            baseline = dict(visibility="final", revision="sci", historical=True,
                            source="princeton.hal.scicode", as_of="2025-04-23T18:15:54Z",
                            baseline=dict(requests=65, traced_requests=64, calls=284))
            q.set_input_files("#file", dict(name="summary.json", mimeType="application/json",
                                             buffer=json.dumps(baseline).encode()))
            q.click("#preview")
            expect(q.locator("#home")).to_contain_text("Incomplete coverage")
            expect(q.locator("#home")).to_contain_text("Unknown")
            expect(q.locator("#accept")).to_have_count(0)
            q.click("#exit")
            reject = json.loads(recording)
            reject["holdout"][0]["checks"]["reconciles"] = False
            (work / "rejected.json").write_text(json.dumps(reject))
            grader = command(["python", "-c",
                "import json,sys;from routing_optimizer import nominate;"
                "print(json.dumps(nominate(json.load(open('rejected.json')))))"], work)
            blocked = grader.communicate(timeout=10)[0]
            assert grader.returncode == 0
            q.set_input_files("#file", dict(name="blocked.json", mimeType="application/json",
                                             buffer=blocked.encode()))
            q.click("#preview")
            q.click("#accept")
            expect(q.locator("#missing")).to_contain_text("Upstream blockers")
            expect(q.locator("#proof")).to_contain_text("critical failure")
            expect(q.locator("#economics")).to_be_hidden()
            q.click("#report")
            with q.expect_download() as held:
                q.click("#html")
            held_path = work / "held.html"
            held.value.save_as(held_path)
            held_page = tab(held_path.as_uri())
            expect(held_page.locator("h1")).to_contain_text("gather evidence")
            held_page.close()
            assert not errors, errors
            print(
                "Verified local transfer, file, restart, pin, report and ledger at",
                width,
            )
            q.close()
            page.close()
        finally:
            for app in processes:
                os.killpg(app.pid, signal.SIGTERM)
                app.wait(timeout=5)
    browser.close()
