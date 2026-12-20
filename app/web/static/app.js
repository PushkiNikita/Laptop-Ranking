/* Клиентская логика веб-интерфейса сервиса подбора ноутбука. */

const state = {
  criteria: [],
  scenarios: {},
  currentScenario: "office",
};

const $ = (id) => document.getElementById(id);

async function api(path, options) {
  const res = await fetch(path, options);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch (e) { /* ignore */ }
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

function scenarioLabels() {
  return {
    gaming: "Игровой",
    office: "Офисный",
    development: "Разработка / ML",
    student: "Студенческий",
    travel: "Для поездок",
  };
}

function buildScenarioSelect() {
  const labels = scenarioLabels();
  const select = $("scenario");
  select.innerHTML = "";
  Object.keys(state.scenarios).forEach((key) => {
    const opt = document.createElement("option");
    opt.value = key;
    opt.textContent = labels[key] || key;
    select.appendChild(opt);
  });
  select.value = state.currentScenario;
  select.addEventListener("change", () => {
    state.currentScenario = select.value;
    applyPreset(state.currentScenario);
  });
}

function applyPreset(scenario) {
  const preset = state.scenarios[scenario] || {};
  state.criteria.forEach((c) => {
    const slider = document.querySelector(`input[data-weight="${c.key}"]`);
    if (slider && preset[c.key] !== undefined) {
      slider.value = Math.round(preset[c.key] * 100);
    }
  });
  updateWeightLabels();
}

function buildWeights() {
  const container = $("weights");
  container.innerHTML = "";
  state.criteria.forEach((c) => {
    const row = document.createElement("div");
    row.className = "weight-row";
    row.innerHTML = `
      <span title="${c.title}">${c.title}</span>
      <input type="range" min="0" max="100" step="5"
             data-weight="${c.key}" value="0" />
      <span class="weight-val" data-val="${c.key}">0</span>
    `;
    container.appendChild(row);
  });
  container.querySelectorAll("input[type=range]").forEach((slider) => {
    slider.addEventListener("input", updateWeightLabels);
  });
  applyPreset(state.currentScenario);
}

function updateWeightLabels() {
  const raw = {};
  state.criteria.forEach((c) => {
    const slider = document.querySelector(`input[data-weight="${c.key}"]`);
    raw[c.key] = Number(slider.value);
  });
  const total = Object.values(raw).reduce((a, b) => a + b, 0) || 1;
  state.criteria.forEach((c) => {
    const pct = Math.round((raw[c.key] / total) * 100);
    document.querySelector(`[data-val="${c.key}"]`).textContent = pct + "%";
  });
}

function collectWeights() {
  const raw = {};
  state.criteria.forEach((c) => {
    const slider = document.querySelector(`input[data-weight="${c.key}"]`);
    raw[c.key] = Number(slider.value);
  });
  const total = Object.values(raw).reduce((a, b) => a + b, 0) || 1;
  const normalized = {};
  state.criteria.forEach((c) => { normalized[c.key] = raw[c.key] / total; });
  return normalized;
}

function renderCriteriaInfo() {
  const html = state.criteria.map((c) => {
    const params = [];
    if (c.q !== null) params.push(`q=${c.q}`);
    if (c.p !== null) params.push(`p=${c.p}`);
    if (c.s !== null) params.push(`s=${c.s}`);
    const dir = c.direction === "max" ? "макс." : "мин.";
    return `<div style="margin-bottom:6px">
      <b>${c.title}</b> <span class="badge">${dir}</span>
      <span class="badge">${c.preference_type}</span>
      ${params.length ? `<span class="badge">${params.join(", ")}</span>` : ""}
      <div class="muted" style="font-size:12px">${c.description}</div>
    </div>`;
  }).join("");
  $("criteriaInfo").innerHTML = html;
}

function numberOrNull(value) {
  return value === "" || value === null ? null : Number(value);
}

async function evaluate() {
  $("error").classList.add("hidden");
  const payload = {
    scenario: state.currentScenario,
    budget: numberOrNull($("budget").value),
    weights: collectWeights(),
    constraints: {
      min_ram: numberOrNull($("minRam").value),
      min_battery: numberOrNull($("minBattery").value),
      max_weight: numberOrNull($("maxWeight").value),
    },
  };

  try {
    const data = await api("/api/evaluation", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    renderResults(data);
  } catch (err) {
    $("error").textContent = "Ошибка: " + err.message;
    $("error").classList.remove("hidden");
  }
}

function renderResults(data) {
  const criterionTitle = {};
  state.criteria.forEach((c) => { criterionTitle[c.key] = c.title; });

  $("summary").innerHTML = `Оценено ноутбуков: <b>${data.evaluated_count}</b>` +
    (data.filtered_out.length ? ` · отсеяно ограничениями: ${data.filtered_out.length}` : "");

  const container = $("ranking");
  container.innerHTML = "";

  data.ranking.forEach((item) => {
    const l = item.laptop;
    const f = item.flow;
    const isBest = l.id === data.best_id;

    const chips = item.contributions
      .filter((c) => Math.abs(c.value) > 1e-6)
      .slice(0, 4)
      .map((c) => {
        const cls = c.value >= 0 ? "pos" : "neg";
        const sign = c.value >= 0 ? "+" : "";
        return `<span class="chip ${cls}">${criterionTitle[c.criterion] || c.criterion} <b>${sign}${c.value.toFixed(3)}</b></span>`;
      })
      .join("");

    const el = document.createElement("div");
    el.className = "rank-item" + (isBest ? " best" : "");
    el.innerHTML = `
      <div class="rank-head">
        <span class="rank-pos">${f.rank}</span>
        <span class="rank-title">${l.name}${isBest ? " 🏆" : ""}</span>
        <span class="rank-net">φ = ${f.net.toFixed(4)}</span>
      </div>
      <div class="specs">
        <span>Бренд: <b>${l.brand}</b></span>
        <span>Цена: <b>${l.price.toLocaleString("ru-RU")} ₽</b></span>
        <span>CPU: <b>${l.cpu}</b></span>
        <span>ОЗУ: <b>${l.ram} ГБ</b></span>
        <span>Автономность: <b>${l.battery} ч</b></span>
        <span>Вес: <b>${l.weight} кг</b></span>
        <span>Экран: <b>${l.display}/10</b></span>
        <span>Надёжность: <b>${l.reliability}/10</b></span>
      </div>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.max(0, Math.min(1, (f.positive + 1) / 2)) * 100}%"></div></div>
      <div class="muted" style="font-size:12px;margin-top:6px">φ⁺ = ${f.positive.toFixed(4)} · φ⁻ = ${f.negative.toFixed(4)}</div>
      ${chips ? `<div class="contrib">Вклад критериев: ${chips}</div>` : ""}
      ${l.description ? `<div class="muted" style="margin-top:8px">${l.description}</div>` : ""}
    `;
    container.appendChild(el);
  });
}

async function init() {
  const [criteria, scenarioData] = await Promise.all([
    api("/api/criteria"),
    api("/api/scenarios"),
  ]);
  state.criteria = criteria;
  state.scenarios = scenarioData.scenarios;

  buildScenarioSelect();
  buildWeights();
  renderCriteriaInfo();

  $("evaluateBtn").addEventListener("click", evaluate);
  $("equalizeBtn").addEventListener("click", () => applyPreset(state.currentScenario));
  $("equalWeightsBtn").addEventListener("click", () => {
    state.criteria.forEach((c) => {
      document.querySelector(`input[data-weight="${c.key}"]`).value = 100;
    });
    updateWeightLabels();
  });

  evaluate();
}

init().catch((err) => {
  $("error").textContent = "Ошибка инициализации: " + err.message;
  $("error").classList.remove("hidden");
});
