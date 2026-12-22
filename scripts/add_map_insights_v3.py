
import json
import pandas as pd
from pathlib import Path

ROOT = Path(r"E:\ED7\Valorant-Analytics")
DATA = ROOT / "data"
OUTPUT = ROOT / "visualizations" / "champions_shanghai_dashboard_v3.html"

print("Loading map datasets...")

maps = pd.read_csv(DATA / "map_statistics.csv")
teams = pd.read_csv(DATA / "team_map_performance.csv")
players = pd.read_csv(DATA / "player_map_performance_detailed.csv")

# Sort maps by frequency.
maps = maps.sort_values("maps_played", ascending=False)

map_names = maps["map"].tolist()

def clean_number(value, decimals=2):
    if pd.isna(value):
        return 0
    return round(float(value), decimals)

# Overall map statistics.
map_records = []

for _, row in maps.iterrows():
    map_records.append({
        "map": str(row["map"]),
        "played": int(row["maps_played"]),
        "rounds": int(row["total_rounds"]),
        "average_rounds": clean_number(row["average_rounds_per_map"])
    })

# Team performance by map.
team_records = []

for _, row in teams.iterrows():
    team_records.append({
        "team": str(row["team"]),
        "map": str(row["map"]),
        "played": int(row["maps_played"]),
        "wins": int(row["wins"]),
        "losses": int(row["losses"]),
        "rate": clean_number(row["win_rate"]),
        "rounds_won": int(row["rounds_won"]),
        "rounds_lost": int(row["rounds_lost"])
    })

# Player performance by map.
player_records = []

for _, row in players.iterrows():
    player_records.append({
        "player": str(row["player"]),
        "team": str(row["team"]),
        "map": str(row["map"]),
        "played": int(row["maps_played"]),
        "kills": int(row["kills"]),
        "deaths": int(row["deaths"]),
        "kd": clean_number(row["kd_ratio"]),
        "kpr": clean_number(row["kills_per_round"], 3),
        "average_kills": clean_number(row["average_kills_per_map"])
    })

map_json = json.dumps(map_records)
team_json = json.dumps(team_records)
player_json = json.dumps(player_records)

if not OUTPUT.exists():
    raise FileNotFoundError(f"Dashboard not found: {OUTPUT}")

html = OUTPUT.read_text(encoding="utf-8")

if "map-insights-section" in html:
    raise RuntimeError(
        "Map Insights already exists. Regenerate the base V3 dashboard first."
    )

script_marker = "</div>\n\n<script>"

if script_marker not in html:
    raise RuntimeError("Could not find dashboard insertion point.")

