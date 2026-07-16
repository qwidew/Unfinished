/* AID Console — 前端逻辑 */

let currentRunId = null;
let pollTimer = null;

/* === 初始化 === */
window.onload = async function () {
  await loadProblems();
  pollRuns();
};

async function loadProblems() {
  try {
    const r = await fetch("/api/problems");
    const data = await r.json();
    const sel = document.getElementById("problem-select");
    sel.innerHTML =
      '<option value="">— 选择问题 —</option>' +
      data
        .map(
          (p) =>
            `<option value="${p.name}">${p.name} (${p.class}, ${p.test_count} tests)</option>`
        )
        .join("");
    sel.onchange = function () {
      document.getElementById("log-area").innerHTML =
        '<span class="dim">已选择: ' + this.value + "</span>";
    };
  } catch (e) {
    document.getElementById("problem-select").innerHTML =
      '<option value="">加载失败</option>';
  }
}

/* === Tab 切换 === */
window.switchTab = function (el, id) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
  el.classList.add("active");
  document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
  document.getElementById(id).classList.add("active");
};

/* === 运行 AID === */
window.runAID = async function () {
  const prob = document.getElementById("problem-select").value;
  if (!prob) {
    document.getElementById("log-area").innerHTML =
      '<span class="err">请先选择问题</span>';
    return;
  }

  const k = document.getElementById("input-k").value;
  const n = document.getElementById("input-n").value;
  const output = document.getElementById("input-output").value.trim();
  const btn = document.getElementById("btn-run");
  btn.disabled = true;
  btn.textContent = "⏳ 运行中...";

  try {
    const body = { problem: prob, k: parseInt(k), inputs: parseInt(n) };
    if (output) body.output_path = output;
    const r = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await r.json();
    currentRunId = data.run_id;
    document.getElementById("log-area").innerHTML =
      '<span class="em">🚀 ' + data.run_id + " 已启动</span>";
    switchTab(document.querySelector(".tab"), "tab-log");
  } catch (e) {
    document.getElementById("log-area").innerHTML =
      '<span class="err">❌ 启动失败: ' + e.message + "</span>";
  }
  btn.disabled = false;
  btn.textContent = "▶ 运行";
};

