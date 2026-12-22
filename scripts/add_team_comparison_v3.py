
import pandas as pd
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = ROOT / "visualizations" / "champions_shanghai_dashboard_v3.html"

print("Loading team datasets...")

teams = pd.read_csv(DATA / "team_performance_rankings.csv")
team_maps = pd.read_csv(DATA / "team_map_performance.csv")

team_data = {}

for _, row in teams.iterrows():
    name = row["team"]

    map_rows = team_maps[team_maps["team"] == name]

    team_data[name] = {
        "rank": int(row["rank"]),
        "score": float(row["team_performance_score"]),
        "matches": int(row["matches_played"]),
        "wins": int(row["matches_won"]),
        "match_rate": float(row["match_win_rate"]) * 100,
        "maps": int(row["maps_played"]),
        "map_wins": int(row["maps_won"]),
        "map_rate": float(row["map_win_rate"]) * 100,
        "kills": int(row["total_kills"]),
        "deaths": int(row["total_deaths"]),
        "kd": float(row["team_kd"]),
        "rounds_won": int(row["rounds_won"]),
        "rounds_played": int(row["rounds_played"]),
        "round_rate": float(row["round_win_rate"]) * 100,
        "player_impact": float(row["average_player_impact"]),
        "map_data": [
            {
                "map": str(m["map"]),
                "played": int(m["maps_played"]),
                "wins": int(m["wins"]),
                "losses": int(m["losses"]),
                "rate": float(m["win_rate"]) * 100
            }
            for _, m in map_rows.iterrows()
        ]
    }

team_names = sorted(team_data.keys())
team_json = json.dumps(team_data).replace("</", "<\\/")

if not OUTPUT.exists():
    raise FileNotFoundError(f"Dashboard not found: {OUTPUT}")

html = OUTPUT.read_text(encoding="utf-8")

# Prevent accidentally inserting the feature twice.
if "team_comparison_section" in html:
    raise RuntimeError(
        "Team comparison already exists. "
        "Regenerate the player dashboard before running this script again."
    )

# Insert the comparison section before the container closes.
section_marker = "\n</div>\n\n<script>"

if section_marker not in html:
    raise RuntimeError("Could not find the dashboard insertion point.")

section = """
<h2 class="section-title">Team Comparison</h2>

<section class="panel">
    <div class="team-selectors">
        <div>
            <label for="team_a"><b>Team A</b></label>
            <select id="team_a"></select>
        </div>

        <div>
            <label for="team_b"><b>Team B</b></label>
            <select id="team_b"></select>
        </div>
    </div>
</section>

<section class="panel">
    <h3 id="comparison_title">Team Performance Comparison</h3>
    <div id="team_metrics" class="team-metrics"></div>
</section>

<section class="panel chart-panel">
    <div id="team_rate_chart"></div>
</section>

<section class="panel chart-panel">
    <div id="team_map_chart"></div>
</section>

"""

# Add CSS before the closing style tag.
css_marker = "</style>"

css = """
.team-selectors {
    display: flex;
    gap: 25px;
    flex-wrap: wrap;
}

.team-selectors div {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.team-metrics {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
}

.comparison-metric {
    background: #202635;
    border-radius: 8px;
    padding: 17px;
}

.comparison-label {
    color: #9ca3af;
    font-size: 13px;
    margin-bottom: 12px;
}

.comparison-values {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    font-size: 18px;
    font-weight: bold;
}

.team-a-value { color: #60a5fa; }
.team-b-value { color: #f59e0b; }

@media (max-width: 600px) {
    .team-metrics {
        grid-template-columns: 1fr;
    }
}
"""

if css_marker not in html:
    raise RuntimeError("Could not find CSS insertion point.")

html = html.replace(css_marker, css + "\n" + css_marker, 1)
html = html.replace(section_marker, "\n" + section + section_marker, 1)

# Add team data and comparison functions to the existing JavaScript.
script_marker = "const profiles = "

if script_marker not in html:
    raise RuntimeError("Could not find existing player JavaScript.")

