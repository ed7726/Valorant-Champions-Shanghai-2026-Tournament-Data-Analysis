import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from pathlib import Path
from html import escape

# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = ROOT / "visualizations" / "champions_shanghai_dashboard_v2.html"

# ============================================================
# LOAD DATA
# ============================================================

print("Loading tournament datasets...")

teams = pd.read_csv(DATA / "team_performance_rankings.csv")
players = pd.read_csv(DATA / "player_impact_scores.csv")
player_performance = pd.read_csv(DATA / "player_performance.csv")
maps = pd.read_csv(DATA / "map_statistics.csv")
team_maps = pd.read_csv(DATA / "team_map_performance.csv")

print(f"Teams: {len(teams)}")
print(f"Players: {len(players)}")
print(f"Maps: {len(maps)}")

# ============================================================
# TOURNAMENT OVERVIEW
# ============================================================

total_matches = int(teams["matches_played"].sum() / 2)
total_maps = int(maps["maps_played"].sum())
total_rounds = int(maps["total_rounds"].sum())
total_teams = teams["team"].nunique()
total_players = players["player"].nunique()

def kpi_card(label, value):
    return f"""
    <div class="kpi-card">
        <div class="kpi-value">{value:,}</div>
        <div class="kpi-label">{escape(label)}</div>
    </div>
    """

kpi_html = (
    kpi_card("Matches", total_matches)
    + kpi_card("Maps", total_maps)
    + kpi_card("Teams", total_teams)
    + kpi_card("Players", total_players)
    + kpi_card("Rounds", total_rounds)
)

# ============================================================
# COMMON CHART SETTINGS
# ============================================================

def style_chart(fig, title, height=430):
    fig.update_layout(
        title=dict(text=title, x=0.03, xanchor="left"),
        template="plotly_dark",
        paper_bgcolor="#151923",
        plot_bgcolor="#151923",
        font=dict(family="Arial", color="#e5e7eb"),
        height=height,
        margin=dict(l=55, r=35, t=75, b=55),
        hoverlabel=dict(bgcolor="#242b3a")
    )
    return fig

# ============================================================
# CHART 1: TEAM RANKINGS
# ============================================================

team_sorted = teams.sort_values("team_performance_score")

fig_rankings = go.Figure()

fig_rankings.add_trace(go.Bar(
    x=team_sorted["team_performance_score"],
    y=team_sorted["team"],
    orientation="h",
    text=team_sorted["team_performance_score"].round(2),
    textposition="outside",
    customdata=team_sorted[[
        "matches_won",
        "matches_played",
        "maps_won",
        "maps_played"
    ]],
    hovertemplate=(
        "<b>%{y}</b><br>"
        "Performance score: %{x:.2f}<br>"
        "Matches won: %{customdata[0]}/%{customdata[1]}<br>"
        "Maps won: %{customdata[2]}/%{customdata[3]}"
        "<extra></extra>"
    )
))

fig_rankings.update_layout(
    xaxis_title="Weighted Performance Score",
    yaxis_title="",
    showlegend=False
)

style_chart(fig_rankings, "Team Performance Rankings", 600)

# ============================================================
# CHART 2: MATCH WIN RATE VS MAP WIN RATE
# ============================================================

fig_scatter = go.Figure()

fig_scatter.add_trace(go.Scatter(
    x=teams["match_win_rate"] * 100,
    y=teams["map_win_rate"] * 100,
    mode="markers+text",
    text=teams["team"],
    textposition="top center",
    marker=dict(
        size=teams["maps_played"] * 1.5,
        sizemin=10,
        opacity=0.85,
        color=teams["team_performance_score"],
        colorscale="Turbo",
        showscale=True,
        colorbar=dict(title="Team Score")
    ),
    customdata=teams[[
        "matches_played",
        "maps_played",
        "team_performance_score"
    ]],
    hovertemplate=(
        "<b>%{text}</b><br>"
        "Match win rate: %{x:.1f}%<br>"
        "Map win rate: %{y:.1f}%<br>"
        "Matches played: %{customdata[0]}<br>"
        "Maps played: %{customdata[1]}<br>"
        "Team score: %{customdata[2]:.2f}"
        "<extra></extra>"
    )
))

fig_scatter.update_layout(
    xaxis_title="Match Win Rate (%)",
    yaxis_title="Map Win Rate (%)",
    showlegend=False
)

style_chart(fig_scatter, "Match Success vs Map Success")

# ============================================================
# CHART 3: TEAM MAP EXPLORER
# ============================================================

fig_team_explorer = go.Figure()

team_names = sorted(team_maps["team"].unique())

for i, team in enumerate(team_names):
    subset = team_maps[team_maps["team"] == team].sort_values("map")

    fig_team_explorer.add_trace(go.Bar(
        x=subset["map"],
        y=subset["win_rate"] * 100,
        name=team,
        visible=(i == 0),
        customdata=subset[["wins", "losses", "maps_played"]],
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Win rate: %{y:.1f}%<br>"
            "Wins: %{customdata[0]}<br>"
            "Losses: %{customdata[1]}<br>"
            "Maps played: %{customdata[2]}"
            "<extra></extra>"
        )
    ))