/* === 全跑 === */
window.runAll = async function () {
  const k = document.getElementById("input-k").value;
  const n = document.getElementById("input-n").value;
  const output = document.getElementById("input-output").value.trim();
  const btn = document.getElementById("btn-run-all");
  btn.disabled = true;
  btn.textContent = "⏳ 全跑中...";
  document.getElementById("log-area").innerHTML = '<span class="em">🚀 启动批量运行...</span>';

  try {
    const body = { k: parseInt(k), inputs: parseInt(n) };
    if (output) body.output_path = output;
    const r = await fetch("/api/run-all", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await r.json();
    currentRunId = data.run_id;
    switchTab(document.querySelector(".tab"), "tab-log");
  } catch (e) {
    document.getElementById("log-area").innerHTML = '<span class="err">❌ 启动失败: ' + e.message + '</span>';
  }
  btn.disabled = false;
  btn.textContent = "▶▶ 全跑";
};

/* === 停止 === */
window.stopRun = async function (runId) {
  if (!confirm("确定停止 " + runId + " 吗？")) return;
  try {
    await fetch("/api/stop/" + runId, { method: "POST" });
  } catch (_) {}
};

/* === 轮询运行状态 === */
function pollRuns() {
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(updateRuns, 1500);
  updateRuns();
}

async function updateRuns() {
  try {
    const r = await fetch("/api/runs");
    const runs = await r.json();

    // 更新运行列表
    const list = document.getElementById("runs-list");
    list.innerHTML =
      runs
        .map(
          (run) =>
            `<div class="run" onclick="selectRun('${run.run_id}')">
              <span class="rid">${run.run_id}</span>
              <span class="prob">${run.display_problem || run.problem}</span>
              <span class="st ${run.status}">${run.status || "?"}</span>
              ${run.status === "running" || run.status === "pending"
                ? `<span class="stop-btn" onclick="event.stopPropagation();stopRun('${run.run_id}')">✕</span>`
                : ""}
            </div>`
        )
        .join("") || '<div class="dim">暂无</div>';

    // 更新当前运行的日志
    if (!currentRunId) return;
    const rr = await fetch("/api/runs/" + currentRunId);
    const run = await rr.json();
    if (run.log) renderLog(run.log);
    if (run.status === "completed" && run.result) renderMetrics(run);
  } catch (_) {}
}

function renderLog(logLines) {
  const el = document.getElementById("log-area");
  el.innerHTML =
    logLines
      .map((l) => {
        const cls = l.startsWith("✅")
          ? "ok"
          : l.startsWith("❌")
          ? "err"
          : l.startsWith("⚠")
          ? "warn"
          : l.startsWith("  ✅")
          ? "ok"
          : l.startsWith("  ❌")
          ? "err"
          : l.startsWith("[") || l.startsWith("#") || l.startsWith("=")
          ? "em"
          : "";
        return cls ? `<span class="${cls}">${esc(l)}</span>` : esc(l);
      })
      .join("\n") + '\n<span class="dim">──</span>';
  el.scrollTop = el.scrollHeight;
}

function renderMetrics(run) {
  // 批量结果走 aggregate
  const agg = run.result.aggregate;
  if (agg) {
    document.getElementById("metrics-area").innerHTML =
      `<div class="metric"><div class="val accent">${pct(agg.compile_success_rate)}</div><div class="lbl">编译成功率</div></div>` +
      `<div class="metric"><div class="val green">${pct(agg.pass_rate)}</div><div class="lbl">通过率</div></div>` +
      `<div class="metric"><div class="val orange">${pct(agg.bug_detection_rate)}</div><div class="lbl">缺陷检测率</div></div>` +
      `<div class="metric"><div class="val" style="color:var(--text)">${pct(agg.line_coverage)}</div><div class="lbl">语句覆盖率</div></div>` +
      `<div class="metric"><div class="val" style="color:var(--text2)">${pct(agg.branch_coverage)}</div><div class="lbl">分支覆盖率</div></div>`;
    document.getElementById("details-area").textContent =
      `【批量结果】${Object.keys(run.result.results || {}).length} 个问题

━ 汇总 (micro avg) ━
编译成功率: ${pct(agg.compile_success_rate)}
通过率:     ${pct(agg.pass_rate)}
缺陷检测率: ${pct(agg.bug_detection_rate)}
语句覆盖率: ${pct(agg.line_coverage)}
分支覆盖率: ${pct(agg.branch_coverage)}`;
    return;
  }

  const f5 = run.result.five_metrics;
  if (!f5) return;
  document.getElementById("metrics-area").innerHTML =
    `<div class="metric"><div class="val accent">${pct(f5.compile_success_rate)}</div><div class="lbl">编译成功率</div></div>` +
    `<div class="metric"><div class="val green">${pct(f5.pass_rate)}</div><div class="lbl">通过率</div></div>` +
    `<div class="metric"><div class="val orange">${pct(f5.bug_detection_rate)}</div><div class="lbl">缺陷检测率</div></div>` +
    `<div class="metric"><div class="val" style="color:var(--text)">${pct(f5.line_coverage)}</div><div class="lbl">语句覆盖率</div></div>` +
    `<div class="metric"><div class="val" style="color:var(--text2)">${pct(f5.branch_coverage)}</div><div class="lbl">分支覆盖率</div></div>`;

  const d = f5.detail || {};
  document.getElementById("details-area").textContent =
    `问题: ${run.problem}
k: ${run.k}, 输入: ${run.n_inputs}

━ 编译成功率 ━
  可编译测试: ${d.compile_total ?? '—'} / ${d.total_tests ?? '—'}
  编译通过: ${d.compile_passed ?? '—'} / ${d.compile_total ?? '—'}

━ 通过率（正确版本） ━
  运行通过: ${d.pass_on_correct ?? '—'} / ${d.compile_passed ?? '—'}

━ 缺陷检测率 ━
  触发缺陷的测试: ${d.bug_detecting_inputs ?? 0} / ${d.compile_passed ?? '—'}
  已知缺陷: ${d.known_bugs ?? 1} 个, 检出: ${d.detected_bugs ?? 0} 个

━ 覆盖率（JaCoCo） ━
  语句覆盖率: ${pct(f5.line_coverage)}
  分支覆盖率: ${pct(f5.branch_coverage)}

--- 变体 ---
通过过滤: ${run.result.n_passed_variants} / ${run.result.n_all_variants}
生成输入: ${run.result.n_inputs}`;
}

window.selectRun = async function (runId) {
  currentRunId = runId;
  const rr = await fetch("/api/runs/" + runId);
  const run = await rr.json();
  if (run.log) renderLog(run.log);
  if (run.result && (run.result.five_metrics || run.result.aggregate)) renderMetrics(run);

  const agg = run.result?.aggregate;
  const f5 = run.result?.five_metrics;
  const m = agg || f5;
  const isRunning = run.status === "running" || run.status === "pending";
  document.getElementById("details-area").textContent =
    `运行: ${run.run_id}\n问题: ${run.problem}\nk: ${run.k}, 输入: ${run.n_inputs}\n状态: ${run.status}${isRunning ? " (点击下方停止)" : ""}\n耗时: ${run.elapsed || "进行中"}s` +
    (m
      ? `\n\n编译成功率: ${pct(m.compile_success_rate)}\n通过率: ${pct(m.pass_rate)}\n缺陷检测率: ${pct(m.bug_detection_rate)}\n语句覆盖率: ${pct(m.line_coverage)}\n分支覆盖率: ${pct(m.branch_coverage)}`
      : "");

  // 停止按钮
  const logArea = document.getElementById("log-area");
  if (isRunning) {
    logArea.innerHTML +=
      '\n<button class="btn btn-stop" onclick="stopRun(\'' + runId + '\')" style="margin-top:8px">🛑 停止 ' + runId + '</button>';
  }
  switchTab(document.querySelector(".tab"), "tab-log");
};

function pct(v) {
  return (v * 100).toFixed(1) + "%";
}
function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
