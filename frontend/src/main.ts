import { api, type LogEntry, type TraderDetail, type TraderSummary } from "./api";
import { renderPortfolioChart } from "./chart";
import { initTheme } from "./theme";
// styles.css is linked directly from index.html, not imported here.

const REFRESH_MS = 20_000;
const PANEL_ACCENTS = ["#e8a33d", "#5fb0e0", "#3ddc97", "#c98ae8"];

const panelsRoot = document.getElementById("panels") as HTMLElement;
const marketBadge = document.getElementById("market-badge") as HTMLElement;
const marketSourceEl = document.getElementById("market-source") as HTMLElement;
const marketStatusEl = document.getElementById("market-status") as HTMLElement;
const returnsList = document.getElementById("returns-list") as HTMLUListElement;

function money(value: number): string {
  return value.toLocaleString(undefined, { style: "currency", currency: "USD", maximumFractionDigits: 2 });
}

function signed(value: number, formatter: (v: number) => string): string {
  const sign = value > 0 ? "+" : "";
  return `${sign}${formatter(value)}`;
}

function pnlClass(value: number): string {
  if (value > 0) return "positive";
  if (value < 0) return "negative";
  return "neutral";
}

async function loadMarketStatus(): Promise<void> {
  try {
    const status = await api.market();
    marketBadge.classList.toggle("market-open", status.is_market_open);
    marketBadge.classList.toggle("market-closed", !status.is_market_open);
    marketSourceEl.textContent = status.source === "massive" ? "Live (Massive)" : "Simulated";
    marketStatusEl.textContent = status.is_market_open ? "Market open" : "Market closed";
  } catch (err) {
    marketSourceEl.textContent = "Unavailable";
    marketStatusEl.textContent = "Could not reach the API";
    console.error("Failed to load market status", err);
  }
}

function renderReturnsList(details: TraderDetail[]): void {
  returnsList.innerHTML = "";
  const sorted = [...details].sort((a, b) => b.pnl - a.pnl);
  for (const trader of sorted) {
    const li = document.createElement("li");
    li.className = "returns-item";
    const name = document.createElement("span");
    name.className = "returns-name";
    name.textContent = trader.name;
    const value = document.createElement("span");
    value.className = `returns-value ${pnlClass(trader.pnl)}`;
    value.textContent = signed(trader.pnl, money);
    li.append(name, value);
    returnsList.appendChild(li);
  }
}