team_buttons = []

for i, team in enumerate(team_names):
    visibility = [j == i for j in range(len(team_names))]
    team_buttons.append(dict(
        label=team,
        method="update",
        args=[
            {"visible": visibility},
            {"title": f"Map Performance — {team}"}
        ]
    ))

fig_team_explorer.update_layout(
    updatemenus=[dict(
        buttons=team_buttons,
        direction="down",
        x=1,
        xanchor="right",
        y=1.17,
        yanchor="top"
    )],
    xaxis_title="Map",
    yaxis_title="Map Win Rate (%)",
    yaxis=dict(range=[0, 100]),
    showlegend=False
)

style_chart(fig_team_explorer, f"Map Performance — {team_names[0]}")

# ============================================================
# CHART 4: PLAYER IMPACT RANKINGS
# ============================================================

top_impact = players.sort_values(
    "player_impact_score", ascending=False
).head(15).sort_values("player_impact_score")

fig_impact = go.Figure()

fig_impact.add_trace(go.Bar(
    x=top_impact["player_impact_score"],
    y=top_impact["player"],
    orientation="h",
    text=top_impact["player_impact_score"].round(2),
    textposition="outside",
    customdata=top_impact[["team", "maps_played"]],
    hovertemplate=(
        "<b>%{y}</b><br>"
        "Team: %{customdata[0]}<br>"
        "Impact score: %{x:.2f}<br>"
        "Maps played: %{customdata[1]}"
        "<extra></extra>"
    )
))

fig_impact.update_layout(
    xaxis_title="Player Impact Score",
    showlegend=False
)

style_chart(fig_impact, "Top 15 Players — Impact Score", 550)

# ============================================================
# CHART 5: PLAYER KILL LEADERBOARD
# ============================================================

top_kills = player_performance.sort_values(
    "kills", ascending=False
).head(15).sort_values("kills")

fig_kills = go.Figure()

fig_kills.add_trace(go.Bar(
    x=top_kills["kills"],
    y=top_kills["player"],
    orientation="h",
    text=top_kills["kills"],
    textposition="outside",
    customdata=top_kills[["team", "maps_played", "kd_ratio"]],
    hovertemplate=(
        "<b>%{y}</b><br>"
        "Team: %{customdata[0]}<br>"
        "Kills: %{x}<br>"
        "Maps played: %{customdata[1]}<br>"
        "K/D: %{customdata[2]:.2f}"
        "<extra></extra>"
    )
))

fig_kills.update_layout(
    xaxis_title="Total Kills",
    showlegend=False
)

style_chart(fig_kills, "Top 15 Players — Total Kills", 550)

# ============================================================
# CHART 6: MAP POPULARITY
# ============================================================

map_sorted = maps.sort_values("maps_played", ascending=True)

fig_maps = go.Figure()

fig_maps.add_trace(go.Bar(
    x=map_sorted["maps_played"],
    y=map_sorted["map"],
    orientation="h",
    text=map_sorted["maps_played"],
    textposition="outside",
    customdata=map_sorted[["total_rounds", "average_rounds_per_map"]],
    hovertemplate=(
        "<b>%{y}</b><br>"
        "Maps played: %{x}<br>"
        "Total rounds: %{customdata[0]}<br>"
        "Average rounds per map: %{customdata[1]:.1f}"
        "<extra></extra>"
    )
))

fig_maps.update_layout(
    xaxis_title="Number of Maps",
    showlegend=False
)

style_chart(fig_maps, "Map Popularity")

# ============================================================
# CHART 7: TEAM WIN RATE BY MAP
# ============================================================

heatmap_data = team_maps.pivot(
    index="team",
    columns="map",
    values="win_rate"
) * 100

heatmap_data = heatmap_data.reindex(
    teams.sort_values("rank")["team"]
)

fig_heatmap = go.Figure(data=go.Heatmap(
    z=heatmap_data.values,
    x=heatmap_data.columns.tolist(),
    y=heatmap_data.index.tolist(),
    colorscale="RdYlGn",
    zmin=0,
    zmax=100,
    colorbar=dict(title="Win Rate (%)"),
    hovertemplate=(
        "Team: %{y}<br>"
        "Map: %{x}<br>"
        "Win rate: %{z:.1f}%"
        "<extra></extra>"
    )
))

fig_heatmap.update_layout(
    xaxis_title="Map",
    yaxis_title=""
)

style_chart(fig_heatmap, "Team Win Rate by Map", 650)

# ============================================================
# CHART 8: PLAYER EXPLORER
# ============================================================

score_columns = [
    "score_kills_per_round",
    "score_kd_ratio",
    "score_average_kills",
    "score_consistency",
    "score_participation"
]

score_labels = [
    "Kills per Round",
    "K/D Ratio",
    "Average Kills",
    "Consistency",
    "Participation"
]

player_names = players.sort_values("overall_rank")["player"].tolist()

fig_player_explorer = go.Figure()