team_script = """
const teamProfiles = TEAM_DATA_PLACEHOLDER;
const teamNames = Object.keys(teamProfiles).sort();

const teamASelect = document.getElementById("team_a");
const teamBSelect = document.getElementById("team_b");

teamNames.forEach(name => {
    teamASelect.add(new Option(name, name));
    teamBSelect.add(new Option(name, name));
});

// Start with the top two ranked teams.
const rankedTeams = [...teamNames].sort(
    (a, b) => teamProfiles[a].rank - teamProfiles[b].rank
);

teamASelect.value = rankedTeams[0];
teamBSelect.value = rankedTeams[1];

function comparisonMetric(label, a, b, decimals=1) {
    return `
        <div class="comparison-metric">
            <div class="comparison-label">${label}</div>
            <div class="comparison-values">
                <span class="team-a-value">${Number(a).toFixed(decimals)}</span>
                <span class="team-b-value">${Number(b).toFixed(decimals)}</span>
            </div>
        </div>
    `;
}

function updateTeamComparison() {
    const nameA = teamASelect.value;
    const nameB = teamBSelect.value;

    const a = teamProfiles[nameA];
    const b = teamProfiles[nameB];

    document.getElementById("comparison_title").textContent =
        nameA + " vs " + nameB;

    document.getElementById("team_metrics").innerHTML = [
        comparisonMetric("Tournament Rank", "#" + a.rank, "#" + b.rank, 0),
        comparisonMetric("Performance Score", a.score, b.score, 2),
        comparisonMetric("Match Win Rate (%)", a.match_rate, b.match_rate),
        comparisonMetric("Map Win Rate (%)", a.map_rate, b.map_rate),
        comparisonMetric("Team K/D", a.kd, b.kd, 2),
        comparisonMetric("Round Win Rate (%)", a.round_rate, b.round_rate),
        comparisonMetric("Average Player Impact", a.player_impact, b.player_impact, 2),
        comparisonMetric("Total Kills", a.kills, b.kills, 0),
        comparisonMetric("Total Deaths", a.deaths, b.deaths, 0),
        comparisonMetric("Matches Won", a.wins, b.wins, 0),
        comparisonMetric("Maps Won", a.map_wins, b.map_wins, 0),
        comparisonMetric("Rounds Won", a.rounds_won, b.rounds_won, 0)
    ].join("");

    // Compare the teams across overall win-rate metrics.
    Plotly.react("team_rate_chart", [
        {
            type: "bar",
            name: nameA,
            x: ["Match Win Rate", "Map Win Rate", "Round Win Rate"],
            y: [a.match_rate, a.map_rate, a.round_rate],
            marker: {color: "#60a5fa"}
        },
        {
            type: "bar",
            name: nameB,
            x: ["Match Win Rate", "Map Win Rate", "Round Win Rate"],
            y: [b.match_rate, b.map_rate, b.round_rate],
            marker: {color: "#f59e0b"}
        }
    ], {
        title: "Overall Win Rate Comparison",
        barmode: "group",
        template: "plotly_dark",
        paper_bgcolor: "#151923",
        plot_bgcolor: "#151923",
        font: {color: "#e5e7eb"},
        height: 400,
        yaxis: {title: "Win Rate (%)", range: [0, 100]},
        margin: {l: 55, r: 30, t: 65, b: 60}
    }, {responsive: true, displaylogo: false});

    // Compare map win rates. Missing maps are shown as zero played
    // with a null win rate, not as a genuine 0% win rate.
    const allMaps = [...new Set([
        ...a.map_data.map(m => m.map),
        ...b.map_data.map(m => m.map)
    ])].sort();

    const mapA = Object.fromEntries(
        a.map_data.map(m => [m.map, m])
    );

    const mapB = Object.fromEntries(
        b.map_data.map(m => [m.map, m])
    );

    Plotly.react("team_map_chart", [
        {
            type: "bar",
            name: nameA,
            x: allMaps,
            y: allMaps.map(m => mapA[m] ? mapA[m].rate : null),
            customdata: allMaps.map(m =>
                mapA[m] ? [mapA[m].wins, mapA[m].losses] : [0, 0]
            ),
            marker: {color: "#60a5fa"},
            hovertemplate:
                "<b>%{x}</b><br>" +
                "Win rate: %{y:.1f}%<br>" +
                "Wins: %{customdata[0]}<br>" +
                "Losses: %{customdata[1]}<extra></extra>"
        },
        {
            type: "bar",
            name: nameB,
            x: allMaps,
            y: allMaps.map(m => mapB[m] ? mapB[m].rate : null),
            customdata: allMaps.map(m =>
                mapB[m] ? [mapB[m].wins, mapB[m].losses] : [0, 0]
            ),
            marker: {color: "#f59e0b"},
            hovertemplate:
                "<b>%{x}</b><br>" +
                "Win rate: %{y:.1f}%<br>" +
                "Wins: %{customdata[0]}<br>" +
                "Losses: %{customdata[1]}<extra></extra>"
        }
    ], {
        title: "Map-by-Map Win Rate Comparison",
        barmode: "group",
        template: "plotly_dark",
        paper_bgcolor: "#151923",
        plot_bgcolor: "#151923",
        font: {color: "#e5e7eb"},
        height: 430,
        yaxis: {title: "Map Win Rate (%)", range: [0, 100]},
        xaxis: {title: "Map"},
        margin: {l: 55, r: 30, t: 65, b: 60}
    }, {responsive: true, displaylogo: false});
}

teamASelect.addEventListener("change", updateTeamComparison);
teamBSelect.addEventListener("change", updateTeamComparison);

updateTeamComparison();

"""

team_script = team_script.replace("TEAM_DATA_PLACEHOLDER", team_json)

html = html.replace(script_marker, team_script + "\n" + script_marker, 1)

OUTPUT.write_text(html, encoding="utf-8")

print("\nTEAM COMPARISON ADDED")
print("=" * 50)
print(f"Output: {OUTPUT}")
print(f"Teams available: {len(team_data)}")
print("Team selectors: Enabled")
print("Overall comparison chart: Enabled")
print("Map comparison chart: Enabled")
