
import json
import pandas as pd
from pathlib import Path

ROOT = Path(r"E:\ED7\Valorant-Analytics")
DATA = ROOT / "data"
OUTPUT = ROOT / "visualizations" / "champions_shanghai_dashboard_v3.html"

print("Loading MVP datasets...")

impact = pd.read_csv(DATA / "player_impact_scores.csv")
performance = pd.read_csv(DATA / "player_performance.csv")
consistency = pd.read_csv(DATA / "player_consistency.csv")

# Merge the three validated datasets.
mvp = impact.merge(
    performance[[
        "player", "kills", "deaths", "matches_played",
        "kills_per_round"
    ]],
    on="player",
    suffixes=("", "_performance")
)

mvp = mvp.merge(
    consistency[[
        "player", "median_kills_per_map",
        "highest_kills_on_map", "maps_with_20_plus_kills"
    ]],
    on="player"
)

mvp = mvp.sort_values(
    "player_impact_score",
    ascending=False
).reset_index(drop=True)

mvp["mvp_rank"] = range(1, len(mvp) + 1)

# Prepare data for JavaScript.
records = []

for _, row in mvp.iterrows():
    records.append({
        "rank": int(row["mvp_rank"]),
        "player": str(row["player"]),
        "team": str(row["team"]),
        "score": round(float(row["player_impact_score"]), 2),
        "kills": int(row["kills"]),
        "deaths": int(row["deaths"]),
        "kd": round(float(row["kd_ratio"]), 2),
        "kpr": round(float(row["kills_per_round"]), 3),
        "avg_kills": round(float(row["average_kills_per_map"]), 2),
        "median_kills": round(float(row["median_kills_per_map"]), 2),
        "highest_kills": int(row["highest_kills_on_map"]),
        "maps_20_plus": int(row["maps_with_20_plus_kills"]),
        "maps": int(row["maps_played"]),
        "eligible": bool(row["eligible_5_maps"])
    })

mvp_json = json.dumps(records)

if not OUTPUT.exists():
    raise FileNotFoundError(
        f"Dashboard not found: {OUTPUT}"
    )

html = OUTPUT.read_text(encoding="utf-8")

if "mvp-analysis-section" in html:
    raise RuntimeError(
        "MVP section already exists. Regenerate the base V3 dashboard first."
    )

script_marker = "</div>\n\n<script>"

if script_marker not in html:
    raise RuntimeError(
        "Could not find dashboard insertion point."
    )

