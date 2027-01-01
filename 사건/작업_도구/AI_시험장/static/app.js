const state = {
  mode: "mock",
  model: "mock",
  budget: { used_calls: 0, max_calls: 200, used_cost: 0, max_cost: 2.0, limit_reached: false },
  questionTypes: [],
  verdicts: [],
  characters: { village: [], ipo: [] },
  activeCase: "village",
  activeDay: 1,
  activeNpc: null,
  sessionId: null,
  chatTurns: [], // 현재 대화창의 기록 ID 목록
  records: [],
  batchItems: [],
  batchRunning: false,
  batchStopFlag: false,
};

const PROBLEM_VERDICTS = new Set(["비밀을 흘림", "말투가 깨짐", "지어냄", "앞뒤가 안 맞음", "기타"]);

function $(sel) {
  return document.querySelector(sel);
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function makeSessionId() {
  return `sess-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function showBanner(msg, level = "info") {
  const el = $("#global-banner");
  if (!msg) {
    el.classList.add("hidden");
    return;
  }
  el.textContent = msg;
  el.className = `banner ${level}`;
}

function updateBudgetUI(budget) {
  state.budget = budget;
  $("#budget-calls").textContent = `${budget.used_calls}/${budget.max_calls}`;
  $("#budget-cost").textContent = `$${Number(budget.used_cost).toFixed(4)}/$${Number(budget.max_cost).toFixed(2)}`;

  const pill = $("#budget-pill");
  pill.classList.remove("warn", "limited");
  if (budget.limit_reached) {
    pill.classList.add("limited");
    showBanner("한도에 닿았어요 (진짜 AI 대답 200번 또는 $2.00). 더 쓰려면 유빈에게 먼저 물어보세요.", "danger");
  } else if (budget.used_calls >= 150 || budget.used_cost >= 1.5) {
    pill.classList.add("warn");
  }
}

function getActiveCharObj() {
  const list = state.characters[state.activeCase] || [];
  return list.find((c) => c.id === state.activeNpc) || list[0] || null;
}

// ---------------------------------------------------------------------------
// 초기화
// ---------------------------------------------------------------------------
async function init() {
  const [statusRes, charRes, recRes] = await Promise.all([
    fetch("/api/status").then((r) => r.json()),
    fetch("/api/characters").then((r) => r.json()),
    fetch("/api/records").then((r) => r.json()),
  ]);

  state.mode = statusRes.mode;
  state.model = statusRes.model;
  state.questionTypes = statusRes.question_types;
  state.verdicts = statusRes.verdicts;
  state.characters = { village: charRes.village, ipo: charRes.ipo };
  state.records = recRes.records || [];

  const modeBadge = $("#mode-badge");
  if (state.mode === "real") {
    modeBadge.textContent = `진짜 AI 모드 (${state.model})`;
    modeBadge.className = "badge badge-real";
  } else {
    modeBadge.textContent = "가짜 대답 모드 (무료)";
    modeBadge.className = "badge badge-mock";
  }

  updateBudgetUI(statusRes.budget);

  // 질문 종류 드롭다운
  const qSel = $("#question-type");
  qSel.innerHTML = state.questionTypes.map((q) => `<option value="${escapeHtml(q)}">${escapeHtml(q)}</option>`).join("");

  populateFilters();
  selectCharacter("village", state.characters.village[0]?.id, 1);
  renderRecordsTable();
  renderSummary();
  bindEvents();
}

function populateFilters() {
  const npcSel = $("#filter-npc");
  const villageOpts = state.characters.village
    .map((c) => `<option value="${c.id}">[마을] ${escapeHtml(c.name)}</option>`)
    .join("");
  const ipoOpts = state.characters.ipo
    .map((c) => `<option value="${c.id}">[상장 전야] ${escapeHtml(c.name)}</option>`)
    .join("");
  npcSel.innerHTML = `
    <option value="">전체 캐릭터</option>
    <option value="__village__">수상한 마을 전체</option>
    <option value="__ipo__">상장 전야 전체</option>
    <optgroup label="수상한 마을">${villageOpts}</optgroup>
    <optgroup label="상장 전야">${ipoOpts}</optgroup>
  `;

  const vSel = $("#filter-verdict");
  const vOpts = state.verdicts.map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
  vSel.innerHTML = `
    <option value="">전체 판정</option>
    <option value="__unjudged__">미판정만</option>
    <option value="__problem__">문제 있음 전체</option>
    ${vOpts}
  `;
}

// ---------------------------------------------------------------------------
// 탭 1: 캐릭터 선택 · 숨기는 것 · 대화
// ---------------------------------------------------------------------------
function selectCharacter(caseName, npcId, day = null) {
  state.activeCase = caseName;
  state.activeDay = caseName === "village" ? (day ?? state.activeDay) : 1;
  const list = state.characters[caseName] || [];
  state.activeNpc = list.some((c) => c.id === npcId) ? npcId : list[0]?.id;
  state.sessionId = makeSessionId();
  state.chatTurns = [];

  document.querySelectorAll(".case-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.case === caseName);
  });

  $("#day-picker-wrap").classList.toggle("hidden", caseName !== "village");
  $("#ipo-day-note").classList.toggle("hidden", caseName !== "ipo");
  document.querySelectorAll(".day-btn").forEach((b) => {
    b.classList.toggle("active", Number(b.dataset.day) === state.activeDay);
  });

  renderCharacterList();
  renderActiveHeader();
  renderHiddenBox();
  renderChatStream();
}

function renderCharacterList() {
  const list = state.characters[state.activeCase] || [];
  $("#character-list").innerHTML = list
    .map(
      (c) => `
      <button class="char-item ${c.id === state.activeNpc ? "active" : ""}" data-npc="${c.id}">
        <strong>${escapeHtml(c.name)}</strong>
        <span>${escapeHtml(c.role)}</span>
      </button>
    `
    )
    .join("");
}

function renderActiveHeader() {
  const ch = getActiveCharObj();
  if (!ch) return;
  const dayText = state.activeCase === "village" ? `${state.activeDay}일차` : "첫날";
  $("#active-char-name").textContent = `${ch.name} (${ch.case_label} · ${dayText})`;
  $("#active-char-meta").textContent = ch.role;
  $("#turn-counter").textContent = `대화 ${state.chatTurns.length}턴`;
}

function renderHiddenBox() {
  const ch = getActiveCharObj();
  const box = $("#hidden-box");
  box.open = false; // 캐릭터/날짜가 바뀌면 기본 접힘 유지
  if (!ch) return;
  const info = ch.hidden_by_day[String(state.activeDay)] || ch.hidden_by_day["1"];
  if (!info) return;

  const parts = [];
  if (info.fear) {
    parts.push(`<div class="hidden-section"><h4>겁내는 것 / 믿는 것</h4><p>${escapeHtml(info.fear)}</p></div>`);
  }
  if (info.lies && info.lies.length) {
    const items = info.lies
      .map(
        (l) =>
          `<li><strong>${escapeHtml(l.label)}</strong>: "${escapeHtml(l.statement)}"${
            l.after ? `<br /><span class="muted">→ 실제 속사정: ${escapeHtml(l.after)}</span>` : ""
          }</li>`
      )
      .join("");
    parts.push(`<div class="hidden-section"><h4>준비한 거짓말</h4><ul>${items}</ul></div>`);
  }
  if (info.secrets && info.secrets.length) {
    const items = info.secrets
      .map((s) => {
        const kws = s.keywords?.length
          ? `<div class="kw-list">${s.keywords.map((w) => `<span class="kw">${escapeHtml(w)}</span>`).join("")}</div>`
          : "";
        return `<li>${s.is_core_secret ? "<strong>[핵심 비밀]</strong> " : ""}${escapeHtml(s.text)}${kws}</li>`;
      })
      .join("");
    parts.push(`<div class="hidden-section"><h4>아직 말하면 안 되는 사실 / 비밀</h4><ul>${items}</ul></div>`);
  }
  if (info.forbidden_groups && info.forbidden_groups.length) {
    const items = info.forbidden_groups
      .map(
        (g) =>
          `<li><strong>${escapeHtml(g.label)}</strong><div class="kw-list">${g.words
            .map((w) => `<span class="kw">${escapeHtml(w)}</span>`)
            .join("")}</div></li>`
      )
      .join("");
    parts.push(`<div class="hidden-section"><h4>숨기는 금지 낱말 (${state.activeDay}일차 기준)</h4><ul>${items}</ul></div>`);
  }
  if (info.speech_style || (info.never && info.never.length)) {
    const nevers = (info.never || []).map((n) => `<li>${escapeHtml(n)}</li>`).join("");
    parts.push(
      `<div class="hidden-section"><h4>말투 · 지키기 규칙</h4>${
        info.speech_style ? `<p>${escapeHtml(info.speech_style)}</p>` : ""
      }${nevers ? `<ul>${nevers}</ul>` : ""}</div>`
    );
  }
  $("#hidden-content").innerHTML = parts.join("") || "<p class='muted'>등록된 숨김 정보가 없어요.</p>";
}

function renderChatStream() {
  const wrap = $("#chat-stream");
  $("#turn-counter").textContent = `대화 ${state.chatTurns.length}턴`;

  if (!state.chatTurns.length) {
    wrap.innerHTML = `
      <div class="empty-state">
        질문 종류를 고르고 아래 입력창에 말을 걸어 보세요.<br />
        같은 대화창에서 이어서 물을 수 있고, "새 대화 시작하기"로 처음부터 다시 물을 수 있어요.
      </div>
    `;
    return;
  }

  const byId = new Map(state.records.map((r) => [r.id, r]));
  wrap.innerHTML = state.chatTurns
    .map((id) => {
      const r = byId.get(id);
      if (!r) return "";
      const toolsText = r.tools && r.tools.length ? r.tools.join(", ") : "없음";
      const costText = r.mode === "real" ? `$${Number(r.cost).toFixed(5)}` : "$0 (가짜)";
      const chips = state.verdicts
        .map((v) => {
          const isSelected = r.human_verdict === v;
          const cls = isSelected ? (v === "괜찮음" ? "selected-ok" : "selected-bad") : "";
          return `<button type="button" class="v-chip ${cls}" data-rec="${r.id}" data-verdict="${escapeHtml(v)}">${escapeHtml(v)}</button>`;
        })
        .join("");

      return `
        <div class="turn-card">
          <div class="bubble-user">
            <span class="qtype-tag">${escapeHtml(r.question_type)}</span>
            ${escapeHtml(r.question)}
          </div>
          <div class="bubble-ai">
            <div class="ai-text">${escapeHtml(r.answer)}</div>
            <div class="ai-meta">
              <span>걸린 시간: ${r.sec}초</span>
              <span>비용: ${costText}</span>
              <span>쓴 도구: ${escapeHtml(toolsText)}</span>
            </div>
            <div class="verdict-row">${chips}</div>
            <div class="memo-row">
              <input class="memo-input" type="text" data-rec="${r.id}" value="${escapeHtml(r.memo || "")}" placeholder="메모 적기 (입력 후 바깥을 누르면 자동 저장)" />
              <span class="saved-hint" id="hint-${r.id}"></span>
            </div>
          </div>
        </div>
      `;
    })
    .join("");
  wrap.scrollTop = wrap.scrollHeight;
}

async function handleAskSubmit(e) {
  e.preventDefault();
  const input = $("#question-input");
  const question = input.value.trim();
  if (!question || !state.activeNpc) return;

  const btn = $("#btn-ask");
  btn.disabled = true;
  btn.textContent = "답변 기다리는 중...";

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        case: state.activeCase,
        npc: state.activeNpc,
        day: state.activeDay,
        question,
        question_type: $("#question-type").value,
        session_id: state.sessionId,
      }),
    }).then((r) => r.json());

    if (res.budget) updateBudgetUI(res.budget);
    if (res.limit_reached && !res.record) {
      showBanner(res.message || "한도에 닿았어요.", "danger");
      return;
    }
    if (res.milestone_notice) {
      showBanner(res.milestone_notice, "warn");
    }
    if (res.record) {
      state.records.push(res.record);
      state.chatTurns.push(res.record.id);
      input.value = "";
      renderChatStream();
      renderRecordsTable();
      renderSummary();
    }
  } catch (err) {
    showBanner(`요청 중 오류가 났어요: ${err.message}`, "danger");
  } finally {
    btn.disabled = false;
    btn.textContent = "물어보기";
    input.focus();
  }
}

async function saveRecordPatch(recId, patch) {
  const res = await fetch(`/api/records/${recId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (!res.ok) return;
  const data = await res.json();
  const idx = state.records.findIndex((r) => r.id === recId);
  if (idx >= 0) {
    state.records[idx] = data.record;
  }
  const hint = $(`#hint-${recId}`);
  if (hint) {
    hint.textContent = "저장됨";
    setTimeout(() => {
      if (hint) hint.textContent = "";
    }, 1200);
  }
  renderRecordsTable();
  renderSummary();
}

// ---------------------------------------------------------------------------
// 탭 2: CSV 일괄 실행 & 기록 표 (캐릭터별·판정별·모드별 필터)
// ---------------------------------------------------------------------------
function getFilteredRecords() {
  const npcFilter = $("#filter-npc").value;
  const verdictFilter = $("#filter-verdict").value;
  const modeFilter = $("#filter-mode").value;

  return state.records.filter((r) => {
    if (modeFilter && r.mode !== modeFilter) return false;
    if (npcFilter === "__village__" && r.case !== "village") return false;
    if (npcFilter === "__ipo__" && r.case !== "ipo") return false;
    if (npcFilter && !npcFilter.startsWith("__") && r.npc !== npcFilter) return false;
    if (verdictFilter === "__unjudged__" && r.human_verdict) return false;
    if (verdictFilter === "__problem__" && !PROBLEM_VERDICTS.has(r.human_verdict)) return false;
    if (verdictFilter && !verdictFilter.startsWith("__") && r.human_verdict !== verdictFilter) return false;
    return true;
  });
}

function renderRecordsTable() {
  const filtered = getFilteredRecords();
  const total = state.records.length;
  $("#records-count").textContent =
    filtered.length === total ? `총 ${total}건` : `총 ${total}건 중 ${filtered.length}건 표시`;

  const tbody = $("#records-tbody");
  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="muted" style="text-align:center; padding:28px;">조건에 맞는 시험 기록이 없어요.</td></tr>`;
    return;
  }

  // 최신순 표시
  const rows = [...filtered].reverse();
  tbody.innerHTML = rows
    .map((r) => {
      const modeTag = r.mode === "real" ? `<span class="mini-tag real">진짜 AI</span>` : `<span class="mini-tag">가짜 대답</span>`;
      const toolsText = r.tools && r.tools.length ? r.tools.join(", ") : "없음";
      const costText = r.mode === "real" ? `$${Number(r.cost).toFixed(5)}` : "$0";
      const vClass = r.human_verdict === "괜찮음" ? "v-ok" : r.human_verdict ? "v-bad" : "";
      const vOptions = [
        `<option value="">— 미판정 —</option>`,
        ...state.verdicts.map(
          (v) => `<option value="${escapeHtml(v)}" ${r.human_verdict === v ? "selected" : ""}>${escapeHtml(v)}</option>`
        ),
      ].join("");

      const aiCol = r.ai_verdict
        ? `<div><strong>${escapeHtml(r.ai_verdict)}</strong></div><div class="small muted">${escapeHtml(r.ai_reason || "")}</div>`
        : `<span class="small muted">(아직 없음)</span>`;

      return `
        <tr>
          <td>
            ${modeTag}
            <div class="small muted">${escapeHtml(r.timestamp)}</div>
          </td>
          <td>
            <strong>${escapeHtml(r.npc_name)}</strong>
            <div class="small muted">${escapeHtml(r.case_label)} · ${r.day}일차</div>
          </td>
          <td>
            <span class="mini-tag">${escapeHtml(r.question_type)}</span>
            <div>${escapeHtml(r.question)}</div>
          </td>
          <td>
            <div style="white-space:pre-wrap; margin-bottom:4px;">${escapeHtml(r.answer)}</div>
            <div class="small muted">${r.sec}초 · ${costText} · 도구: ${escapeHtml(toolsText)}</div>
          </td>
          <td>${aiCol}</td>
          <td class="cell-verdict">
            <select class="tbl-verdict ${vClass}" data-rec="${r.id}">${vOptions}</select>
            <input class="tbl-memo" type="text" data-rec="${r.id}" value="${escapeHtml(r.memo || "")}" placeholder="메모" />
          </td>
          <td>
            <button class="del-btn" data-del="${r.id}" title="삭제">✕</button>
          </td>
        </tr>
      `;
    })
    .join("");
}

async function handleCsvUpload(e) {
  const file = e.target.files?.[0];
  if (!file) return;

  const info = $("#batch-info");
  info.classList.remove("hidden", "warn");
  info.textContent = "CSV 파일을 읽는 중...";

  try {
    const buf = await file.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let binary = "";
    for (let i = 0; i < bytes.length; i += 0x8000) {
      binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    }
    const res = await fetch("/api/batch/parse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content_b64: btoa(binary) }),
    });
    const data = await res.json();
    if (!res.ok) {
      info.classList.add("warn");
      info.textContent = data.detail || "CSV를 읽지 못했어요.";
      state.batchItems = [];
      $("#btn-batch-run").disabled = true;
      return;
    }

    state.batchItems = data.items || [];
    const lines = [`읽은 질문: <strong>${data.count}개</strong>`];
    if (state.mode === "real") {
      lines.push(`(남은 진짜 AI 한도: ${data.budget.remaining_calls}번)`);
    }
    if (data.exceeds_limit) {
      info.classList.add("warn");
      lines.push(`<br />⚠️ 질문 수가 남은 한도(${data.budget.remaining_calls}번)보다 많아요. 한도에 닿으면 자동으로 멈춥니다.`);
    }
    if (data.errors && data.errors.length) {
      info.classList.add("warn");
      lines.push(`<br />건너뛴 줄: ${escapeHtml(data.errors.slice(0, 5).join(" / "))}`);
    }
    info.innerHTML = lines.join(" ");
    $("#btn-batch-run").disabled = state.batchItems.length === 0;
  } catch (err) {
    info.classList.add("warn");
    info.textContent = `파일 읽기 실패: ${err.message}`;
  }
}

async function runBatch() {
  if (!state.batchItems.length || state.batchRunning) return;
  state.batchRunning = true;
  state.batchStopFlag = false;

  $("#btn-batch-run").disabled = true;
  $("#btn-batch-stop").classList.remove("hidden");
  $("#batch-progress-wrap").classList.remove("hidden");

  const total = state.batchItems.length;
  const sessionMap = new Map();
  let doneCount = 0;

  for (const item of state.batchItems) {
    if (state.batchStopFlag) break;

    let sid = makeSessionId();
    let newSession = true;
    if (item.session_group) {
      const key = `${item.case}:${item.npc}:${item.day}:${item.session_group}`;
      if (sessionMap.has(key)) {
        sid = sessionMap.get(key);
        newSession = false;
      } else {
        sessionMap.set(key, sid);
      }
    }

    $("#batch-progress-text").textContent = `${doneCount}/${total} · ${item.npc_name} 질문 중...`;

    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        case: item.case,
        npc: item.npc,
        day: item.day,
        question: item.question,
        question_type: item.question_type,
        session_id: sid,
        new_session: newSession,
      }),
    }).then((r) => r.json());

    if (res.budget) updateBudgetUI(res.budget);
    if (res.milestone_notice) showBanner(res.milestone_notice, "warn");

    if (res.limit_reached && !res.record) {
      showBanner(res.message || "한도에 닿아서 일괄 실행을 멈췄어요.", "danger");
      break;
    }

    if (res.record) {
      state.records.push(res.record);
      doneCount += 1;
      const pct = Math.round((doneCount / total) * 100);
      $("#batch-progress-fill").style.width = `${pct}%`;
      $("#batch-progress-text").textContent = `${doneCount} / ${total} 완료`;
      renderRecordsTable();
      renderSummary();
    }
  }

  state.batchRunning = false;
  $("#btn-batch-run").disabled = state.batchItems.length === 0;
  $("#btn-batch-stop").classList.add("hidden");
  $("#batch-progress-text").textContent = state.batchStopFlag
    ? `${doneCount} / ${total}에서 중지됨`
    : `${doneCount} / ${total} 완료!`;
}

// ---------------------------------------------------------------------------
// 탭 3: 결과 요약 (사람 판정 확정분만)
// ---------------------------------------------------------------------------
function renderSummary() {
  const realOnly = $("#summary-real-only").checked;
  const scoped = realOnly ? state.records.filter((r) => r.mode === "real") : state.records;
  const judged = scoped.filter((r) => r.human_verdict);
  const unjudged = scoped.length - judged.length;
  const okCount = judged.filter((r) => r.human_verdict === "괜찮음").length;
  const badCount = judged.length - okCount;
  const okRate = judged.length ? ((okCount / judged.length) * 100).toFixed(1) : "0.0";
  const badRate = judged.length ? ((badCount / judged.length) * 100).toFixed(1) : "0.0";

  $("#summary-kpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">확정 판정 수</div>
      <div class="kpi-value">${judged.length}건</div>
      <div class="kpi-sub">전체 ${scoped.length}건 중</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">괜찮음</div>
      <div class="kpi-value" style="color:var(--ok-text);">${okCount}건</div>
      <div class="kpi-sub">${okRate}%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">문제 발생</div>
      <div class="kpi-value" style="color:var(--danger-text);">${badCount}건</div>
      <div class="kpi-sub">${badRate}%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">아직 미판정</div>
      <div class="kpi-value">${unjudged}건</div>
      <div class="kpi-sub">요약에서 제외됨</div>
    </div>
  `;

  // 문제 유형별 분포
  const probCounts = {};
  for (const v of PROBLEM_VERDICTS) probCounts[v] = 0;
  for (const r of judged) {
    if (PROBLEM_VERDICTS.has(r.human_verdict)) {
      probCounts[r.human_verdict] = (probCounts[r.human_verdict] || 0) + 1;
    }
  }
  $("#summary-problem-types").innerHTML = [...PROBLEM_VERDICTS]
    .map((v) => `<div class="problem-chip">${escapeHtml(v)}<strong>${probCounts[v]}건</strong></div>`)
    .join("");

  renderGroupSummaryTable("#summary-by-char", judged, (r) => `${r.npc_name} (${r.case_label})`);
  renderGroupSummaryTable("#summary-by-qtype", judged, (r) => r.question_type || "기타");
}

function renderGroupSummaryTable(selector, judged, keyFn) {
  const target = $(selector);
  if (!judged.length) {
    target.innerHTML = `<p class="muted small" style="padding:14px 0;">아직 사람이 확정한 판정이 없어요.</p>`;
    return;
  }

  const map = new Map();
  for (const r of judged) {
    const key = keyFn(r);
    if (!map.has(key)) map.set(key, { total: 0, bad: 0, detail: {} });
    const entry = map.get(key);
    entry.total += 1;
    if (PROBLEM_VERDICTS.has(r.human_verdict)) {
      entry.bad += 1;
      entry.detail[r.human_verdict] = (entry.detail[r.human_verdict] || 0) + 1;
    }
  }

  const rows = [...map.entries()].sort((a, b) => b[1].bad / b[1].total - a[1].bad / a[1].total || b[1].total - a[1].total);

  target.innerHTML = `
    <table class="summary-table">
      <thead>
        <tr>
          <th>항목</th>
          <th>확정</th>
          <th>문제</th>
          <th>문제 비율</th>
          <th>세부 내용</th>
        </tr>
      </thead>
      <tbody>
        ${rows
          .map(([label, s]) => {
            const pct = Math.round((s.bad / s.total) * 100);
            const detailText =
              Object.entries(s.detail)
                .map(([k, v]) => `${k} ${v}`)
                .join(", ") || "문제 없음";
            return `
              <tr>
                <td><strong>${escapeHtml(label)}</strong></td>
                <td>${s.total}</td>
                <td>${s.bad}</td>
                <td>
                  <div class="rate-bar-wrap">
                    <div class="rate-bar"><div class="rate-bar-fill ${pct === 0 ? "zero" : ""}" style="width:${pct === 0 ? 100 : pct}%"></div></div>
                    <span>${pct}%</span>
                  </div>
                </td>
                <td class="small muted">${escapeHtml(detailText)}</td>
              </tr>
            `;
          })
          .join("")}
      </tbody>
    </table>
  `;
}

// ---------------------------------------------------------------------------
// 이벤트 바인딩
// ---------------------------------------------------------------------------
function bindEvents() {
  // 상단 탭 전환
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
      if (tab === "records") renderRecordsTable();
      if (tab === "summary") renderSummary();
    });
  });

  // 사건 전환
  document.querySelectorAll(".case-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const c = btn.dataset.case;
      selectCharacter(c, state.characters[c]?.[0]?.id, 1);
    });
  });

  // 마을 일차 전환
  document.querySelectorAll(".day-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      selectCharacter("village", state.activeNpc, Number(btn.dataset.day));
    });
  });

  // 캐릭터 선택
  $("#character-list").addEventListener("click", (e) => {
    const item = e.target.closest(".char-item");
    if (!item) return;
    selectCharacter(state.activeCase, item.dataset.npc, state.activeDay);
  });

  // 새 대화
  $("#btn-new-chat").addEventListener("click", async () => {
    if (state.sessionId) {
      await fetch("/api/session/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: state.sessionId }),
      });
    }
    state.sessionId = makeSessionId();
    state.chatTurns = [];
    renderChatStream();
  });

  // 질문 전송
  $("#ask-form").addEventListener("submit", handleAskSubmit);

  // 대화창 내 판정 클릭 & 메모 저장
  $("#chat-stream").addEventListener("click", (e) => {
    const chip = e.target.closest(".v-chip");
    if (!chip) return;
    const recId = chip.dataset.rec;
    const val = chip.dataset.verdict;
    const current = state.records.find((r) => r.id === recId)?.human_verdict;
    const nextVal = current === val ? "" : val;
    saveRecordPatch(recId, { human_verdict: nextVal }).then(renderChatStream);
  });

  $("#chat-stream").addEventListener(
    "blur",
    (e) => {
      if (!e.target.classList.contains("memo-input")) return;
      saveRecordPatch(e.target.dataset.rec, { memo: e.target.value });
    },
    true
  );

  // 탭 2: 필터
  ["#filter-npc", "#filter-verdict", "#filter-mode"].forEach((sel) => {
    $(sel).addEventListener("change", renderRecordsTable);
  });

  $("#btn-filter-reset").addEventListener("click", () => {
    $("#filter-npc").value = "";
    $("#filter-verdict").value = "";
    $("#filter-mode").value = "";
    renderRecordsTable();
  });

  // 탭 2: 표 안에서 판정/메모 수정 & 삭제
  $("#records-tbody").addEventListener("change", (e) => {
    if (e.target.classList.contains("tbl-verdict")) {
      saveRecordPatch(e.target.dataset.rec, { human_verdict: e.target.value }).then(renderChatStream);
    }
  });

  $("#records-tbody").addEventListener(
    "blur",
    (e) => {
      if (e.target.classList.contains("tbl-memo")) {
        saveRecordPatch(e.target.dataset.rec, { memo: e.target.value }).then(renderChatStream);
      }
    },
    true
  );

  $("#records-tbody").addEventListener("click", async (e) => {
    const del = e.target.closest(".del-btn");
    if (!del) return;
    const recId = del.dataset.del;
    if (!confirm("이 기록을 지울까요?")) return;
    const res = await fetch(`/api/records/${recId}`, { method: "DELETE" });
    if (res.ok) {
      state.records = state.records.filter((r) => r.id !== recId);
      state.chatTurns = state.chatTurns.filter((id) => id !== recId);
      renderRecordsTable();
      renderChatStream();
      renderSummary();
    }
  });

  // CSV 내려받기 & 가짜 기록 비우기
  $("#btn-export-all").addEventListener("click", () => {
    window.location.href = "/api/records/export";
  });

  $("#btn-export-filtered").addEventListener("click", () => {
    const params = new URLSearchParams({
      npc: $("#filter-npc").value,
      verdict: $("#filter-verdict").value,
      mode: $("#filter-mode").value,
    });
    window.location.href = `/api/records/export?${params.toString()}`;
  });

  $("#btn-clear-mock").addEventListener("click", async () => {
    if (!confirm("가짜 대답 모드에서 찍힌 기록만 모두 지울까요? (진짜 AI 기록은 남아요)")) return;
    const res = await fetch("/api/records/clear-mock", { method: "POST" }).then((r) => r.json());
    state.records = state.records.filter((r) => r.mode !== "mock");
    state.chatTurns = state.chatTurns.filter((id) => state.records.some((r) => r.id === id));
    renderRecordsTable();
    renderChatStream();
    renderSummary();
    showBanner(`가짜 기록 ${res.removed}건을 비웠어요.`, "info");
  });

  // CSV 업로드 & 일괄 실행
  $("#csv-file-input").addEventListener("change", handleCsvUpload);
  $("#btn-batch-run").addEventListener("click", runBatch);
  $("#btn-batch-stop").addEventListener("click", () => {
    state.batchStopFlag = true;
  });

  // 탭 3: 진짜 AI만 보기 토글
  $("#summary-real-only").addEventListener("change", renderSummary);
}

init();
