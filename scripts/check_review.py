"""Exercise both installed Studios against the same local application without paid APIs."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import threading
import time
from playwright.sync_api import sync_playwright, expect

env = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(next(env.glob("lib/python*/site-packages"))), str(Path(sys.argv[2]).resolve() / "tests")]
from routing_optimizer.jobs import Workspace as Producer
from routing_optimizer.local import Source, server as optimizer
from routing_optimizer.nomination import nominate, validate
from routing_decider.studio import Workspace as Reader
from routing_decider.local import server as decider
from routing_decider import assess_plan
from test_revision import RevisionApp
from entry_app import EntryApp, capture
from owner_app import endpoint, now


@contextmanager
def serving(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield server.url
    finally:
        server.shutdown()
        server.server_close()


def large():
    app = EntryApp()
    s = app.s
    s["pricing_revision"] = "test-rates-1"
    for part in s["cases"]:
        for i in range(4, 100):
            cid = part + str(i)
            old = part + str(i % 2)
            s["cases"][part][cid] = s["cases"][part][old]
            events = s["entry"]["events"]
            events[cid] = dict(events[old], id="obs."+cid, at=now())
    s["limits"].update(requests=600,usd=60)
    return nominate(capture(app))


with sync_playwright() as pw, tempfile.TemporaryDirectory() as temp:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"),args=["--disable-gpu","--enable-precise-memory-info"])
    print("Browser", browser.version, platform.machine(), "CPUs", os.cpu_count())
    for width in (360,1280):
        root = Path(temp) / str(width)
        owner = RevisionApp()
        errors = []
        measurements = {}
        def measure(action, begin, budget):
            elapsed = time.perf_counter() - begin
            measurements.setdefault(action, []).append(round(elapsed*1000))
            assert elapsed < budget, (action,elapsed)

        with endpoint(owner) as url, serving(optimizer(Producer(root / "producer",Source(url)))) as src, \
                serving(decider(Reader(root / "reader"))) as dst:
            def tab():
                page = browser.new_page(viewport={"width":width,"height":800}, accept_downloads=True)
                page.set_default_timeout(12000)
                page.on("pageerror", lambda e:errors.append(str(e)))
                page.add_init_script("window.showSaveFilePicker = undefined")
                page.on("dialog",lambda d:d.accept("revision") if d.type=="prompt" else d.accept())
                return page

            producer = tab()
            producer.goto(src)
            producer.fill("#title","portfolio")
            producer.press("#connect","Enter")
            reader = tab()
            start = time.perf_counter()
            reader.goto(dst)
            expect(reader.locator("#file")).to_be_visible()
            measure("launch",start,5)
            def receive(packet):
                start = time.perf_counter()
                reader.set_input_files("#file",dict(name="approved.json",mimeType="application/json",
                                                    buffer=json.dumps(packet).encode()))
                reader.press("#preview","Enter")
                reader.press("#accept","Enter")
                expect(reader.locator("#proof")).to_be_attached()
                measure("import",start,5)

            for i in range(2):
                producer.press("#validate","Enter")
                expect(producer.locator("#start")).to_be_enabled()
                assert len(owner.dispatched)==(23 if i else 0)
                producer.press("#start","Enter")
                with producer.expect_download() as file:
                    producer.press("#export","Enter")
                packet = validate(json.loads(file.value.path().read_bytes()))
                assert len(owner.dispatched)==(34 if i else 23)
                receive(packet)
                x = dict(source="costs", as_of="2026-12-27",volume=100000,months=24,start=1,
                         hours=80,rate=60 if not i else 150,integration=0,migration=0,qualification=0,
                         release=0,evaluation=0,reevaluation=0,maintenance=0,monitoring=0,rework=0,support=800)
                for k,v in x.items():
                    start = time.perf_counter()
                    reader.fill("#f-"+k,str(v))
                    measure("edit",start,.5)
                for k in ["current","confirmed"]:
                    reader.press("#f-"+k,"Space")
                    x[k]=True
                start=time.perf_counter()
                reader.press("#pin","Enter")
                expect(reader.locator("#dash")).to_contain_text(assess_plan(packet,x)["status"])
                measure("chart",start,3)
                if not i:
                    producer.press("#inspect summary","Enter")
                    producer.select_option("#caseId","selection4")
                    expect(producer.locator("#caseTrace")).to_contain_text("missing")
                reader.press("#drill0","Enter")
                expect(reader.locator("#attempts")).to_contain_text("Accepted / tested")
                reader.select_option("#stage","check")
                reader.select_option("#group","breakdown")
                reader.fill("#case","holdout1" if not i else "fresh1")
                reader.press("#inspect","Enter")
                expect(reader.locator("#attempts")).to_contain_text("2 attempts")
                reader.press("#return summary","Enter")
                if not i:
                    with reader.expect_download() as doc:
                        reader.press("#request","Enter")
                    owner.revise(packet)
                    producer.press("summary:has-text('Review a reassessment')","Enter")
                    producer.set_input_files("#recheckFile",doc.value.path())
                    producer.press("#reviewRequest","Enter")
                    expect(producer.locator("#reference")).to_contain_text("Matched")
                    producer.press("#change","Enter")
                    reader.press("#back","Enter")
                else:
                    reader.press("#peers","Enter")
                    reader.press("#versions","Enter")
                    expect(reader.locator("#revision")).to_contain_text("$7,200")
                    reader.press("#what > summary","Enter")
                    reader.select_option("#axis","rate")
                    reader.fill("#points","60,120,150")
                    start = time.perf_counter()
                    reader.press("#explore","Enter")
                    expect(reader.locator("#curve")).to_contain_text("120 · lower")
                    measure("chart",start,3)
                    reader.press("#point0","Enter")
                    reader.fill("#pointName","alternative")
                    reader.press("#savePoint","Enter")
                    expect(reader.locator("#dash")).to_contain_text("Decision changed")
                    expect(reader.locator("#stage")).to_have_value("check")
                    reader.press("#report","Enter")
                    with reader.expect_download() as doc:
                        reader.press("#json","Enter")
                    result=json.loads(doc.value.path().read_bytes())["result"]
                    assert result==assess_plan(packet,dict(x,rate=60))
                    reader.press("#back","Enter")
                    reader.press("#open0","Enter")
                    expect(reader.locator("#dash")).to_contain_text("$4,800")
                    reader.set_viewport_size({"width":640,"height":850})
                    reader.evaluate("document.body.style.zoom='200%'")
                    assert not reader.evaluate("document.documentElement.scrollWidth>innerWidth")
                    reader.evaluate("document.body.style.zoom=''")
                    reader.set_viewport_size({"width":width,"height":800})
                    reader.press("#back","Enter")
            expanded=large()
            producer.press("#back","Enter")
            producer.fill("#title","large")
            producer.set_input_files("#file",dict(name="large.json",mimeType="application/json",buffer=json.dumps(expanded["evidence"]).encode()))
            producer.press("#import","Enter")
            expect(producer.locator("#outcome")).to_contain_text("mixed")
            heap=lambda: reader.evaluate("performance.memory?.usedJSHeapSize")
            before=heap()
            receive(expanded)
            reader.press("#proof summary","Enter")
            reader.press("#inspect","Enter")
            expect(reader.locator("#nextPage")).to_be_visible()
            reader.press("#nextPage","Enter")
            expect(reader.locator("#attempts")).to_contain_text("page 2")
            print(width,"bytes",len(json.dumps(expanded)),"heap before/after",before,heap(),
                  "p95 ms", {k:sorted(v)[int(.95*len(v))] for k,v in measurements.items()})
            assert len(owner.dispatched)==34 and not errors,errors
            if os.getenv("DIAGNOSTIC_PACKET"):
                reader.press("#back","Enter")
                receive(json.loads(Path(os.environ["DIAGNOSTIC_PACKET"]).read_bytes()))
                expect(reader.locator("#economics")).to_be_hidden()
                expect(reader.locator("#dash")).to_contain_text("gather evidence")
                print("Verified incomplete external recording",width)
            reader.close()
            producer.close()
    browser.close()