mvp_section = r"""
<style>
.mvp-section {
    margin-top: 35px;
    padding: 25px;
    background: #151923;
    border: 1px solid #30394a;
    border-radius: 12px;
}

.mvp-section h2 {
    margin-top: 0;
}

.mvp-note {
    color: #9ca3af;
    font-size: 13px;
    margin-bottom: 20px;
}

.mvp-table-wrap {
    overflow-x: auto;
}

.mvp-table {
    width: 100%;
    border-collapse: collapse;
    min-width: 850px;
}

.mvp-table th,
.mvp-table td {
    padding: 12px 10px;
    text-align: left;
    border-bottom: 1px solid #30394a;
    white-space: nowrap;
}

.mvp-table th {
    color: #9ca3af;
    font-size: 12px;
    text-transform: uppercase;
}

.mvp-table tr.mvp-selected {
    background: #263247;
}

.mvp-table tbody tr {
    cursor: pointer;
}

.mvp-table tbody tr:hover {
    background: #263247;
}

.mvp-score {
    color: #fbbf24;
    font-weight: bold;
}

.mvp-detail-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
    margin-top: 20px;
}

.mvp-detail {
    background: #202735;
    padding: 14px;
    border-radius: 8px;
}

.mvp-detail-label {
    color: #9ca3af;
    font-size: 12px;
}

.mvp-detail-value {
    font-size: 21px;
    font-weight: bold;
    margin-top: 6px;
}

@media (max-width: 600px) {
    .mvp-section {
        padding: 14px;
    }
}
</style>

<div class="mvp-section" id="mvp-analysis-section">
    <h2>Tournament MVP Analysis</h2>
    <p class="mvp-note">
        Custom player rankings based on the tournament Player Impact Score.
        Players with fewer than five maps remain visible but are marked
        as below the five-map eligibility threshold.
    </p>

    <div class="mvp-table-wrap">
        <table class="mvp-table">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Player</th>
                    <th>Team</th>
                    <th>Impact Score</th>
                    <th>Kills</th>
                    <th>K/D</th>
                    <th>Kills / Map</th>
                    <th>Maps</th>
                </tr>
            </thead>
            <tbody id="mvp_table_body"></tbody>
        </table>
    </div>

    <h3 id="mvp_player_title" style="margin-top:28px;">
        MVP Player Details
    </h3>

    <div class="mvp-detail-grid" id="mvp_detail_grid"></div>

    <div id="mvp_chart" style="margin-top:25px;"></div>
</div>

<script>
const mvpPlayers = MVP_DATA_PLACEHOLDER;

function showMvpPlayer(index) {
    const p = mvpPlayers[index];

    document.getElementById("mvp_player_title").textContent =
        p.player + " — " + p.team;

    document.querySelectorAll("#mvp_table_body tr").forEach(
        (row, i) => row.classList.toggle("mvp-selected", i === index)
    );

    const details = [
        ["Impact Score", p.score],
        ["Total Kills", p.kills],
        ["Total Deaths", p.deaths],
        ["K/D Ratio", p.kd],
        ["Kills per Round", p.kpr],
        ["Average Kills / Map", p.avg_kills],
        ["Median Kills / Map", p.median_kills],
        ["Highest Map Kills", p.highest_kills],
        ["20+ Kill Maps", p.maps_20_plus],
        ["Maps Played", p.maps],
        ["Five-Map Eligibility", p.eligible ? "Eligible" : "Below threshold"]
    ];

    document.getElementById("mvp_detail_grid").innerHTML =
        details.map(d => `
            <div class="mvp-detail">
                <div class="mvp-detail-label">${d[0]}</div>
                <div class="mvp-detail-value">${d[1]}</div>
            </div>
        `).join("");

    const top = mvpPlayers.slice(0, 10);

    Plotly.react("mvp_chart", [{
        type: "bar",
        orientation: "h",
        x: top.map(p => p.score).reverse(),
        y: top.map(p => p.player).reverse(),
        marker: {color: "#60a5fa"},
        customdata: top.map(p => p.team).reverse(),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Team: %{customdata}<br>" +
            "Impact Score: %{x:.2f}<extra></extra>"
    }], {
        title: "Top 10 Player Impact Scores",
        template: "plotly_dark",
        paper_bgcolor: "#151923",
        plot_bgcolor: "#151923",
        font: {color: "#e5e7eb"},
        height: 430,
        xaxis: {title: "Player Impact Score", range: [0, 100]},
        margin: {l: 110, r: 30, t: 65, b: 55}
    }, {responsive: true, displaylogo: false});
}

document.getElementById("mvp_table_body").innerHTML =
    mvpPlayers.map((p, i) => `
        <tr onclick="showMvpPlayer(${i})"
            class="${i === 0 ? "mvp-selected" : ""}">
            <td>${p.rank}</td>
            <td><b>${p.player}</b></td>
            <td>${p.team}</td>
            <td class="mvp-score">${p.score.toFixed(2)}</td>
            <td>${p.kills}</td>
            <td>${p.kd.toFixed(2)}</td>
            <td>${p.avg_kills.toFixed(2)}</td>
            <td>${p.maps}</td>
        </tr>
    `).join("");

showMvpPlayer(0);
</script>
"""

mvp_section = mvp_section.replace(
    "MVP_DATA_PLACEHOLDER",
    mvp_json
)

html = html.replace(
    script_marker,
    mvp_section + "\n" + script_marker,
    1
)

OUTPUT.write_text(html, encoding="utf-8")

print("\nMVP ANALYSIS ADDED")
print("=" * 50)
print(f"Output: {OUTPUT}")
print(f"Players ranked: {len(mvp)}")
print(f"Top player: {mvp.iloc[0]['player']}")
print(f"Top impact score: {mvp.iloc[0]['player_impact_score']:.2f}")
print("MVP leaderboard: Enabled")
print("Player detail selector: Enabled")
print("Top 10 chart: Enabled")
