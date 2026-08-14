import uPlot from "uplot";
import "uplot/dist/uPlot.min.css";
import type { TimeSeriesPoint } from "./api";

/** Backend stores naive local timestamps as "YYYY-MM-DD HH:MM:SS". */
function parseTimestamp(datetime: string): number {
  return new Date(datetime.replace(" ", "T")).getTime() / 1000;
}

export function renderPortfolioChart(container: HTMLElement, series: TimeSeriesPoint[], accentColor: string): void {
  container.innerHTML = "";

  if (series.length < 2) {
    const empty = document.createElement("p");
    empty.className = "chart-empty";
    empty.textContent = "Not enough history yet to chart.";
    container.appendChild(empty);
    return;
  }

  const xs = series.map((point) => parseTimestamp(point.datetime));
  const ys = series.map((point) => point.value);
  const width = container.clientWidth || 320;

  // eslint-disable-next-line no-new
  new uPlot(
    {
      width,
      height: 140,
      cursor: { show: false },
      legend: { show: false },
      axes: [
        { stroke: "var(--text-muted)", grid: { stroke: "var(--border)", width: 1 } },
        { stroke: "var(--text-muted)", grid: { stroke: "var(--border)", width: 1 } },
      ],
      series: [
        {},
        { stroke: accentColor, width: 2, fill: `${accentColor}22`, points: { show: false } },
      ],
      scales: { x: { time: true } },
    },
    [xs, ys],
    container
  );
}