for i, player in enumerate(player_names):
    row = players[players["player"] == player].iloc[0]

    values = [row[column] for column in score_columns]

    fig_player_explorer.add_trace(go.Bar(
        x=score_labels,
        y=values,
        name=player,
        visible=(i == 0),
        text=[f"{v:.1f}" for v in values],
        textposition="outside",
        hovertemplate=(
            "%{x}<br>"
            "Category score: %{y:.2f}/100"
            "<extra></extra>"
        )
    ))

player_buttons = []

for i, player in enumerate(player_names):
    visibility = [j == i for j in range(len(player_names))]
    player_buttons.append(dict(
        label=player,
        method="update",
        args=[
            {"visible": visibility},
            {"title": f"Player Profile — {player}"}
        ]
    ))

fig_player_explorer.update_layout(
    updatemenus=[dict(
        buttons=player_buttons,
        direction="down",
        x=1,
        xanchor="right",
        y=1.17,
        yanchor="top"
    )],
    yaxis_title="Category Score (0–100)",
    yaxis=dict(range=[0, 110]),
    showlegend=False
)

style_chart(
    fig_player_explorer,
    f"Player Profile — {player_names[0]}",
    480
)

# ============================================================
# EXPORT DASHBOARD
# ============================================================

print("\nBuilding dashboard HTML...")

charts = [
    ("rankings", fig_rankings),
    ("scatter", fig_scatter),
    ("team_explorer", fig_team_explorer),
    ("impact", fig_impact),
    ("kills", fig_kills),
    ("maps", fig_maps),
    ("heatmap", fig_heatmap),
    ("player_explorer", fig_player_explorer)
]

chart_html = []

for i, (chart_id, fig) in enumerate(charts):
    include_js = True if i == 0 else False

    html = pio.to_html(
        fig,
        full_html=False,
        include_plotlyjs=include_js,
        config={
            "responsive": True,
            "displaylogo": False
        },
        div_id=chart_id
    )

    chart_html.append(f"""
    <section class="chart-card">
        {html}
    </section>
    """)

dashboard_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VALORANT Champions Shanghai 2026 — Dashboard V2</title>

    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            padding: 30px;
            background: #0d111b;
            color: #e5e7eb;
            font-family: Arial, sans-serif;
        }}

        .container {{
            max-width: 1800px;
            margin: auto;
        }}

        header {{
            margin-bottom: 30px;
        }}

        h1 {{
            font-size: 32px;
            margin-bottom: 8px;
        }}

        .subtitle {{
            color: #9ca3af;
            font-size: 15px;
        }}

        .section-title {{
            font-size: 21px;
            margin: 35px 0 15px;
        }}

        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 15px;
            margin-bottom: 30px;
        }}

        .kpi-card {{
            background: #151923;
            border: 1px solid #293142;
            border-radius: 10px;
            padding: 22px;
            text-align: center;
        }}

        .kpi-value {{
            font-size: 32px;
            font-weight: bold;
            color: #ffffff;
        }}

        .kpi-label {{
            color: #9ca3af;
            margin-top: 8px;
            font-size: 14px;
        }}

        .dashboard-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 18px;
        }}

        .chart-card {{
            min-width: 0;
            background: #151923;
            border: 1px solid #293142;
            border-radius: 10px;
            padding: 8px;
            overflow: hidden;
        }}

        .wide {{
            grid-column: 1 / -1;
        }}

        footer {{
            color: #6b7280;
            font-size: 12px;
            text-align: center;
            margin-top: 35px;
        }}

        @media (max-width: 1000px) {{
            .dashboard-grid {{
                grid-template-columns: 1fr;
            }}

            .kpi-grid {{
                grid-template-columns: repeat(2, 1fr);
            }}

            body {{
                padding: 12px;
            }}
        }}
    </style>
</head>

<body>
<div class="container">

    <header>
        <h1>VALORANT Champions Shanghai 2026</h1>
        <div class="subtitle">
            Tournament Analytics Dashboard — Version 2
        </div>
    </header>

    <h2 class="section-title">Tournament Overview</h2>

    <div class="kpi-grid">
        {kpi_html}
    </div>

    <h2 class="section-title">Team Analytics</h2>

    <div class="dashboard-grid">
        <div class="wide">
            {chart_html[0]}
        </div>

        {chart_html[1]}
        {chart_html[2]}

        <div class="wide">
            {chart_html[6]}
        </div>

        {chart_html[5]}
    </div>

    <h2 class="section-title">Player Analytics</h2>

    <div class="dashboard-grid">
        {chart_html[3]}
        {chart_html[4]}

        <div class="wide">
            {chart_html[7]}
        </div>
    </div>

    <footer>
        Data source: GRID Riot Games Open Access API |
        Custom analytics and weighted rankings
    </footer>

</div>
</body>
</html>
"""

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(dashboard_html, encoding="utf-8")

print("\nDASHBOARD V2 CREATED")
print("=" * 55)
print(f"Output: {OUTPUT}")
print(f"Charts: {len(charts)}")
print(f"Teams: {total_teams}")
print(f"Players: {total_players}")
print(f"Maps: {total_maps}")
print(f"Matches: {total_matches}")
print(f"Rounds: {total_rounds}")