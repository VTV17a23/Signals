const labels = {
  STRONG_LONG: "Уверенный LONG",
  LONG: "LONG",
  WEAK_LONG: "Слабый LONG",
  WAIT: "Ждать",
  WEAK_SHORT: "Слабый SHORT",
  SHORT: "SHORT",
  STRONG_SHORT: "Уверенный SHORT"
};

const indicatorOrder = [
  "close",
  "ema_9",
  "ema_21",
  "ema_50",
  "ema_200",
  "sma_20",
  "sma_50",
  "sma_200",
  "rsi_14",
  "macd",
  "macd_signal",
  "macd_histogram",
  "adx_14",
  "plus_di",
  "minus_di",
  "stoch_rsi_k",
  "cci_20",
  "williams_r",
  "ao",
  "atr_14",
  "bb_upper",
  "bb_middle",
  "bb_lower",
  "vwap",
  "vwma_20",
  "cmf_20",
  "ichimoku_conversion",
  "ichimoku_base",
  "psar",
  "pivot_pivot",
  "pivot_r1",
  "pivot_s1"
];

const state = {
  report: null,
  selectedIndex: 0,
  loading: false
};

const form = document.querySelector("#analysisForm");
const analyzeButton = document.querySelector("#analyzeButton");
const symbolInput = document.querySelector("#symbolInput");
const sourceSelect = document.querySelector("#sourceSelect");
const klineTypeSelect = document.querySelector("#klineTypeSelect");
const limitInput = document.querySelector("#limitInput");
const sampleToggle = document.querySelector("#sampleToggle");
const fallbackToggle = document.querySelector("#fallbackToggle");
const timeframeGrid = document.querySelector("#timeframeGrid");

form.addEventListener("submit", (event) => {
  event.preventDefault();
  runAnalysis();
});

window.addEventListener("load", () => {
  updateClock();
  setInterval(updateClock, 1000);
  runAnalysis();
});

function selectedTimeframes() {
  const values = Array.from(timeframeGrid.querySelectorAll("input:checked")).map((input) => input.value);
  return values.length ? values : ["15m"];
}

async function runAnalysis() {
  const params = new URLSearchParams({
    symbol: symbolInput.value.trim() || "BTCUSDT",
    source: sourceSelect.value,
    kline_type: klineTypeSelect.value,
    limit: limitInput.value || "200",
    timeframes: selectedTimeframes().join(","),
    sample: String(sampleToggle.checked),
    allow_sample_fallback: String(fallbackToggle.checked)
  });

  setLoading(true);
  try {
    const response = await fetch(`/api/analyze?${params.toString()}`);
    const payload = await response.json();
    if (!response.ok || payload.ok === false) {
      throw new Error(payload.error || "Analysis request failed");
    }
    state.report = payload;
    state.selectedIndex = 0;
    renderReport(payload);
  } catch (error) {
    renderError(error);
  } finally {
    setLoading(false);
  }
}

function setLoading(loading) {
  state.loading = loading;
  analyzeButton.disabled = loading;
  analyzeButton.querySelector(".button-icon").textContent = loading ? "…" : "↻";
}

function renderReport(report) {
  const probabilities = report.probabilities;
  const dominant = dominantSide(probabilities);
  const recommendationText = document.querySelector("#recommendationText");
  recommendationText.textContent = labels[report.recommendation] || report.recommendation;
  recommendationText.className = `recommendation-${dominant}`;

  document.querySelector("#summaryMeta").textContent = `${report.symbol} · ${report.reports.map((item) => item.timeframe).join(" / ")}`;
  document.querySelector("#sourceBadge").textContent = report.source;
  document.querySelector("#statusLine").textContent = report.source === "sample" ? "Sample data" : "Bitunix Futures";
  document.querySelector("#mainProbability").textContent = `${Math.round(Math.max(probabilities.long, probabilities.short, probabilities.neutral))}%`;
  document.querySelector("#confidenceText").textContent = `conf ${formatNumber(report.confidence, 2)}`;
  document.querySelector("#lastUpdateText").textContent = new Date().toLocaleString("ru-RU");

  renderProbabilityBars(probabilities);
  renderGauge(probabilities);
  renderTimeframes(report.reports);
  renderSelectedDetails();
}

function renderProbabilityBars(probabilities) {
  setBar("long", probabilities.long);
  setBar("short", probabilities.short);
  setBar("neutral", probabilities.neutral);
}

function setBar(key, value) {
  document.querySelector(`#${key}Bar`).style.width = `${Math.max(0, Math.min(100, value))}%`;
  document.querySelector(`#${key}Value`).textContent = `${formatNumber(value, 2)}%`;
}

function renderGauge(probabilities) {
  const long = probabilities.long;
  const short = probabilities.short;
  const neutral = probabilities.neutral;
  const gauge = document.querySelector("#probabilityGauge");
  gauge.style.background = `conic-gradient(var(--long) 0 ${long}%, var(--short) ${long}% ${long + short}%, var(--neutral) ${long + short}% ${long + short + neutral}%)`;
}