function renderHoldings(trader: TraderDetail): HTMLElement {
  const wrap = document.createElement("div");
  wrap.className = "panel-holdings";
  const heading = document.createElement("h3");
  heading.textContent = "Holdings";
  wrap.appendChild(heading);

  if (trader.holdings.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No open positions.";
    wrap.appendChild(empty);
    return wrap;
  }

  const table = document.createElement("table");
  table.innerHTML = `
    <thead>
      <tr><th>Symbol</th><th>Qty</th><th>Price</th><th>Mkt value</th><th>Unrl. P/L</th></tr>
    </thead>
  `;
  const tbody = document.createElement("tbody");
  for (const holding of trader.holdings) {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td class="mono">${holding.symbol}</td>
      <td class="mono">${holding.quantity}</td>
      <td class="mono">${money(holding.price)}</td>
      <td class="mono">${money(holding.market_value)}</td>
      <td class="mono ${pnlClass(holding.unrealized_pnl)}">${signed(holding.unrealized_pnl, money)}</td>
    `;
    tbody.appendChild(row);
  }
  table.appendChild(tbody);
  wrap.appendChild(table);
  return wrap;
}

function renderLogs(entries: LogEntry[]): HTMLElement {
  const wrap = document.createElement("div");
  wrap.className = "panel-log";
  const heading = document.createElement("h3");
  heading.textContent = "Activity";
  wrap.appendChild(heading);

  if (entries.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No activity yet.";
    wrap.appendChild(empty);
    return wrap;
  }

  const list = document.createElement("ul");
  list.className = "log-list";
  for (const entry of [...entries].reverse()) {
    const item = document.createElement("li");
    item.className = "log-item";
    item.style.setProperty("--log-color", entry.color);
    item.innerHTML = `
      <span class="log-time mono">${entry.datetime}</span>
      <span class="log-type">${entry.type}</span>
      <span class="log-message">${entry.message}</span>
    `;
    list.appendChild(item);
  }
  wrap.appendChild(list);
  return wrap;
}

function renderPanel(trader: TraderDetail, accent: string): HTMLElement {
  const panel = document.createElement("article");
  panel.className = "panel";
  panel.style.setProperty("--panel-accent", accent);

  const header = document.createElement("header");
  header.className = "panel-header";
  header.innerHTML = `
    <div class="panel-heading">
      <h2 class="panel-name">${trader.name} <span class="panel-lastname">${trader.lastname}</span></h2>
      <span class="panel-model">${trader.model_name}</span>
    </div>
    <div class="panel-pnl ${pnlClass(trader.pnl)}">${signed(trader.pnl, money)}</div>
  `;
  panel.appendChild(header);

  const stats = document.createElement("div");
  stats.className = "panel-stats";
  stats.innerHTML = `
    <div class="stat"><span class="stat-label">Portfolio</span><span class="stat-value mono">${money(trader.portfolio_value)}</span></div>
    <div class="stat"><span class="stat-label">Cash</span><span class="stat-value mono">${money(trader.balance)}</span></div>
    <div class="stat"><span class="stat-label">P/L</span><span class="stat-value mono ${pnlClass(trader.pnl)}">${signed(trader.pnl, money)}</span></div>
  `;
  panel.appendChild(stats);

  const chartContainer = document.createElement("div");
  chartContainer.className = "panel-chart";
  panel.appendChild(chartContainer);

  panel.appendChild(renderHoldings(trader));

  const logContainer = document.createElement("div");
  logContainer.dataset.role = "log-container";
  panel.appendChild(logContainer);

  panelsRoot.appendChild(panel);
  renderPortfolioChart(chartContainer, trader.time_series, accent);
  return panel;
}

async function refreshLogsFor(panel: HTMLElement, name: string): Promise<void> {
  const container = panel.querySelector('[data-role="log-container"]') as HTMLElement | null;
  if (!container) return;
  try {
    const entries = await api.logs(name);
    container.replaceWith(renderLogs(entries));
  } catch (err) {
    console.error(`Failed to load logs for ${name}`, err);
  }
}

async function loadTraderPanel(summary: TraderSummary, accent: string): Promise<TraderDetail | null> {
  try {
    const detail = await api.trader(summary.name);
    const panel = renderPanel(detail, accent);
    void refreshLogsFor(panel, summary.name);
    return detail;
  } catch (err) {
    console.error(`Failed to load trader ${summary.name}`, err);
    const errorPanel = document.createElement("article");
    errorPanel.className = "panel panel-error";
    errorPanel.innerHTML = `
      <h2>${summary.name} ${summary.lastname}</h2>
      <p class="empty-state">Could not load this trader's data. It will retry automatically.</p>
    `;
    panelsRoot.appendChild(errorPanel);
    return null;
  }
}

async function loadDashboard(): Promise<void> {
  await loadMarketStatus();

  let roster: TraderSummary[];
  try {
    roster = await api.traders();
  } catch (err) {
    panelsRoot.innerHTML = `<p class="empty-state">Could not reach the trading floor API. Is the backend running?</p>`;
    console.error("Failed to load trader roster", err);
    return;
  }

  panelsRoot.innerHTML = "";
  const details = await Promise.all(
    roster.map((trader, index) => loadTraderPanel(trader, PANEL_ACCENTS[index % PANEL_ACCENTS.length]))
  );
  renderReturnsList(details.filter((d): d is TraderDetail => d !== null));
}

initTheme();
void loadDashboard();
setInterval(() => void loadDashboard(), REFRESH_MS);
