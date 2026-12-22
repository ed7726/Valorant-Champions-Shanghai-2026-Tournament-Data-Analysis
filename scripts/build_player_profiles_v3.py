
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import json
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = ROOT / "visualizations" / "champions_shanghai_dashboard_v3.html"

print("Loading player datasets...")

performance = pd.read_csv(DATA / "player_performance.csv")
impact = pd.read_csv(DATA / "player_impact_scores.csv")
consistency = pd.read_csv(DATA / "player_consistency.csv")
map_data = pd.read_csv(DATA / "player_map_performance_detailed.csv")

# Combine the player datasets.
players = performance.merge(
    impact,
    on=["player", "team"],
    suffixes=("", "_impact")
).merge(
    consistency,
    on=["player", "team"],
    suffixes=("", "_consistency")
)

players = players.sort_values("player_impact_score", ascending=False)

# Create a lookup containing each player's map records.
map_lookup = {}

for player in players["player"]:
    subset = map_data[map_data["player"] == player].copy()
    subset = subset.sort_values("map")

    map_lookup[player] = subset[
        ["map", "kills", "deaths", "kd_ratio", "rounds_played"]
    ].to_dict("records")

# Player profile data for JavaScript.
profile_data = {}

for _, row in players.iterrows():
    name = row["player"]

    profile_data[name] = {
        "team": str(row["team"]),
        "rank": int(row["overall_rank"]),
        "impact": float(row["player_impact_score"]),
        "matches": int(row["matches_played"]),
        "maps": int(row["maps_played"]),
        "kills": int(row["kills"]),
        "deaths": int(row["deaths"]),
        "kd": float(row["kd_ratio"]),
        "kpr": float(row["kills_per_round"]),
        "avg": float(row["average_kills_per_map"]),
        "median": float(row["median_kills_per_map"]),
        "highest": int(row["highest_kills_on_map"]),
        "lowest": int(row["lowest_kills_on_map"]),
        "std": float(row["kill_standard_deviation"]),
        "twenty": int(row["maps_with_20_plus_kills"]),
        "score_kpr": float(row["score_kills_per_round"]),
        "score_kd": float(row["score_kd_ratio"]),
        "score_avg": float(row["score_average_kills"]),
        "score_consistency": float(row["score_consistency"]),
        "score_participation": float(row["score_participation"]),
        "map_data": map_lookup[name]
    }

player_names = list(profile_data.keys())
first_player = player_names[0]

# Initial map chart.
initial_maps = profile_data[first_player]["map_data"]

fig = go.Figure()

fig.add_trace(go.Bar(
    x=[m["map"] for m in initial_maps],
    y=[m["kills"] for m in initial_maps],
    name="Kills",
    marker=dict(color="#e94560"),
    customdata=[[m["deaths"], m["kd_ratio"]] for m in initial_maps],
    hovertemplate=(
        "<b>%{x}</b><br>"
        "Kills: %{y}<br>"
        "Deaths: %{customdata[0]}<br>"
        "K/D: %{customdata[1]:.2f}"
        "<extra></extra>"
    )
))

fig.update_layout(
    title=f"Map-by-Map Kills — {first_player}",
    template="plotly_dark",
    paper_bgcolor="#151923",
    plot_bgcolor="#151923",
    font=dict(color="#e5e7eb"),
    height=400,
    margin=dict(l=50, r=30, t=65, b=55),
    xaxis_title="Map",
    yaxis_title="Kills",
    showlegend=False
)

chart_html = pio.to_html(
    fig,
    full_html=False,
    include_plotlyjs=True,
    config={"responsive": True, "displaylogo": False},
    div_id="player_map_chart"
)

profile_json = json.dumps(profile_data)

html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>VALORANT Champions Shanghai 2026 — Dashboard V3</title>

<style>
* {{ box-sizing: border-box; }}

body {{
    margin: 0;
    padding: 30px;
    background: #0d111b;
    color: #e5e7eb;
    font-family: Arial, sans-serif;
}}

.container {{
    max-width: 1500px;
    margin: auto;
}}

header {{ margin-bottom: 30px; }}

h1 {{ font-size: 30px; margin-bottom: 8px; }}

.subtitle {{ color: #9ca3af; }}

.panel {{
    background: #151923;
    border: 1px solid #293142;
    border-radius: 10px;
    padding: 22px;
    margin-bottom: 20px;
}}

.controls {{
    display: flex;
    align-items: center;
    gap: 15px;
    flex-wrap: wrap;
}}

select {{
    background: #242b3a;
    color: white;
    border: 1px solid #46516a;
    border-radius: 6px;
    padding: 11px;
    min-width: 230px;
    font-size: 15px;
}}

.section-title {{
    font-size: 21px;
    margin: 30px 0 15px;
}}

.profile-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 15px;
}}

.profile-name {{ font-size: 25px; font-weight: bold; }}

.profile-team {{ color: #9ca3af; margin-top: 6px; }}

.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
}}

.kpi {{
    background: #202635;
    border-radius: 8px;
    padding: 18px;
}}

.kpi-value {{
    font-size: 26px;
    font-weight: bold;
}}

.kpi-label {{
    color: #9ca3af;
    font-size: 13px;
    margin-top: 7px;
}}

.score-grid {{
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 12px;
}}