map_section = r"""
<style>
.map-insights-section {
    margin-top: 35px;
    padding: 25px;
    background: #151923;
    border: 1px solid #30394a;
    border-radius: 12px;
}

.map-insights-section h2 {
    margin-top: 0;
}

.map-insights-note {
    color: #9ca3af;
    font-size: 13px;
    margin-bottom: 20px;
}

.map-insights-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 15px;
    margin: 20px 0;
}

.map-insights-card {
    background: #202735;
    padding: 17px;
    border-radius: 8px;
}

.map-insights-label {
    color: #9ca3af;
    font-size: 12px;
}

.map-insights-value {
    font-size: 24px;
    font-weight: bold;
    margin-top: 7px;
}

.map-insights-control {
    margin: 20px 0;
}

.map-insights-control label {
    display: block;
    margin-bottom: 8px;
    font-weight: bold;
}

.map-insights-control select {
    width: 100%;
    max-width: 350px;
    padding: 10px;
    background: #202735;
    color: #e5e7eb;
    border: 1px solid #465267;
    border-radius: 6px;
}

.map-insights-chart {
    margin-top: 25px;
}

.map-insights-table-wrap {
    overflow-x: auto;
    margin-top: 20px;
}

.map-insights-table {
    width: 100%;
    border-collapse: collapse;
    min-width: 650px;
}

.map-insights-table th,
.map-insights-table td {
    padding: 11px;
    text-align: left;
    border-bottom: 1px solid #30394a;
}

.map-insights-table th {
    color: #9ca3af;
    font-size: 12px;
    text-transform: uppercase;
}

@media (max-width: 600px) {
    .map-insights-section {
        padding: 14px;
    }
}
</style>

<div class="map-insights-section" id="map-insights-section">

    <h2>Map Insights</h2>

    <p class="map-insights-note">
        Explore map popularity, team win rates, and individual
        player performance across the tournament.
    </p>

    <div class="map-insights-grid">
        <div class="map-insights-card">
            <div class="map-insights-label">Unique Maps</div>
            <div class="map-insights-value" id="mi_total_maps"></div>
        </div>

        <div class="map-insights-card">
            <div class="map-insights-label">Total Maps Played</div>
            <div class="map-insights-value" id="mi_total_played"></div>
        </div>

        <div class="map-insights-card">
            <div class="map-insights-label">Most Played Map</div>
            <div class="map-insights-value" id="mi_popular_map"></div>
        </div>

        <div class="map-insights-card">
            <div class="map-insights-label">Most Played Map Count</div>
            <div class="map-insights-value" id="mi_popular_count"></div>
        </div>
    </div>

    <div id="mi_popularity_chart" class="map-insights-chart"></div>

    <div class="map-insights-control">
        <label for="mi_map_select">Select a Map</label>
        <select id="mi_map_select"></select>
    </div>

    <div class="map-insights-grid">
        <div class="map-insights-card">
            <div class="map-insights-label">Selected Map</div>
            <div class="map-insights-value" id="mi_selected_map"></div>
        </div>

        <div class="map-insights-card">
            <div class="map-insights-label">Maps Played</div>
            <div class="map-insights-value" id="mi_selected_played"></div>
        </div>

        <div class="map-insights-card">
            <div class="map-insights-label">Average Rounds</div>
            <div class="map-insights-value" id="mi_selected_rounds"></div>
        </div>
    </div>

    <h3>Team Performance by Map</h3>
    <div id="mi_team_chart" class="map-insights-chart"></div>

    <div class="map-insights-table-wrap">
        <table class="map-insights-table">
            <thead>
                <tr>
                    <th>Team</th>
                    <th>Maps Played</th>
                    <th>Wins</th>
                    <th>Losses</th>
                    <th>Win Rate</th>
                </tr>
            </thead>
            <tbody id="mi_team_table"></tbody>
        </table>
    </div>

    <h3 style="margin-top:30px;">Top Player Performances on Selected Map</h3>
    <div id="mi_player_chart" class="map-insights-chart"></div>

    <div class="map-insights-table-wrap">
        <table class="map-insights-table">
            <thead>
                <tr>
                    <th>Player</th>
                    <th>Team</th>
                    <th>Maps Played</th>
                    <th>Kills</th>
                    <th>Deaths</th>
                    <th>K/D</th>
                    <th>Avg. Kills / Map</th>
                </tr>
            </thead>
            <tbody id="mi_player_table"></tbody>
        </table>
    </div>

</div>

<script>
const miMaps = MAP_DATA_PLACEHOLDER;
const miTeams = TEAM_MAP_DATA_PLACEHOLDER;
const miPlayers = PLAYER_MAP_DATA_PLACEHOLDER;

const miSelect = document.getElementById("mi_map_select");

miMaps.forEach(m => {
    const option = document.createElement("option");
    option.value = m.map;
    option.textContent = m.map;
    miSelect.appendChild(option);
});

document.getElementById("mi_total_maps").textContent =
    miMaps.length;

document.getElementById("mi_total_played").textContent =
    miMaps.reduce((sum, m) => sum + m.played, 0);

const miPopular = miMaps[0];

document.getElementById("mi_popular_map").textContent =
    miPopular.map;

document.getElementById("mi_popular_count").textContent =
    miPopular.played;

Plotly.newPlot("mi_popularity_chart", [{
    type: "bar",
    x: miMaps.map(m => m.map),
    y: miMaps.map(m => m.played),
    marker: {color: "#60a5fa"},
    customdata: miMaps.map(m => [m.rounds, m.average_rounds]),
    hovertemplate:
        "<b>%{x}</b><br>" +
        "Maps played: %{y}<br>" +
        "Total rounds: %{customdata[0]}<br>" +
        "Average rounds: %{customdata[1]:.1f}" +
        "<extra></extra>"
}], {
    title: "Map Popularity",
    template: "plotly_dark",
    paper_bgcolor: "#151923",
    plot_bgcolor: "#151923",
    font: {color: "#e5e7eb"},
    height: 400,
    yaxis: {title: "Maps Played"},
    xaxis: {title: "Map"},
    margin: {l: 55, r: 30, t: 65, b: 60}
}, {responsive: true, displaylogo: false});

function updateMapInsights() {
    const selected = miSelect.value;

    const mapInfo = miMaps.find(m => m.map === selected);

    document.getElementById("mi_selected_map").textContent =
        selected;

    document.getElementById("mi_selected_played").textContent =
        mapInfo.played;

    document.getElementById("mi_selected_rounds").textContent =
        mapInfo.average_rounds.toFixed(1);

    // Team map results.
    const selectedTeams = miTeams
        .filter(t => t.map === selected)
        .sort((a, b) => b.rate - a.rate);

    Plotly.react("mi_team_chart", [{
        type: "bar",
        orientation: "h",
        x: selectedTeams.map(t => t.rate),
        y: selectedTeams.map(t => t.team),
        marker: {color: "#60a5fa"},
        customdata: selectedTeams.map(t =>
            [t.wins, t.losses, t.played]
        ),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Win rate: %{x:.1f}%<br>" +
            "Wins: %{customdata[0]}<br>" +
            "Losses: %{customdata[1]}<br>" +
            "Maps played: %{customdata[2]}" +
            "<extra></extra>"
    }], {
        title: "Team Win Rates on " + selected,
        template: "plotly_dark",
        paper_bgcolor: "#151923",
        plot_bgcolor: "#151923",
        font: {color: "#e5e7eb"},
        height: Math.max(350, selectedTeams.length * 32),
        xaxis: {title: "Win Rate (%)", range: [0, 100]},
        margin: {l: 130, r: 30, t: 65, b: 50}
    }, {responsive: true, displaylogo: false});

    document.getElementById("mi_team_table").innerHTML =
        selectedTeams.map(t => `
            <tr>
                <td><b>${t.team}</b></td>
                <td>${t.played}</td>
                <td>${t.wins}</td>
                <td>${t.losses}</td>
                <td>${t.rate.toFixed(1)}%</td>
            </tr>
        `).join("");

    // Player performances on selected map.
    const selectedPlayers = miPlayers
        .filter(p => p.map === selected)
        .sort((a, b) => b.average_kills - a.average_kills);

    const topPlayers = selectedPlayers.slice(0, 10);

    Plotly.react("mi_player_chart", [{
        type: "bar",
        orientation: "h",
        x: topPlayers.map(p => p.average_kills).reverse(),
        y: topPlayers.map(p => p.player).reverse(),
        marker: {color: "#f59e0b"},
        customdata: topPlayers.map(p =>
            [p.team, p.kd, p.kills, p.deaths]
        ).reverse(),
        hovertemplate:
            "<b>%{y}</b><br>" +
            "Team: %{customdata[0]}<br>" +
            "Average kills: %{x:.2f}<br>" +
            "K/D: %{customdata[1]:.2f}<br>" +
            "Kills: %{customdata[2]}<br>" +
            "Deaths: %{customdata[3]}" +
            "<extra></extra>"
    }], {
        title: "Top 10 Players by Average Kills on " + selected,
        template: "plotly_dark",
        paper_bgcolor: "#151923",
        plot_bgcolor: "#151923",
        font: {color: "#e5e7eb"},
        height: 430,
        xaxis: {title: "Average Kills per Map"},
        margin: {l: 110, r: 30, t: 65, b: 55}
    }, {responsive: true, displaylogo: false});

    document.getElementById("mi_player_table").innerHTML =
        topPlayers.map(p => `
            <tr>
                <td><b>${p.player}</b></td>
                <td>${p.team}</td>
                <td>${p.played}</td>
                <td>${p.kills}</td>
                <td>${p.deaths}</td>
                <td>${p.kd.toFixed(2)}</td>
                <td>${p.average_kills.toFixed(2)}</td>
            </tr>
        `).join("");
}

miSelect.addEventListener("change", updateMapInsights);

miSelect.value = miMaps[0].map;
updateMapInsights();
</script>
"""

map_section = map_section.replace(
    "TEAM_MAP_DATA_PLACEHOLDER", team_json
)

map_section = map_section.replace(
    "PLAYER_MAP_DATA_PLACEHOLDER", player_json
)

map_section = map_section.replace(
    "MAP_DATA_PLACEHOLDER", map_json
)
html = html.replace(
    script_marker,
    map_section + "\n" + script_marker,
    1
)

OUTPUT.write_text(html, encoding="utf-8")

print("\nMAP INSIGHTS ADDED")
print("=" * 50)
print(f"Output: {OUTPUT}")
print(f"Unique maps: {len(map_records)}")
print(f"Team/map records: {len(team_records)}")
print(f"Player/map records: {len(player_records)}")
print("Map popularity chart: Enabled")
print("Team map comparison: Enabled")
print("Player map performance: Enabled")
print("Map selector: Enabled")
