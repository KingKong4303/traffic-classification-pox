"""
visualize_stats.py — Traffic stats visualizer for POX traffic_classifier.py

Usage:
    python3 visualize_stats.py [--input traffic_stats.txt] [--output report.html]

Reads all rows from traffic_stats.txt, produces a self-contained HTML report
with embedded charts (pie + bar + time-series line), and saves it as a single
downloadable .html file. No extra dependencies beyond matplotlib.
"""

import argparse
import base64
import io
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")  # headless, no display needed
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# ── Shared style ──────────────────────────────────────────────────────────────
COLORS = ["#4e79a7", "#f28e2b", "#e15759"]   # blue, orange, red
LABELS = ["TCP", "UDP", "ICMP"]
STYLE  = {
    "figure.facecolor": "white",
    "axes.facecolor":   "white",
    "axes.spines.top":  False,
    "axes.spines.right": False,
    "axes.grid":        True,
    "grid.alpha":       0.3,
    "font.size":        11,
}


def load_stats(path):
    """Return list of (tcp, udp, icmp) tuples from the stats file."""
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(",")
            if len(parts) != 3:
                continue
            try:
                rows.append(tuple(map(int, parts)))
            except ValueError:
                continue
    return rows


def fig_to_b64(fig):
    """Encode a matplotlib figure as a base64 PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()


def make_pie(tcp, udp, icmp):
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(5, 5))
        values = [tcp, udp, icmp]
        wedges, texts, autotexts = ax.pie(
            values,
            labels=LABELS,
            colors=COLORS,
            autopct=lambda p: f"{p:.1f}%" if p > 0 else "",
            startangle=90,
            wedgeprops={"linewidth": 1, "edgecolor": "white"},
        )
        for at in autotexts:
            at.set_fontsize(10)
        ax.set_title("Traffic Distribution (latest snapshot)", fontweight="bold", pad=12)
    return fig_to_b64(fig)


def make_bar(tcp, udp, icmp):
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(5, 4))
        values = [tcp, udp, icmp]
        bars = ax.bar(LABELS, values, color=COLORS, width=0.5, edgecolor="white")
        ax.set_title("Packet Count per Protocol", fontweight="bold")
        ax.set_ylabel("Packets")
        ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
        # Value labels on bars
        for bar, val in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max(values) * 0.02,
                str(val),
                ha="center", va="bottom", fontsize=10, fontweight="bold",
            )
    return fig_to_b64(fig)


def make_line(rows):
    """Time-series of TCP, UDP, ICMP counts across all snapshots."""
    snapshots = list(range(1, len(rows) + 1))
    tcp_vals  = [r[0] for r in rows]
    udp_vals  = [r[1] for r in rows]
    icmp_vals = [r[2] for r in rows]

    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(snapshots, tcp_vals,  color=COLORS[0], label="TCP",  linewidth=2, marker="o", markersize=4)
        ax.plot(snapshots, udp_vals,  color=COLORS[1], label="UDP",  linewidth=2, marker="o", markersize=4)
        ax.plot(snapshots, icmp_vals, color=COLORS[2], label="ICMP", linewidth=2, marker="o", markersize=4)
        ax.set_title("Cumulative Packet Counts Over Time", fontweight="bold")
        ax.set_xlabel(f"Snapshot (every 10 packets)")
        ax.set_ylabel("Packets")
        ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
        ax.legend(framealpha=0.5)
    return fig_to_b64(fig)


def build_html(pie_b64, bar_b64, line_b64, stats, rows):
    tcp, udp, icmp = stats
    total = tcp + udp + icmp
    dominant = LABELS[([tcp, udp, icmp]).index(max(tcp, udp, icmp))] if total > 0 else "N/A"
    snapshots = len(rows)
    generated = time.strftime("%Y-%m-%d %H:%M:%S")

    def pct(n):
        return f"{n/total*100:.1f}%" if total else "0%"

    img = lambda b64: f'<img src="data:image/png;base64,{b64}" style="max-width:100%;border-radius:8px;box-shadow:0 2px 8px #0001">'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>POX Traffic Report</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: system-ui, sans-serif; background: #f4f6f9; color: #222; padding: 2rem; }}
  h1   {{ font-size: 1.6rem; margin-bottom: 0.25rem; }}
  .sub {{ color: #666; font-size: 0.85rem; margin-bottom: 2rem; }}
  .cards {{ display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 2rem; }}
  .card  {{ background: white; border-radius: 10px; padding: 1.2rem 1.6rem;
            flex: 1 1 140px; box-shadow: 0 2px 6px #0001; }}
  .card .label  {{ font-size: 0.75rem; color: #888; text-transform: uppercase; letter-spacing: .05em; }}
  .card .value  {{ font-size: 1.8rem; font-weight: 700; margin: 0.2rem 0; }}
  .card .detail {{ font-size: 0.8rem; color: #555; }}
  .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin-bottom: 1.5rem; }}
  .chart-full {{ background: white; border-radius: 10px; padding: 1rem;
                 box-shadow: 0 2px 6px #0001; grid-column: 1 / -1; text-align: center; }}
  .chart-half {{ background: white; border-radius: 10px; padding: 1rem;
                 box-shadow: 0 2px 6px #0001; text-align: center; }}
  .footer {{ font-size: 0.75rem; color: #aaa; text-align: center; }}
  @media (max-width: 640px) {{ .charts {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>

<h1>🌐 POX Traffic Report</h1>
<p class="sub">Generated: {generated} &nbsp;·&nbsp; Source: traffic_stats.txt &nbsp;·&nbsp; {snapshots} snapshot(s)</p>

<div class="cards">
  <div class="card">
    <div class="label">Total Packets</div>
    <div class="value">{total}</div>
    <div class="detail">across {snapshots} snapshots</div>
  </div>
  <div class="card" style="border-top: 3px solid {COLORS[0]}">
    <div class="label">TCP</div>
    <div class="value">{tcp}</div>
    <div class="detail">{pct(tcp)} of traffic</div>
  </div>
  <div class="card" style="border-top: 3px solid {COLORS[1]}">
    <div class="label">UDP</div>
    <div class="value">{udp}</div>
    <div class="detail">{pct(udp)} of traffic</div>
  </div>
  <div class="card" style="border-top: 3px solid {COLORS[2]}">
    <div class="label">ICMP</div>
    <div class="value">{icmp}</div>
    <div class="detail">{pct(icmp)} of traffic</div>
  </div>
  <div class="card" style="border-top: 3px solid #9c6">
    <div class="label">Dominant Protocol</div>
    <div class="value" style="font-size:1.4rem">{dominant}</div>
    <div class="detail">by packet count</div>
  </div>
</div>

<div class="charts">
  <div class="chart-half">{img(pie_b64)}</div>
  <div class="chart-half">{img(bar_b64)}</div>
  <div class="chart-full">{img(line_b64)}</div>
</div>

<p class="footer">POX SDN Controller · traffic_classifier.py · visualize_stats.py</p>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Visualize POX traffic stats")
    parser.add_argument("--input",  default="traffic_stats.txt", help="Input stats file")
    parser.add_argument("--output", default="traffic_report.html", help="Output HTML report")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: '{args.input}' not found. Run POX with traffic_classifier first.")
        sys.exit(1)

    rows = load_stats(args.input)
    if not rows:
        print(f"Error: '{args.input}' is empty or malformed.")
        sys.exit(1)

    latest = rows[-1]          # latest cumulative snapshot
    tcp, udp, icmp = latest

    print(f"Loaded {len(rows)} snapshot(s) from '{args.input}'")
    print(f"Latest → TCP: {tcp}, UDP: {udp}, ICMP: {icmp}")

    pie_b64  = make_pie(tcp, udp, icmp)
    bar_b64  = make_bar(tcp, udp, icmp)
    line_b64 = make_line(rows)

    html = build_html(pie_b64, bar_b64, line_b64, latest, rows)

    with open(args.output, "w") as f:
        f.write(html)

    print(f"Report saved → {args.output}")


if __name__ == "__main__":
    main()