.score {{
    background: #202635;
    border-radius: 8px;
    padding: 16px;
}}

.score-value {{
    font-size: 22px;
    font-weight: bold;
}}

.score-label {{
    color: #9ca3af;
    font-size: 12px;
    margin-top: 7px;
}}

.chart-panel {{ min-width: 0; overflow: hidden; }}

.note {{
    color: #9ca3af;
    font-size: 12px;
    margin-top: 12px;
}}

@media (max-width: 850px) {{
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
    .score-grid {{ grid-template-columns: repeat(2, 1fr); }}
    body {{ padding: 12px; }}
}}

@media (max-width: 450px) {{
    .kpi-grid {{ grid-template-columns: 1fr 1fr; }}
    .score-grid {{ grid-template-columns: 1fr 1fr; }}
}}
</style>
</head>

<body>
<div class="container">

<header>
    <h1>VALORANT Champions Shanghai 2026</h1>
    <div class="subtitle">Dashboard V3 — Advanced Player Profiles</div>
</header>

<section class="panel">
    <div class="controls">
        <label for="player_select"><b>Select Player:</b></label>
        <select id="player_select">
            {"".join(f'<option value="{escape(p, quote=True)}">{escape(p)}</option>' for p in player_names)}
        </select>
    </div>
</section>

<section class="panel">
    <div class="profile-header">
        <div>
            <div class="profile-name" id="player_name"></div>
            <div class="profile-team" id="player_team"></div>
        </div>
        <div id="player_rank"></div>
    </div>
</section>

<h2 class="section-title">Performance Overview</h2>

<div class="kpi-grid" id="kpi_grid"></div>

<h2 class="section-title">Player Impact Breakdown</h2>

<section class="panel">
    <div class="score-grid" id="score_grid"></div>
    <div class="note">
        Category scores are percentile-based components of the custom
        Player Impact Score, not official VALORANT ratings.
    </div>
</section>

<h2 class="section-title">Map-by-Map Performance</h2>

<section class="panel chart-panel">
    {chart_html}
</section>

</div>

<script>
const profiles = {profile_json};

const selector = document.getElementById("player_select");

function format(value, decimals=2) {{
    return Number(value).toFixed(decimals);
}}

function showPlayer(name) {{
    const p = profiles[name];

    document.getElementById("player_name").textContent = name;
    document.getElementById("player_team").textContent = p.team;
    document.getElementById("player_rank").textContent =
        "Impact Rank #" + p.rank + " | Impact Score: " + format(p.impact);

    const metrics = [
        ["Total Kills", p.kills],
        ["Total Deaths", p.deaths],
        ["K/D Ratio", format(p.kd)],
        ["Kills per Round", format(p.kpr, 3)],
        ["Average Kills / Map", format(p.avg)],
        ["Median Kills / Map", format(p.median)],
        ["Highest Kills on Map", p.highest],
        ["Lowest Kills on Map", p.lowest],
        ["Maps Played", p.maps],
        ["Matches Played", p.matches],
        ["20+ Kill Maps", p.twenty],
        ["Kill Standard Deviation", format(p.std)]
    ];

    document.getElementById("kpi_grid").innerHTML =
        metrics.map(([label, value]) => `
            <div class="kpi">
                <div class="kpi-value">${{value}}</div>
                <div class="kpi-label">${{label}}</div>
            </div>
        `).join("");

    const scores = [
        ["Kills per Round", p.score_kpr],
        ["K/D Ratio", p.score_kd],
        ["Average Kills", p.score_avg],
        ["Consistency", p.score_consistency],
        ["Participation", p.score_participation]
    ];

    document.getElementById("score_grid").innerHTML =
        scores.map(([label, value]) => `
            <div class="score">
                <div class="score-value">${{format(value, 1)}}/100</div>
                <div class="score-label">${{label}}</div>
            </div>
        `).join("");

    const maps = p.map_data;

    Plotly.react("player_map_chart", [{{
        type: "bar",
        x: maps.map(m => m.map),
        y: maps.map(m => m.kills),
        marker: {{color: "#e94560"}},
        customdata: maps.map(m => [m.deaths, m.kd_ratio]),
        hovertemplate:
            "<b>%{{x}}</b><br>" +
            "Kills: %{{y}}<br>" +
            "Deaths: %{{customdata[0]}}<br>" +
            "K/D: %{{customdata[1]:.2f}}" +
            "<extra></extra>"
    }}], {{
        title: "Map-by-Map Kills — " + name,
        template: "plotly_dark",
        paper_bgcolor: "#151923",
        plot_bgcolor: "#151923",
        font: {{color: "#e5e7eb"}},
        height: 400,
        margin: {{l: 50, r: 30, t: 65, b: 55}},
        xaxis: {{title: "Map"}},
        yaxis: {{title: "Kills"}}
    }}, {{responsive: true, displaylogo: false}});
}}

selector.addEventListener("change", () => showPlayer(selector.value));

showPlayer(selector.value);
</script>

</body>
</html>
"""

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(html, encoding="utf-8")

print("\nPLAYER PROFILE DASHBOARD CREATED")
print("=" * 50)
print(f"Output: {OUTPUT}")
print(f"Players available: {len(players)}")
print(f"Player map records: {len(map_data)}")
print("Interactive player profiles: Enabled")
