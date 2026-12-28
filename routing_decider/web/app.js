const $ = (id) => document.getElementById(id),
  esc = (x) =>
    String(x ?? "—").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";"),
  money = (x) =>
    x == null || !Number.isFinite(x)
      ? "Unknown"
      : "$" + x.toLocaleString("en-US", { maximumFractionDigits: 12 }),
  entries = Object.entries;
const secret = location.hash.slice(1) || sessionStorage.getItem("session");
sessionStorage.setItem("session", secret);
history.replaceState(null, "", "/");
let current, timer;
async function call(op, obj = {}) {
  let r = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Session": secret },
    body: JSON.stringify({ op, id: current?.id, rev: current?.rev, ...obj }),
  });
  let v = await r.json();
  if (!r.ok) throw Error(v.error || "Request failed");
  return v;
}
function fail(e) {
  $("notice").textContent = e.message || "Check the selected inputs.";
}
function bind(id, fn) {
  if ($(id))
    $(id).onclick = async () => {
      try {
        $("notice").textContent = "";
        await fn();
      } catch (e) {
        fail(e);
      }
    };
}
function table(head, rows) {
  return (
    '<div class="scroll" tabindex="0"><table><thead><tr>' +
    head.map((h) => "<th>" + esc(h) + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (row) =>
          "<tr>" + row.map((c) => "<td>" + esc(c) + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function baselineView(a, b) {
  const coverage = n => n == null ? "Unknown" : n + " / " + b.requests;
  const partial = [b.traced_requests, b.timed_requests].some(n => n != null && n < b.requests);
  return "<section><h2>" + (a.historical ? "Historical evidence" : "Final answers only") +
    "</h2><p>" + [a.source, a.revision, a.as_of].filter(Boolean).map(esc).join(" · ") +
    "</p><p>Read-only baseline. No model choice or investment decision is available.</p>" +
    (partial ? "<p><strong>Incomplete coverage.</strong> Totals cover recorded calls only.</p>" : "") +
    (b.truncated_calls ? "<p><strong>Output limit reached.</strong> Check the final answer before grading.</p>" : "") +
    (a.historical ? "<p>Published prices are excluded. Grade counts describe this benchmark only.</p>" : "") +
    tiles({"Requests": b.requests, "Accepted": b.accepted, "Model calls": b.calls, "Truncated calls": b.truncated_calls,
      "Requests traced": coverage(b.traced_requests), "Requests timed": coverage(b.timed_requests),
      "Input tokens": b.input_tokens, "Output tokens": b.output_tokens,
      "Observed USD": money(b.usd), "Elapsed ms": b.ms, "Score": b.score});
}
function tiles(obj) {
  return (
    '<div class="grid">' +
    entries(obj)
      .map(
        ([k, v]) =>
          "<article><small>" +
          esc(k) +
          "</small><b>" +
          esc(v) +
          "</b></article>",
      )
      .join("") +
    "</div>"
  );
}
function download(data, name, type = "application/json") {
  let link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob(
      [type === "application/json" ? JSON.stringify(data, null, 2) : data],
      { type },
    ),
  );
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
}
function line(title, items) {
  let max = Math.max(...items.map((x) => x[1] || 0));
  return (
    "<h3>" +
    esc(title) +
    "</h3>" +
    items
      .map(
        ([k, v]) =>
          "<p>" +
          esc(k) +
          " · " +
          money(v) +
          (v == null ? "" : '<span class="strip" style="width:' +
          (max ? (100 * v) / max : 0) + '%"></span>') + "</p>",
      )
      .join("")
  );
}
const btn = (id, title, cls = "") =>
  '<button id="' + id + '" class="' + cls + '">' + esc(title) + "</button>";
const row = (...xs) => '<div class="row">' + xs.join("") + "</div>";
const up =
  "Return to Routing Optimizer for a fresh benchmark. Use <code>routing-optimizer studio</code> or <a href='https://github.com/chethanp11/routing-optimizer#readme' target='_blank' rel='noreferrer'>open the setup guide</a>.";
let dirty = false,
  seq = 0;
window.onbeforeunload = (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
};
function leave() {
  if (dirty && !confirm("Discard unsaved edits?")) return false;
  dirty = false;
  seq++;
  return true;
}
const envelope = ["schema", "id", "evidence", "result"];

function mappingNote(mapping) {
  const pairs = entries(mapping || {});
  return pairs.length ? "<p>Local field names · " + pairs.map(([name, alias]) =>
    esc(alias) + " → " + name).join(", ") + "</p>" : "";
}

async function home() {
  current = null;
  $("view").innerHTML = "";
  const d = await call("list");
  $("home").innerHTML =
    '<section><div class="over">Start an assessment</div><h2>Import Routing Optimizer plan</h2><p>Choose the reviewed file from Routing Optimizer or an equivalent owner nomination. A read-only summary can be inspected here. Run Routing Optimizer for a plan.</p><label>Local nomination file<input id="file" type="file" accept=".json"></label>' +
    '<details id="aliases"><summary>Map owner file fields (optional)</summary>' +
    '<p>Only for renamed top-level fields. Leave standard names blank. The evidence, result and identity must still verify.</p><div class="grid">' +
    envelope.map(k => '<label>Source field for ' + k +
      '<input id="alias-' + k + '" placeholder="' + k + '"></label>').join("") +
    "</div></details>" +
    row(
      btn("preview", "Preview file", "primary"),
      d.source ? btn("fetch", "Read approved store") : "",
    ) +
    "<small>Companion " +
    (d.companion ? "installed" : "optional · file import works independently") +
    " · No model calls. Only accept trusted, redacted evidence.</small></section><section><h2>Resume an assessment</h2>" +
    (d.projects
      .map((p, i) =>
        row(
          btn("open" + i, "Resume " + p.title + " · v" + p.rev),
          esc(p.id.slice(0, 12)),
          btn("del" + i, "Remove", "danger"),
        ),
      )
      .join("") || "<p>No local assessments yet.</p>") +
    "<small>Local SQLite workspace. Remove deletes the assessment and saved scenarios from this workspace.</small></section>";
  bind("preview", async () => {
    const f = $("file").files[0];
    if (!f || f.size > 15000000) throw Error("Choose a nomination under 15 MB");
    const mapping = {};
    for (const name of envelope) {
      const alias = $("alias-" + name).value.trim();
      if (alias) mapping[name] = alias;
    }
    preview(await call("preview", { text: await f.text(), mapping }));
  });
  bind("fetch", async () => preview(await call("source")));
  d.projects.forEach((p, i) => {
    bind("open" + i, async () => show(await call("open", { id: p.id })));
    bind("del" + i, async () => {
      if (confirm("Remove this local assessment and all its revisions?")) {
        await call("remove", { id: p.id, rev: p.rev });
        await home();
      }
    });
  });
  if (d.pending) preview(d.pending);
}
function assignmentMap(s, r) {
  const rows = [], diagrams = [], nodes = entries(s.stages);
  for (const [group, weight] of entries(s.groups)) {
    const title = group + " · " + (weight * 100).toFixed(2) + "%";
    const cards = [];
    for (const [name, stage] of nodes) {
      const slot = stage.binding;
      const model = k => k ? s.plans[k][group][slot] : null;
      const base = model(s.incumbent), fixed = model(r.fixed), next = model(r.candidate);
      const allowed = stage.eligible || (slot ? [stage.current] : []);
      const shared = slot && nodes.filter(([, n]) => n.binding === slot).length > 1;
      const kind = ["model", "tool", "skill", "agent", "fixed"].includes(stage.kind)
        ? stage.kind : "Unsupported · " + stage.kind;
      const label = [kind, slot, stage.conditional && "Conditional", shared && "Shared", allowed.length < 2 && "Locked",
        stage.reason].filter(Boolean).join(" · ");
      const delta = !slot ? "Unchanged" : !next ? "No nomination" :
        [base === next ? "Same as current" : "Changed vs current",
         !fixed ? "No fixed comparator" : fixed === next ? "Same as fixed" : "Changed vs fixed"].join(" · ");
      const changed = slot && next && (next !== base || (fixed && next !== fixed));
      cards.push('<article class="' + (changed ? "changed" : "") + '"><strong>' +
        esc(name) + "</strong><small>" + esc(label) + "</small>" +
        (slot ? esc(base) + " → " + esc(next) + "<small>Fixed · " + esc(fixed) + "</small>" : "") +
        "<small>" + esc(delta) + "</small></article>");
      rows.push([title, name, label, allowed.join(", "), base, fixed, next, delta]);
    }
    diagrams.push("<h4>" + esc(title) + '</h4><div class="slots">' + cards.join("") + "</div>");
  }
  return '<div class="assignments"><p>Current → proposed by request group. Highlighted slots differ from current or fixed. Stage order and dependencies are not inferred.</p>' +
    diagrams.join("") + "<h4>Approved bindings and differences</h4>" +
    table(["Request mix", "Stage", "Type and binding", "Approved", "Current", "Fixed",
      "Proposed", "Comparison"], rows) + "</div>";
}

function evidence(p) {
  const s = p.scope, r = p.result;
  return (
    '<div class="over">Read-only evidence · ' +
    esc(s.application) +
    " / " +
    esc(s.revision) +
    "</div><h2>" +
    esc(s.source) +
    " · " +
    esc(s.as_of) +
    "</h2>" +
    tiles({
      Current: s.incumbent,
      [r.entry ? "Single model" : "Legacy baseline"]: s.no_routing || r.single_status,
      "Best fixed": r.fixed,
      Proposed: r.candidate,
      "Test spend · excluded": money(r.experiment.total_usd),
    }) +
    '<div class="' +
    (r.status === "qualified" ? "good" : "warn") +
    '">' +
    esc(r.status) +
    " · " +
    esc(r.reasons.join(" · ") || "Matched final answers") +
    (r.status === "qualified" ? "" : " · Diagnostic only. " + up) +
    "</div><p>Evidence " +
    esc(s.evidence) +
    " · " +
    esc(p.id) +
    "</p>" +
    (r.handoff ? "<h3>Pricing and usage evidence</h3><p>Pricing revision · " +
      esc(r.handoff.pricing_revision) + ". Check amounts against the owner ledger. A supplied amount alone does not verify billing.</p>" +
      table(["Phase", "Direct amounts", "Priced from usage", "Missing charges", "Model calls missing usage", "Missing evaluation costs", "Input tokens", "Output tokens"],
        ["selection", "holdout"].map(k => {
          const h = r.handoff[k];
          return [k, h.direct_amounts, h.metered_amounts, h.missing_amounts, h.incomplete_usage, h.missing_evaluation, h.input_tokens ?? "Unknown", h.output_tokens ?? "Unknown"];
        })) +
      "<details><summary>Match the saved evidence</summary>" +
      table(["Check", "Fingerprint"], ["comparators","grades","ledger"].map(k => [k, r.handoff[k]])) +
      "</details>" : "<p>Pricing revision unavailable. Check the original owner record.</p>") +
    (r.entry ? "<h3>One class per request</h3><p>" +
      esc(r.entry.source) + " / " + esc(r.entry.revision) + " · " + esc(r.entry.mode) +
      " · default " + esc(r.entry.default ?? "none") +
      ". Verified against the owner record. Single model · " + esc(r.single_status) + ".</p>" +
      table(["Role", "Assignment"], entries(r.entry.roles)) +
      table(["Plan", "Class", "Defaulted", "Retries", "Fallbacks", "Critical failures"],
        entries(r.validation).flatMap(([name,v]) => entries(v.groups).map(([g,m]) =>
          [name,g,m.defaulted,m.retries,m.fallbacks,m.critical])))
      : "<p>Historical group evidence does not verify an entry classification. Variable plans are diagnostic only.</p>") +
    "<h3>Existing workflow · model assignments</h3>" +
    assignmentMap(s, r) +
    (p.paths.length ? "<h3>Observed paths</h3><p>Skipped stages have no attempts. Repeated calls each retain their own charge.</p>" +
      table(["Phase", "Case", "Plan", "Stage", "Status", "Evidence"], p.paths.slice(0,200)) + (p.paths.length>200 ? "<p>First 200 paths. Filter attempts below.</p>" : "") : "") +
    "<h3>Execution by request group</h3>" +
    table(["Phase", "Plan", "Group", "Cases", "Accepted", "Total USD", "USD / request", "USD / accepted", "P95 ms"],
      p.groups.map(v => [v.split, v.plan, v.group, v.cases, v.accepted, money(v.usd), money(v.per_request),
        money(v.per_accepted), v.p95_ms])) +
    "<h3>Held-out quality · " +
    esc(s.protocol.rubric) +
    " · " +
    esc(s.protocol.scorer) +
    "</h3>" +
    table(
      [
        "Plan",
        "Group",
        "Cases / required",
        "Accepted",
        "Score",
        "p95 ms",
        "Corrections",
        "Checks",
      ],
      entries(r.validation).flatMap(([k, o]) =>
        entries(o.groups).map(([g, x]) => [
          k,
          g,
          x.n + " / " + x.required,
          x.accepted,
          x.score,
          x.p95_ms.toFixed(3),
          x.corrections,
          o.errors.join(", ") || "Pass",
        ]),
      ),
    ) +
    line(
      "Execution · USD per accepted answer",
      entries(r.validation).map(([k, o]) => [k, o.usd_per_accepted]),
    ) +
    table(
      ["Plan", "Included charge", "USD / accepted"],
      entries(r.validation).flatMap(([k, o]) =>
        entries(o.execution).map(([a, b]) => [k, a, money(b)]),
      ),
    ) +
    "<p>Only reviewed IDs, assignments, measurements and charges. No prompts, responses, credentials or investment assumptions.</p>"
  );
}
function expenseView(v) {
  return tiles({"Snapshot": v.as_of, "Recorded test USD": money(v.recorded_usd),
    "Additional settled USD": money(v.supplemental_usd), "Unresolved charges": v.outstanding,
    "Reserved USD": money(v.reserved_usd), "Sunk USD": money(v.sunk_usd),
    "Reported cap": money(v.cap_usd),
    "Over budget": v.overrun == null ? "Unknown" : v.overrun ? "Yes" : "No"});
}

function ledgerView(obj) {
  const history = obj.snapshots || [], last = obj.result.reconciliation;
  return '<section><h2>Benchmark charges</h2><p>Excluded from future investment. Amounts priced from usage are estimates until checked against billing.</p>' +
    tiles({"Selection USD": money(obj.result.experiment.selection.execution_usd),
      "Selection grades": money(obj.result.experiment.selection.evaluation_usd),
      "Holdout USD": money(obj.result.experiment.holdout.execution_usd),
      "Holdout grades": money(obj.result.experiment.holdout.evaluation_usd),
      "Recorded total": money(obj.result.experiment.total_usd)}) +
    (last?.as_of ? expenseView(last) : "") +
    (last?.matched != null ? reconciliation(last) : "") +
    '<details id="billing"><summary>Reconcile recorded attempts or refresh a bill</summary>' +
    '<p>Choose a redacted holdout CSV, an owner ledger or a full additional-expense snapshot. Confirm after matching. Changes to execution prices require fresh upstream evidence.</p>' +
    '<label>Evidence file<input type="file" id="ledger" accept=".json,.csv"></label>' +
    '<div id="columns"></div><div id="rates"></div>' +
    row(btn("addRate", "Add rate for missing CSV bill"), btn("checkLedger", "Preview reconciliation")) +
    '<div id="reconciled" role="status"></div></details>' +
    (history.length ? "<details><summary>Saved evidence revisions</summary>" +
      table(["Revision", "Snapshot", "Settled total", "Outstanding", "Matched", "Rejected"],
        history.map(v => [v.pin.slice(0, 12), v.as_of, money(v.sunk_usd), v.outstanding,
                          v.matched, v.rejected?.length])) + "</details>" : "") + "</section>";
}

function reconciliation(v) {
  return tiles({"Matched attempts": v.matched, "Missing": v.missing, "Rejected": v.rejected.length,
    "Known holdout USD": money(v.known_usd), "Token pairs checked": v.usage_pairs_matched, "Ignored columns": v.ignored}) +
    (v.rates?.length ? table(["Item", "Source", "Start", "End", "Unit", "Amount"],
      v.rates.map(r => [r.item, r.source, r.start, r.end, r.unit, r.amount])) : "") +
    (v.rejected.length ? table(["Row", "Reason"], v.rejected.map(r => [r.row, r.reason])) : "");
}

function itemInput(name, label, type, value) {
  return '<label>' + esc(label) + '<input data-key="' + name + '" type="' + type +
    '" value="' + esc(value ?? "") + '"' + (type === "number" ? ' step="any" min="0"' : "") + '></label>';
}

function values(id) {
  return [...$(id).children].map(line => Object.fromEntries(
    [...line.querySelectorAll("[data-key]")].map(f => {
      if (!f.validity.valid) throw Error(f.validationMessage);
      return [f.dataset.key, f.type === "number" ? (f.value === "" ? null : f.valueAsNumber) : f.value];
    })));
}

function addLine(id, content, changed) {
  const line = document.createElement("div");
  line.className = "grid";
  line.innerHTML = content + '<button type="button">Remove row</button>';
  line.querySelector("button").onclick = () => { line.remove(); changed(); };
  $(id).append(line);
}

function bindLedger() {
  let text, csv, ticket = 0;
  const reset = () => { ticket++; $("reconciled").innerHTML = ""; };
  $("ledger").onchange = async () => {
    reset();
    const start = ticket;
    $("columns").innerHTML = "";
    text = null;
    try {
      const file = $("ledger").files[0];
      if (!file || file.size > 15000000) throw Error("Choose a file under 15 MB");
      const raw = await file.text();
      if (start !== ticket) return;
      csv = file.name.toLowerCase().endsWith(".csv");
      if (csv) {
        const {columns, headers} = await call("columns", {text: raw});
        if (start !== ticket) return;
        $("columns").innerHTML = '<p>Map all fields. Use USD, elapsed milliseconds and timezone-aware observations. Leave the deployment cell blank for tools. Optional input_tokens and output_tokens columns are checked against the original counters.</p><div class="grid">' +
          columns.map(k => '<label>' + esc(k) + '<select data-field="' + k + '">' +
            headers.map(h => '<option' + (k === h ? " selected" : "") + '>' + esc(h) + '</option>').join("") +
            '</select></label>').join("") + "</div>";
      }
      text = raw;
    } catch(e) { fail(e); }
  };
  $("columns").oninput = $("rates").oninput = reset;
  bind("addRate", () => {
    reset();
    addLine("rates", itemInput("item", "Deployment@revision or tool stage", "text") +
      itemInput("source", "Tariff source", "text") + itemInput("start", "Valid from", "date") +
      itemInput("end", "Valid through", "date") +
      '<label>Unit<select data-key="unit"><option>USD/call</option><option>USD/M input</option><option>USD/M output</option></select></label>' +
      itemInput("amount", "Amount", "number"), reset);
  });
  bind("checkLedger", async () => {
    reset();
    const start = ticket;
    if (!text) throw Error("Choose a file and check the column names first");
    const mapping = Object.fromEntries([...$("columns").querySelectorAll("select")].map(f => [f.dataset.field, f.value]));
    const v = await call("ledger", {text, csv, mapping, rates: values("rates")});
    if (start !== ticket) return;
    $("reconciled").innerHTML = (v.as_of ? expenseView(v) : reconciliation(v)) +
      (v.blocked || v.outstanding ? '<p class="warn">Saving this revision will withhold the recommendation.</p>' : "") +
      btn("confirmLedger", "Confirm evidence revision", "primary");
    bind("confirmLedger", async () => {
      if (dirty) throw Error("Save your financial edits before confirming a new revision.");
      show(await call("confirm", {pin: v.pin}));
    });
  });
}

function roleEditor(obj) {
  const changed = () => {
    const active = $("roles").childElementCount > 0;
    for (const id of ["hours", "rate"]) $("f-" + id).disabled = active;
    [...$("roles").children].forEach((line, i) => {
      for (const f of line.querySelectorAll("input")) f.id = "f-role-" + i + "-" + f.dataset.key;
    });
  };
  const refresh = () => { changed(); $("fields").oninput(); };
  function add(v) {
    addLine("roles", itemInput("role", "Role ID", "text", v.role) +
      itemInput("hours", "Hours", "number", v.hours) + itemInput("rate", "USD / hour", "number", v.rate) +
      itemInput("source", "Source ID", "text", v.source) + itemInput("as_of", "Rate date", "date", v.as_of), refresh);
  }
  for (const v of obj.inputs.roles || []) add(v);
  changed();
  bind("addRole", () => { add({}); refresh(); });
  $("roles").oninput = () => $("fields").oninput();
  const options = Object.keys(obj.plan.labels).filter(k => / · USD /.test(obj.plan.labels[k]) && !/^(fixed|single|optimized)_/.test(k));
  $("exclude").innerHTML = options.map(k => '<label>' + esc(k) +
    ' · exclusion reason ID<input data-exclude="' + k + '" value="' +
    esc(obj.inputs.exclusions?.[k] || "") + '"></label>').join("");
  function update() {
    for (const f of $("exclude").querySelectorAll("input")) $("f-" + f.dataset.exclude).disabled = !!f.value;
  }
  update();
  $("exclude").oninput = () => { update(); $("fields").oninput(); };
}

function preview(d) {
  if (d.aggregate) {
    $("home").innerHTML = baselineView(d, d.aggregate) +
      btn("exit", "All assessments") + "</section>";
    bind("exit", home);
    return;
  }
  $("home").innerHTML =
    "<section><h2>Review before saving</h2>" +
    "<p>Confirm the source, revision and field mapping before importing " + esc(d.preview.schema) + ".</p>" +
    mappingNote(d.mapping) + (d.expense ? expenseView(d.expense) : "") + evidence(d.preview) +
    row(
      btn("accept", "Import assessment", "primary"),
      btn("cancel", "Cancel"),
    ) +
    "<small>Consent expires in five minutes. Matching evidence reopens the saved project.</small></section>";
  bind("accept", async () => show(await call("accept", { token: d.token })));
  bind("cancel", async () => {
    await call("cancel", { token: d.token });
    $("home").innerHTML =
      "<p>Cancelled. No assessment saved. You can close this tab.</p>";
    if (!d.direct) await home();
  });
}
function inputs() {
  let x = {};
  for (const k of Object.keys(current.plan.labels)) {
    const f = $("f-" + k);
    if (f.disabled) continue;
    if (!f.validity.valid) throw Error(current.plan.labels[k] + " · " + f.validationMessage);
    if (f.type === "checkbox") x[k] = f.checked;
    else if (f.value !== "")
      x[k] = f.type === "number" ? f.valueAsNumber : f.value;
  }
  const projected = $("unitProjection");
  if (projected.value !== "") {
    if (!projected.validity.valid) throw Error("Enter a nonnegative projected cost.");
    x.projected_unit_usd = projected.valueAsNumber;
  }
  if ($("mix")?.value) x.mix = $("mix").value;
  const roles = values("roles");
  if (roles.length) x.roles = roles;
  const exclusions = Object.fromEntries([...$("exclude").querySelectorAll("input")].filter(f => f.value)
    .map(f => [f.dataset.exclude, f.value]));
  if (Object.keys(exclusions).length) x.exclusions = exclusions;
  return x;
}
function fields(obj) {
  const selector = obj.plan.mixes?.length ?
    '<label>Validated workload mix<select id="mix"><option value="">Measured mix</option>' +
    obj.plan.mixes.map(k => '<option value="' + esc(k) + '"' +
      (obj.inputs.mix === k ? " selected" : "") + '>' + esc(k) + '</option>').join("") +
    '</select></label>' : "";
  return selector + '<label>Optional projection · proposed USD per accepted answer<input id="unitProjection" type="number" step="any" min="0" max="1000000000000" value="' +
    esc(obj.inputs.projected_unit_usd ?? "") + '"><small>Withholds advice until Optimizer rechecks ranking.</small></label>' +
    entries(obj.plan.labels)
    .map(([k, v]) => {
      let flag = ["confirmed", "current"].includes(k),
        value = obj.inputs[k];
      const limits = k === "source" ? 'maxlength="120"' :
        k === "as_of" ? "" : ["months", "start", "volume"].includes(k) ?
          'min="1" step="1" max="' + (k === "volume" ? 1e12 : 1200) + '"' :
          'min="0" max="1000000000000" step="any"';
      return (
        '<label class="' +
        (flag ? "check" : "") +
        '">' +
        esc(v) +
        '<input id="f-' +
        k +
        '" ' +
        (flag
          ? 'type="checkbox" ' + (value === true ? "checked" : "")
          : 'type="' +
            (k === "source" ? "text" : k === "as_of" ? "date" : "number") +
            '" ' + limits + ' value="' +
            esc(value ?? "") +
            '"') +
        "></label>"
      );
    })
    .join("");
}
function gaps(checks) {
  const supplied = checks.filter(i => ["imported", "measured"].includes(i.status));
  const upstream = checks.filter(i => ["failed", "stale"].includes(i.status));
  const missing = checks.filter(i => i.reason && !upstream.includes(i));
  const locked = upstream.some(i => i.status === "failed");
  const summary = $("nextAction");
  summary.hidden = locked || !(missing.length || upstream.length);
  $("calculate").disabled = !!(upstream.length + missing.length);
  const links = items => items.map(i => {
    const target = i.field === "ledger" ? "ledger" : $("f-" + i.field) ? "f-" + i.field : "proof";
    return '<li><a href="#' + target + '">' + esc(i.unit) + "</a> · " +
      esc(i.reason) + "<small>Source " + esc(i.source || "required") +
      " · revision " + esc(i.revision.slice(0, 12)) + "</small></li>";
  }).join("");
  $("missing").innerHTML =
    "<h3>Supplied evidence</h3><p>" + supplied.map(i => esc(i.unit)).join(" · ") + "</p>" +
    (upstream.length ? '<div class="warn"><strong>Upstream blockers</strong><ul>' +
      links(upstream) + "</ul>" + up + "</div>" : "") +
    (!locked && missing.length ? "<h3>Missing economic inputs and confirmations</h3>" +
      "<p>Blank means unknown. Enter zero only when the item costs nothing.</p><ul>" +
      links(missing.slice(0, 1)) + "</ul>" +
      (missing.length > 1 ? "<details><summary>Show " + (missing.length - 1) +
        " more items</summary><ul>" + links(missing.slice(1)) + "</ul></details>" : "") : "") +
    (!upstream.length && !missing.length ?
      '<p class="good">All required inputs supplied. Ready for a local calculation.</p>' : "");
  $("missing").innerHTML +=
    (missing.length || upstream.length ? '<button id="nextGap">Go to first unresolved item</button>' : "") +

    "<details><summary>Readiness and sources</summary>" +
    table(
      ["Item", "Status", "Source", "Revision", "Action"],
      checks.map((i) => [
        i.unit,
        i.status,
        i.source,
        i.revision.slice(0, 12),
        i.action,
      ]),
    ) +
    "</details>";
  bind("nextAction", () => $("nextGap")?.click());
  bind("nextGap", () => $("missing").querySelector('a[href^="#"]')?.click());
  $("missing").querySelectorAll('a[href^="#"]').forEach(a => a.onclick = e => {
    e.preventDefault();
    const field = $(a.hash.slice(1));
    if (field.id === "proof") field.open = true;
    if (field.id === "ledger") $("billing").open = true;
    field.scrollIntoView({block: "center"});
    (field.id === "proof" ? field.querySelector("summary") : field).focus();
  });

}
function waterfall(r, b, v) {
  const n = r.assumptions.months - r.assumptions.start + 1;
  const values = entries(v.waterfall);
  let subtotal = 0,
    items = values.map(([k, y]) => {
      let start = subtotal;
      subtotal += y;
      return [k, y, start, subtotal];
    });
  items.push(["Net benefit", v.net, 0, v.net]);
  const scale = Math.max(1, ...items.map((x) => Math.abs(x[3])));
  return (
    "<h3>Cost waterfall · " +
    n +
    " active months · USD</h3><p>Teal adds value. Amber reduces it. Each step starts at the previous subtotal.</p>" +
    items
      .map(
        ([k, y, a, z]) =>
          '<div class="bridge"><a href="#basis-' + esc(b) + '">' +
          esc(k) +
          " · " +
          money(y) +
          '</a><div><i style="left:' +
          (50 + (49 * Math.min(a, z)) / scale) +
          "%;width:" +
          (49 * Math.abs(y)) / scale +
          "%;background:" +
          (y < 0 ? "#b85212" : "#04766a") +
          '"></i></div></div>',
      )
      .join("") +
    '<details><summary id="basis-'+esc(b)+'">Ledger and sources · '+esc(b)+'</summary>Measured execution from ' +
    esc(r.plan_id) +
    " · Costs from " +
    esc(r.assumptions.source) +
    " on " +
    esc(r.assumptions.as_of) +
    " · Engineering = hours × rate. Test spend excluded. " + esc(r.exclusions.join(" · ")) +
    table(["Explicit exclusion","Reason"],entries(r.assumptions.exclusions||{})) +
    table(
      ["Item", "Change USD", "Running USD"],
      items.map(([k, y, a, z]) => [k, money(y), money(z)]),
    ) +
    "</details>"
  );
}
function series(v) {
  let data = v.series,
    m = Math.max(1, ...data.map((x) => Math.abs(x.cumulative)));
  return (
    "<h3>Cumulative benefit · USD from setup to month " +
    (data.length - 1) +
    '</h3><svg viewBox="0 0 600 160" role="img" aria-label="Cumulative net benefit. Monthly values in the table below."><path d="M0 80 H600" stroke="#62778a" stroke-dasharray="5 4"/><polyline fill="none" stroke="#057569" stroke-width="3" points="' +
    data
      .map(
        (x) =>
          (x.month * 598) / (data.length - 1) +
          1 +
          "," +
          (80 - (75 * x.cumulative) / m),
      )
      .join(" ") +
    '"/></svg><small>Dashed line = break-even. Month 0 = setup.</small><details><summary>Monthly values</summary>' +
    table(
      ["Month", "Alternative USD", "Proposed USD", "Cumulative USD"],
      data.map((x) => [
        x.month,
        money(x.baseline),
        money(x.proposed),
        money(x.cumulative),
      ]),
    ) +
    "</details>"
  );
}
function compareScenarios(prior, now, changes, label = "Pinned") {
  const rows = [[label, prior], ["Current", now]];
  return (changes.length ? table(["Input", label, "Now"],
    changes.map(x => [current.plan.labels[x.field] || x.field, x.before, x.after])) :
    "<p>Same financial inputs.</p>") +
    table(["Scenario", "Decision", "Quality", "Setup USD", "Upkeep / month", "Gaps"],
      rows.map(([name, r]) => [name, r.status, r.technical, money(r.investment), money(r.monthly),
        r.checks.filter(c => c.reason).map(c => c.field).join(", ") || "None"])) +
    table(["Scenario", "Compared with", "Proposed USD / accepted", "Monthly net", "Sustained payback", "Lifetime net"],
      rows.flatMap(([name,r]) => entries(r.comparisons).map(([k,c]) =>
        [name, k, money(r.units[r.candidate]), money(c.monthly_net), c.sustained ?? c.recovery, money(c.net)]))) +
    "<p>Same validation cases. Future demand, costs and coverage may change. Check the measured sample under final grades.</p>";
}

let selected = {};
function select(id, label, values, initial, all=false) {
  return '<label>' + esc(label) + '<select id="' + id + '">' +
    (all ? '<option value="">All</option>' : '') +
    values.map(v => '<option value="' + esc(v) + '"' + (v===initial?' selected':'') + '>' + esc(v) + '</option>').join("") +
    '</select></label>';
}
function reviewControls(obj) {
  const s = obj.plan.scope;
  const filters = select("split","Phase",["selection","holdout"],selected.split,true) +
    select("plan","Plan",Object.keys(s.plans),selected.plan,true) +
    select("group","Class",Object.keys(s.groups),selected.group,true) +
    select("stage","Stage",Object.keys(s.stages),selected.stage,true) +
    '<label>Exact case ID<input id="case" value="' + esc(selected.case||"") + '"></label>';
  return '<div class="grid">' + filters + '</div>' + btn("inspect","Inspect recorded attempts") +
    '<div id="attempts" role="status"></div></details></section>' +
    '<section><details id="return"><summary>Request a recheck or compare nominations</summary>' +
    '<p>Use Recompute for cost edits. Technical changes require fresh validation. This file identifies the original evidence and changed fact. It cannot run tests.</p>' +
    select("reason","What changed?",["deployment","classification","quality","price","workload","prompt"]) +
    btn("request","Download recheck request") +
    '<p>Open the original in Routing Optimizer, review the reference and obtain fresh holdout results. Import the revised nomination separately. Open either saved assessment to compare.</p>' +
    btn("peers","Find saved nominations") + '<div id="peersList"></div><div id="revision" role="status"></div></details></section>';
}
function bindReview(obj) {
  let generation = 0;
  const keys = ["split","plan","group","stage","case"];
  function filters() {
    return Object.fromEntries(keys.map(k=>[k,$(k).value]));
  }
  for (const k of keys) $(k).oninput = () => {
    generation++;
    selected = {...selected,...filters()};
    $("attempts").textContent = "Inspect to refresh results";
  };
  async function trace(offset=0) {
    const token = ++generation;
    $("attempts").textContent = "Reading verified attempts…";
    const a = await call("trace",{filters:filters(),offset});
    if (token!==generation || current!==obj) return;
    $("attempts").innerHTML = '<h3>' + a.total + ' attempts · page ' + (1+offset/50) +
      '</h3><p>Group denominators include all stages and cases. Test grading costs are excluded. Entry observation and independent reference are separate.</p>' +
      table(["Phase","Plan","Class","Accepted / tested","Group USD","USD / accepted"],
        a.denominators.map(v=>[v.split,v.plan,v.group,v.accepted+" / "+v.cases,money(v.usd),money(v.per_accepted)])) +
      '<p>Shared entry observations on this page. Count each once across variants. An included charge stays on its attempt.</p>' +
      table(["Observation","Entry label","Default reason","Reference","Cohort","USD","Time"],
        entries(a.entries).map(([k,e])=>[k,e.label,e.reason,e.reference,e.cohort,e.basis==="included"?"Included":money(e.usd),e.at])) +
      table(["Case","Plan","Class","Observation","Stage","Occurrence","Approved","Observed","Kind","Fallback after","Attempt","Status","Included in","Basis","USD","Input tokens","Output tokens","ms","Source","Observed at","Final score","Accepted","Failed checks"],
        a.rows.map(v=>[v.case,v.plan,v.group,v.entry,v.stage,v.occurrence,v.approved,v.deployment,v.kind,v.fallback_reason,v.attempt,
          v.status,v.included_in,v.basis,money(v.usd),v.input_tokens,v.output_tokens,v.ms,v.source,v.observed_at,v.score,v.accepted,v.failures.join(", ")])) +
      (offset ? btn("prevPage","Previous 50"):"") + (a.total>offset+50?btn("nextPage","Next 50"):"");
    bind("prevPage",()=>trace(offset-50));
    bind("nextPage",()=>trace(offset+50));
    if (offset) $("attempts").querySelector(".scroll").focus();
  }
  bind("inspect",()=>trace());
  obj.plan.groups.filter(g=>g.split==="holdout").forEach((g,i)=>bind("drill"+i,async()=>{
    $("proof").open=true;
    for(const k of keys) $(k).value = g[k] || "";
    selected = {...selected,...filters()};
    $("inspect").focus();
    await trace();
  }));
  bind("request",async()=>download(await call("request",{reason:$("reason").value}),"routing-recheck.json"));
  bind("peers",async()=>{
    $("revision").textContent="";
    const peers=(await call("list")).projects.filter(p=>p.id!==obj.id);
    if (obj!==current) return;
    $("peersList").innerHTML=peers.length ? select("peer","Compare with saved ID",peers.map(p=>p.id))+
      btn("versions","Compare nominations") : "<p>Import a second nomination first.</p>";
    bind("versions",async()=>{
      if (dirty) throw Error("Save changes before comparing");
      const peer=peers.find(p=>p.id===$("peer").value);
      $("revision").textContent="Checking both nominations…";
      const v=await call("compare_plans",{other:peer.id,other_rev:peer.rev});
      if (dirty || current!==obj || peer.id!==$("peer").value) return;
      const both=[v.original,v.revised];
      $("revision").innerHTML=(v.blockers.length ? '<p class="warn">Comparison held · '+esc(v.blockers.join(", "))+'</p>' :
        "<p>Second minus open · net benefit vs current "+money(v.difference)+"</p>")+
        table(["ID","Application","Revision","Classifier","Plan","Technical","Execution USD / accepted","Setup","Upkeep","Decision","Net vs current"],
          both.map(r=>[r.id,r.application,r.revision,r.classifier,r.plan,r.quality,money(r.grades?.usd_per_accepted),
             money(r.setup),money(r.monthly),r.verdict,money(r.net)]))+
        table(["Assessment","Class","Binding","Deployment","Score","Accepted","p95 ms"],
          both.flatMap((r,i)=>entries(r.mapping||{}).flatMap(([g,m])=>entries(m).map(([k,y])=>{
            const e=r.grades?.groups[g];
            return [i?"Second":"Open",g,k,y,e?.score,e?.accepted,e?.p95_ms];
          }))));
    });
    if ($("peer")) $("peer").onchange=()=>{$("revision").textContent="";};
  });
}
function sensitivityView(r) {
  if (!r.costs) return "";
  const axes=["volume","integration","maintenance","support","evaluation","reevaluation","monitoring","rework"];
  if (!r.assumptions.roles?.length) axes.push("rate","hours");
  if (current.plan.mixes.length) axes.push("mix");
  return '<details id="what"><summary>What would reverse this decision?</summary><p>Change one input over '+
    r.assumptions.months+' months. Positive net favours '+esc(r.candidate)+'. Only supplied points are evaluated.</p>' +
    select("against","Compare against",Object.keys(r.comparisons),selected.against||r.incumbent)+
    select("axis","Input",axes.filter(k=>!r.assumptions.exclusions?.[k])) +
    '<label><span id="units"></span><input id="points" placeholder="Comma-separated values"></label>' +
    btn("explore","Evaluate points") + '<div id="curve" role="status"></div>' +
    '<details><summary>Monthly projection</summary><p>Supply one row per consecutive month. Enter both prices in USD per accepted answer. Before launch give the same current price twice and zero upkeep. Replace proposed monthly upkeep in full. Enter only extra release and requalification costs. Setup and comparator upkeep remain as saved.</p>' +
    '<div id="calendar"></div>' + btn("addMonth","Add month") + btn("computeMonths","Project schedule") +
    '<div id="timeline" role="status"></div></details></details>';
}
function bindSensitivity(obj) {
  if (!$("what")) return;
  let token=0;
  function clear(){
    token++;
    $("curve").textContent=$("timeline").textContent="";
    selected.against=$("against").value;
    const k=$("axis").value;
    $("units").textContent=k==="mix" ? "Validated names · "+obj.plan.mixes.join(", ") : obj.plan.labels[k];
  }
  for(const k of ["against","points","calendar"]) $(k).oninput=clear;
  $("axis").oninput=()=>{$("points").value="";clear();};
  clear();
  bind("explore",async()=>{
    clear();
    const version=token, axis=$("axis").value, baseline=$("against").value;
    const points=$("points").value.split(",").map(v=>v.trim()).filter(Boolean).map(v=>axis==="mix"?v:Number(v));
    if(axis!=="mix" && !points.every(Number.isFinite)) throw Error("Use finite numeric scenario points");
    const v=await call("sensitivity",{axis,baseline,points});
    if(version!==token || obj!==current || dirty) return;
    const rows=v.rows, rank=[...rows].sort((a,b)=>Math.abs(b.shift)-Math.abs(a.shift));
    const max=Math.max(1,...rows.map(x=>Math.abs(x.net)));
    $("curve").innerHTML='<p>Break-even before cent rounding · '+
      (v.threshold==null ? "No continuous threshold" : esc(v.threshold)+" · "+v.direction+" favours the proposal")+
      '</p><p>Net USD against '+esc(baseline)+' · centre line is zero. Gaps between points are untested.</p>'+
      rows.map((x,i)=>'<div class="bridge"><span>'+esc(x.value??"Measured mix")+(x.current?" · current":"")+" · "+money(x.net)+
        '</span><div><i style="left:'+(50+Math.min(0,48*x.net/max))+'%;width:'+Math.abs(48*x.net/max)+'%;background:'+
        (x.net<0?"#b85212":"#04766a")+'"></i></div>'+btn("point"+i,"Inspect "+(x.value??"measured mix"))+"</div>").join("")+
      table(["Value","Preferred","Verdict","Net USD","First recovery","Sustained month"],rows.map(x=>[x.value??"Measured mix",x.winner,x.verdict,
        money(x.net),x.first??"Never",x.sustained??"Never"]))+
      line("Ranked change from saved net · magnitude USD",rank.map(x=>[(x.value??"Measured mix")+(x.shift<0?" · decrease":" · increase"),Math.abs(x.shift)]))+
      '<div id="point"></div>';
    rows.forEach((x,i)=>bind("point"+i,()=>{
      $("point").innerHTML="<h3>"+esc(axis)+" · "+esc(x.value??"Measured mix")+"</h3>"+
        table(["Input","Value"],entries(x.assumptions).map(([k,y])=>[k,typeof y==="object"?JSON.stringify(y):y]))+
        (x.weights ? table(["Class","Share"],entries(x.weights)) : "")+
        table(["Eligible plan","USD / accepted"],entries(x.units).map(([k,y])=>[k,money(y)]))+
        table(["Cost","Setup USD","Monthly USD"],[...entries(x.setup).map(([k,y])=>[k,money(y),null]),
          ...entries(x.upkeep).map(([k,y])=>[k,null,money(y)])]) + series(x) +
        '<label>Scenario ID<input id="pointName"></label>'+btn("savePoint","Save as scenario");
      bind("savePoint",async()=>{
        const next=await call("fork",{inputs:x.assumptions,name:$("pointName").value});
        if (current===obj && !dirty) show(next);
      });
      $("point").querySelector(".scroll").focus();
    }));
  });
  bind("addMonth",()=>{
    clear();
    addLine("calendar",itemInput("date","Month date","date")+
      entries({volume:"Accepted answers",baseline:"Comparator price",proposed:"Proposed price",upkeep:"Upkeep USD",release:"Extra release USD",recheck:"Extra requalification USD"})
      .map(([k,label])=>itemInput(k,label,"number")).join(""),clear);
  });
  bind("computeMonths",async()=>{
    clear();
    const version=token;
    const a=await call("calendar",{baseline:$("against").value,months:values("calendar")});
    if(version!==token || obj!==current || dirty) return;
    $("timeline").innerHTML="<p>"+esc(a.status)+"</p>"+tiles({"Net USD":money(a.net),"First recovery":a.first_payback??"Never",
      "Reversal":a.reversal_month??"None","Sustained recovery":a.sustained_payback??"Never"})+series(a)+btn("scheduleFile","Download projection");
    bind("scheduleFile",()=>download(a,"monthly-projection.json"));
  });
}

function dashboard(obj) {
  const r = obj.result,
    p = obj.pinned;
  let s =
    '<section><div class="over">Investment review · forecast only</div><h2>' +
    esc(r.status) +
    "</h2><p>" +
    esc(r.next) +
    "</p>";
  if (r.projection) s += tiles({"Projected net vs incumbent": money(r.projection.projected_net),
    "Net at measured prices": money(r.projection.measured_basis_net)}) + "<p>" + up + "</p>";
  if (r.policy) s += table(["Forecast mix","Share"],entries(r.policy.weights).map(([g,w])=>[g,(w*100).toFixed(2)+"%"]));
  if (r.incremental) {
    const i = r.incremental;
    s += "<h3>Proposed plan · net benefit over the supplied horizon</h3>" +
      tiles({"Against current": money(i.versus_current),
        "Against global fixed": i.versus_fixed == null ? "Same plan" : money(i.versus_fixed),
        "Lowest-cost fixed alternative": i.simpler_plan ?? "None"}) +
      "<p>" + esc(i.classification) + " Compare each difference separately.</p>" +
      table(["Plan", "Separate entry USD / accepted"], entries(r.execution).map(([k,v]) =>
        [k, v.classification == null ? "Included in bill" : money(v.classification)]));
  }
  if (r.costs)
    s +=
      tiles({
        "Preferred plan": r.preferred,
        "Next best": r.runner_up,
        Advantage: money(r.advantage),
      }) +
      "<p>" +
      esc(r.reason) +
      "</p>" +
      table(
        [
          "Plan",
          "USD / accepted",
          "Total USD over " + r.assumptions.months + " months",
          "Extra vs preferred",
        ],
        entries(r.costs).map(([k, v]) => [
          k,
          money(r.units[k]),
          money(v),
          money(r.savings[k]),
        ]),
      );
  if (p && p.preferred && r.preferred && p.preferred!==r.preferred)
    s += '<p class="warn">Decision changed · '+esc(p.preferred)+' → '+esc(r.preferred)+
      ' · '+esc(obj.changes.map(c=>obj.plan.labels[c.field]||c.field).join(", ")||"Reconciled evidence")+'</p>';
  if (r.costs) {
    const roles=[["Current",r.incumbent],["Best global fixed",r.fixed],["Proposed",r.candidate]];
    s += "<h3>How the alternatives compare</h3><p>Each row is a complete option. Repeated plan names share the same costs. Upkeep includes only incremental work.</p>"+
      table(["Role","Plan","Setup USD","Monthly upkeep","Total USD","Saving vs previous"],
      roles.map(([role,k],i)=>[role,k,money(k===r.candidate?r.investment:r.comparisons[k]?.baseline_setup),
        money(k===r.candidate?r.monthly:r.comparisons[k]?.baseline_monthly),money(r.costs[k]),
        i?money(r.costs[roles[i-1][1]]-r.costs[k]):"—"])) +
      "<h3>Trace the validation results</h3>" +
      obj.plan.groups.filter(g=>g.split==="holdout").map((g,i)=>btn("drill"+i,
        g.plan+" · "+g.group+" · "+g.accepted+"/"+g.cases+" · "+money(g.per_accepted)+" per accepted")).join("")+
      sensitivityView(r);
  }
  if (p) s += "<h3>Changes since pin</h3>" + compareScenarios(p, r, obj.changes);
  return (
    s +
    entries(r.comparisons)
      .map(([b, v]) => {
        let old = p?.comparisons[b];
        return (
          "<h2>" +
          esc(r.candidate) +
          " compared with " +
          esc(b) +
          " · " +
          r.assumptions.months +
          " months</h2>" +
          tiles({
            Investment: money(r.investment),
            "Execution saved / active month": money(v.gross),
            "After upkeep / active month": money(v.monthly_net),
            "Net over life": money(v.net),
            "First recovery": v.first ?? v.recovery,
            "Sustained recovery": v.sustained ?? v.recovery,
            "Break-even answers / month": v.break_even_volume,
          }) +
          (old
            ? table(
                [
                  "Scenario",
                  "Monthly net",
                  "Sustained recovery",
                  "Lifetime net",
                ],
                [
                  [
                    "Pinned",
                    money(old.monthly_net),
                    old.sustained ?? old.recovery,
                    money(old.net),
                  ],
                  [
                    "Current",
                    money(v.monthly_net),
                    v.sustained ?? v.recovery,
                    money(v.net),
                  ],
                ],
              )
            : "") +
          waterfall(r, b, v) +
          series(v)
        );
      })
      .join("") +
    "</section>"
  );
}
function show(obj) {
  if (current?.id !== obj.id) selected = {};
  current = obj;
  dirty = false;
  seq++;
  $("home").innerHTML = row(
    btn("back", "All assessments"),
    esc(obj.title) + " · v" + obj.rev + " · " + esc(obj.id.slice(0, 12)),
  );
  $("view").innerHTML =
    '<section><div class="over">Technical result · ' +
    esc(obj.result.technical) +
    "</div><h2>" +
    esc(obj.plan.scope.incumbent) +
    " → " +
    esc(obj.result.candidate) +
    '</h2><p>' + esc(obj.plan.scope.application) + " · " + esc(obj.plan.scope.revision) +
    " · " + esc(obj.plan.scope.source) + '</p><details id="proof"><summary>Review assignments, test costs and final grades</summary>' +
    mappingNote(obj.mapping) + evidence(obj.plan) +
    reviewControls(obj) + '<div id="dash">' +
    dashboard(obj) +
    '</div>' + ledgerView(obj) + '<section><div role="status" id="missing"></div><div id="economics"><h2>What would change if you adopted this plan?</h2><p>Enter only new costs in USD. Leave out past test spend, unchanged shared costs and charges already in execution. Use an opaque source ID without spaces. Setup is paid in month 0. Recurring costs start with benefits.</p><div class="grid" id="fields">' +
    fields(obj) +
    '</div><h3>Engineering effort by role</h3><p>Use this table in place of the single engineering rate.</p><div id="roles"></div>' +
    btn("addRole", "Add role") +
    '<details><summary>Exclude unchanged costs with a reason</summary><div id="exclude" class="grid"></div></details>' +
    row(
      btn("calculate", "Calculate investment benefit", "primary"),
      btn("nextAction", "Resolve missing input"),
      btn("again", "Recompute"),
      btn("pin", "Pin current scenario"),
      obj.pinned ? btn("restore", "Restore pinned") : "",
    ) +
    '<label>Scenario ID (optional)<input id="name"></label>' +
    row(
      btn("save", "Save as"),
      btn("fork", "Duplicate scenario"),
      obj.history.length > 1 ? btn("undo", "Undo last save") : "",
      '<select aria-label="Saved versions" id="hist">' +
        obj.history
          .map(
            (n, i) =>
              '<option value="' +
              i +
              '">' +
              (i + 1) +
              " · " +
              esc(n) +
              "</option>",
          )
          .join("") +
        "</select>",
      obj.history.length ? btn("restoreHistory", "Restore version") + btn("compare", "Compare version") : "",
    ) +
    '<div id="comparison"></div><p id="draftState" role="status">Saved · revision ' + obj.rev + '</p>' +
    "<p>Volume and labour rate edits are local forecasts. Changed model, tariff, quality rule or workload beyond the approved mix? Clear the evidence checkbox and save. " +
    up +
    '</p></div></section><section id="reports"><h2>Share a decision</h2>' +
    btn("report", "Preview report") +
    '<div id="out"></div></section>';
  clearTimeout(timer);
  const diagnostic = obj.result.checks.some(i => i.status === "failed");
  $("economics").hidden = diagnostic;
  $("proof").open = diagnostic;
  roleEditor(obj);
  bindLedger();
  gaps(obj.result.checks);
  $("fields").oninput = () => {
    const start = $("f-start"), months = $("f-months");
    start.setCustomValidity(start.valueAsNumber > months.valueAsNumber ?
      "First benefit must fall within remaining life" : "");
    dirty = true;
    $("revision").textContent = "";
    $("draftState").textContent = "Unsaved changes";
    $("comparison").innerHTML = "";
    if ($("compare")) $("compare").disabled = true;
    const order = ++seq;
    clearTimeout(timer);
    $("dash").innerHTML =
      '<p class="warn">Edits pending. Previous investment result hidden.</p>';
    $("out").innerHTML = "";
    $("report").disabled = true;
    $("calculate").disabled = true;
    timer = setTimeout(async () => {
      try {
        let c = await call("check", { inputs: inputs() });
        if (order === seq) gaps(c);
      } catch (e) {
        if (order === seq) $("missing").textContent = e.message;
      }
    }, 150);
  };
  bind("back", () => leave() && home());
  for (const a of document.querySelectorAll(".bridge a")) a.onclick = e=>{
    e.preventDefault();
    const summary=$(a.getAttribute("href").slice(1));
    summary.parentElement.open=true;
    summary.focus();
  };
  bindReview(obj);
  bindSensitivity(obj);
  for (let [id, op] of entries({
    save: "save",
    fork: "fork",
    pin: "pin",
    calculate: "recompute",
    again: "recompute",
  }))
    bind(id, async () => {
      let old = seq;
      const response = await call(op, {
        inputs: inputs(),
        name: $("name").value,
      });
      if (old !== seq)
        throw Error("View changed during save. Reopen the assessment.");
      show(response);
      if (op === "recompute" && $("nextGap")) $("nextGap").click();
      else $("dash").scrollIntoView();
    });
  bind("compare", async () => {
    const old = seq, index = Number($("hist").value);
    const v = await call("compare", {index});
    if (old !== seq || index !== Number($("hist").value)) return;
    $("comparison").innerHTML = "<h3>Saved forecast · " + esc(v.created) + "</h3>" +
      compareScenarios(v.saved, obj.result, v.changes, obj.history[index]);
  });
  $("hist").onchange = () => { $("comparison").innerHTML = ""; };
  for (let [id, index] of [
    ["undo", null],
    ["restore", "pin"],
    ["restoreHistory", null],
  ])
    bind(id, async () => {
      if (!leave()) return;
      const old = seq;
      const response = await call(id === "undo" ? "undo" : "restore", {
        index: index ?? Number($("hist").value)
      });
      if (old === seq) show(response);
    });
  bind("report", async () => {
    let old = seq,
      d = await call("report");
    if (old !== seq) return;
    $("out").innerHTML =
      "<p>v" +
      obj.rev +
      " · " +
      esc(obj.plan.scope.as_of) +
      " · Current " +
      (obj.pinned ? "and pinned" : "") +
      " · Opaque IDs and financial inputs included. No raw application records. Review before sharing.</p>" +
      '<p>Forecast only · ' + esc(JSON.parse(d.json).uncertainty) + '</p>' +
      dashboard(obj) +
      row(
        btn("html", "Export decision report"),
        btn("json", "Save JSON"),
        btn("csv", "Save financial CSV"),
        btn("close", "Cancel"),
      );
    bind("close", () => {
      $("out").innerHTML = "";
    });
    $("out").insertAdjacentHTML("beforeend", '<p id="saveStatus" role="status"></p>');
    const files = {html: "text/html", json: "application/json;charset=utf-8", csv: "text/csv"};
    for (const [format, type] of entries(files)) bind(format, async () => {
      const msg = $("saveStatus");
      msg.textContent = "";
      if (old !== seq || dirty) throw Error("Preview this revision again.");
      const name = "decision-v" + obj.rev + "." + format;
      try {
        const handle = window.showSaveFilePicker && navigator.userActivation?.isActive
          ? await window.showSaveFilePicker({suggestedName: name}) : null;
        const check = await call("report");
        if (old !== seq || dirty || !$("saveStatus") || msg !== $("saveStatus") || check[format] !== d[format])
          throw Error("Reopen the current revision before export.");
        if (handle) {
          const stream = await handle.createWritable();
          try {
            await stream.write(d[format]);
            await stream.close();
          } catch (e) {
            await stream.abort().catch(() => {});
            throw e;
          }
          msg.textContent = "Saved revision " + obj.rev;
        } else {
          download(d[format], name, type);
          msg.textContent = "Download requested. Check your browser for completion.";
        }
      } catch (e) {
        msg.textContent = e.name === "AbortError" ? "Cancelled" : "Could not save. Reopen or retry.";
      }
    });
  });
  window.scrollTo(0, 0);
}
home().catch(fail);