function renderTimeframes(reports) {
  const root = document.querySelector("#timeframeCards");
  root.replaceChildren();

  reports.forEach((report, index) => {
    const card = document.createElement("article");
    card.className = `timeframe-card ${index === state.selectedIndex ? "active" : ""}`;
    card.tabIndex = 0;
    card.addEventListener("click", () => selectTimeframe(index));
    card.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectTimeframe(index);
      }
    });

    const dominant = dominantSide(report.probabilities);
    card.append(
      el("div", "timeframe-card-head", [
        el("h3", "", report.timeframe),
        el("span", `signal-pill ${dominant}`, labels[report.recommendation] || report.recommendation)
      ]),
      miniBar(report.probabilities),
      el("div", "mini-metrics", [
        metric("Close", formatPrice(report.last_candle.close)),
        metric("LONG", `${formatNumber(report.probabilities.long, 1)}%`),
        metric("SHORT", `${formatNumber(report.probabilities.short, 1)}%`)
      ])
    );
    root.append(card);
  });
}

function selectTimeframe(index) {
  state.selectedIndex = index;
  renderTimeframes(state.report.reports);
  renderSelectedDetails();
}

function renderSelectedDetails() {
  if (!state.report) {
    return;
  }
  const report = state.report.reports[state.selectedIndex];
  document.querySelector("#selectedTimeframeText").textContent = report.timeframe;
  document.querySelector("#lastPriceText").textContent = formatPrice(report.last_candle.close);
  renderEvidence(report.evidence);
  renderIndicators(report.indicators);
}

function renderEvidence(evidence) {
  const root = document.querySelector("#evidenceList");
  root.replaceChildren();

  evidence.slice(0, 14).forEach((item) => {
    const direction = item.direction > 0 ? "long" : item.direction < 0 ? "short" : "neutral";
    const sign = item.direction > 0 ? "+" : item.direction < 0 ? "−" : "0";
    root.append(
      el("div", "evidence-item", [
        el("span", `evidence-mark ${direction}`, sign),
        el("div", "evidence-copy", [
          el("p", "", item.message),
          el("span", "", `${item.category} · weight ${formatNumber(item.weight, 2)} · strength ${formatNumber(item.strength, 2)}`)
        ])
      ])
    );
  });
}

function renderIndicators(indicators) {
  const root = document.querySelector("#indicatorTable");
  root.replaceChildren();

  const keys = indicatorOrder.filter((key) => key in indicators);
  Object.keys(indicators)
    .filter((key) => !keys.includes(key))
    .sort()
    .forEach((key) => keys.push(key));

  keys.forEach((key) => {
    const row = document.createElement("tr");
    row.append(el("td", "", prettyKey(key)), el("td", "", formatIndicator(indicators[key])));
    root.append(row);
  });
}

function renderError(error) {
  const recommendationText = document.querySelector("#recommendationText");
  recommendationText.textContent = "Ошибка";
  recommendationText.className = "recommendation-wait";
  document.querySelector("#summaryMeta").textContent = error.message;
  document.querySelector("#timeframeCards").replaceChildren();
  document.querySelector("#evidenceList").replaceChildren(el("div", "evidence-item error-box", [
    el("span", "evidence-mark neutral", "!"),
    el("div", "evidence-copy", [
      el("p", "", error.message),
      el("span", "", "API")
    ])
  ]));
  document.querySelector("#indicatorTable").replaceChildren();
}

function dominantSide(probabilities) {
  if (probabilities.long >= probabilities.short && probabilities.long >= probabilities.neutral) {
    return "long";
  }
  if (probabilities.short >= probabilities.long && probabilities.short >= probabilities.neutral) {
    return "short";
  }
  return "wait";
}

function miniBar(probabilities) {
  const shell = el("div", "probability-strip", []);
  shell.append(miniBarRow("long", "L", probabilities.long));
  shell.append(miniBarRow("short", "S", probabilities.short));
  shell.append(miniBarRow("neutral", "N", probabilities.neutral));
  return shell;
}

function miniBarRow(key, label, value) {
  const row = el("div", `probability-row ${key}`, [
    el("span", "", label),
    el("div", "", [el("i", "", "")]),
    el("b", "", `${formatNumber(value, 1)}%`)
  ]);
  row.querySelector("i").style.width = `${value}%`;
  return row;
}

function metric(label, value) {
  return el("div", "mini-metric", [el("span", "", label), el("b", "", value)]);
}

function el(tag, className, children) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (Array.isArray(children)) {
    children.forEach((child) => node.append(child));
  } else if (children !== undefined) {
    node.textContent = children;
  }
  return node;
}

function prettyKey(key) {
  return key.replaceAll("_", " ").toUpperCase();
}

function formatIndicator(value) {
  if (typeof value !== "number") {
    return String(value);
  }
  return formatNumber(value, Math.abs(value) >= 1000 ? 2 : 4);
}

function formatPrice(value) {
  if (typeof value !== "number") {
    return String(value);
  }
  return value >= 100 ? formatNumber(value, 2) : formatNumber(value, 6);
}

function formatNumber(value, digits) {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return "n/a";
  }
  return new Intl.NumberFormat("ru-RU", {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits
  }).format(value);
}

function updateClock() {
  document.querySelector("#clockText").textContent = new Date().toLocaleTimeString("ru-RU");
}
