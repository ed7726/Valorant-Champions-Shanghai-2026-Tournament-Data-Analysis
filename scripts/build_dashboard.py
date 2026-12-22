
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

# --------------------------------------------------
# FILE LOCATIONS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = ROOT / "visualizations"

OUTPUT.mkdir(exist_ok=True)

print("Loading tournament datasets...")

teams = pd.read_csv(DATA / "team_performance_rankings.csv")
players = pd.read_csv(DATA / "player_impact_scores.csv")
performance = pd.read_csv(DATA / "player_performance.csv")
maps = pd.read_csv(DATA / "map_statistics.csv")
team_maps = pd.read_csv(DATA / "team_map_performance.csv")

print(f"Teams: {len(teams)}")
print(f"Players: {len(players)}")
print(f"Player performance records: {len(performance)}")
print(f"Maps: {len(maps)}")
print(f"Team/map records: {len(team_maps)}")

# --------------------------------------------------
# PREPARE DATA
# --------------------------------------------------

teams = teams.sort_values("rank")

players = players.sort_values(
    "player_impact_score", ascending=False
)

performance = performance.sort_values(
    "kills", ascending=False
)

maps = maps.sort_values(
    "maps_played", ascending=False
)

# Top 15 players for the charts.
top_impact = players.head(15).sort_values(
    "player_impact_score", ascending=True
)

top_kills = performance.head(15).sort_values(
    "kills", ascending=True
)

# Team/map win-rate matrix.
map_order = maps["map"].tolist()
team_order = teams["team"].tolist()

heatmap_data = team_maps.pivot(
    index="team",
    columns="map",
    values="win_rate"
)

heatmap_data = heatmap_data.reindex(
    index=team_order,
    columns=map_order
)

heatmap_played = team_maps.pivot(
    index="team",
    columns="map",
    values="maps_played"
)

heatmap_played = heatmap_played.reindex(
    index=team_order,
    columns=map_order
)

# --------------------------------------------------
# CREATE DASHBOARD LAYOUT
# --------------------------------------------------

fig = make_subplots(
    rows=3,
    cols=2,
    specs=[
        [{"type": "xy"}, {"type": "xy"}],
        [{"type": "xy"}, {"type": "xy"}],
        [{"type": "xy"}, {"type": "heatmap"}]
    ],
    subplot_titles=(
        "Team Performance Rankings",
        "Match Win Rate vs. Map Win Rate",
        "Top 15 Players by Impact Score",
        "Top 15 Players by Total Kills",
        "Map Popularity",
        "Team Win Rate by Map"
    ),
    vertical_spacing=0.12,
    horizontal_spacing=0.13
)

# --------------------------------------------------
# CHART 1: TEAM PERFORMANCE RANKINGS
# --------------------------------------------------

fig.add_trace(
    go.Bar(
        x=teams["team_performance_score"],
        y=teams["team"],
        orientation="h",
        marker=dict(
            color=teams["team_performance_score"],
            colorscale="Viridis",
            showscale=False
        ),
        text=teams["team_performance_score"].round(2),
        textposition="outside",
        customdata=teams[
            ["matches_played", "match_win_rate",
             "map_win_rate", "team_kd"]
        ],
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Performance Score: %{x:.2f}<br>"
            "Matches: %{customdata[0]}<br>"
            "Match Win Rate: %{customdata[1]:.2f}%<br>"
            "Map Win Rate: %{customdata[2]:.2f}%<br>"
            "Team K/D: %{customdata[3]:.3f}"
            "<extra></extra>"
        )
    ),
    row=1, col=1
)

# --------------------------------------------------
# CHART 2: MATCH WIN RATE VS MAP WIN RATE
# --------------------------------------------------

fig.add_trace(
    go.Scatter(
        x=teams["match_win_rate"],
        y=teams["map_win_rate"],
        mode="markers+text",
        text=teams["team"],
        textposition="top center",
        marker=dict(
            size=teams["maps_played"] * 1.5,
            color=teams["team_performance_score"],
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(
                title="Team Score",
                x=0.48,
                y=0.79,
                len=0.25
            ),
            line=dict(width=1, color="white")
        ),
        customdata=teams[
            ["team_kd", "matches_played", "maps_played"]
        ],
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Match Win Rate: %{x:.2f}%<br>"
            "Map Win Rate: %{y:.2f}%<br>"
            "Team K/D: %{customdata[0]:.3f}<br>"
            "Matches: %{customdata[1]}<br>"
            "Maps: %{customdata[2]}"
            "<extra></extra>"
        )
    ),
    row=1, col=2
)

# --------------------------------------------------
# CHART 3: PLAYER IMPACT
# --------------------------------------------------

fig.add_trace(
    go.Bar(
        x=top_impact["player_impact_score"],
        y=top_impact["player"],
        orientation="h",
        marker=dict(color="#e04b5a"),
        text=top_impact["player_impact_score"].round(2),
        textposition="outside",
        customdata=top_impact[
            ["team", "maps_played", "kills_per_round", "kd_ratio"]
        ],
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Team: %{customdata[0]}<br>"
            "Impact Score: %{x:.2f}<br>"
            "Maps: %{customdata[1]}<br>"
            "Kills/Round: %{customdata[2]:.3f}<br>"
            "K/D: %{customdata[3]:.3f}"
            "<extra></extra>"
        )
    ),
    row=2, col=1
)

# --------------------------------------------------
# CHART 4: PLAYER KILLS
# --------------------------------------------------

fig.add_trace(
    go.Bar(
        x=top_kills["kills"],
        y=top_kills["player"],
        orientation="h",
        marker=dict(color="#367bc4"),
        text=top_kills["kills"],
        textposition="outside",
        customdata=top_kills[
            ["team", "deaths", "kd_ratio", "maps_played"]
        ],
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Team: %{customdata[0]}<br>"
            "Kills: %{x}<br>"
            "Deaths: %{customdata[1]}<br>"
            "K/D: %{customdata[2]:.3f}<br>"
            "Maps: %{customdata[3]}"
            "<extra></extra>"
        )
    ),
    row=2, col=2
)

# --------------------------------------------------
# CHART 5: MAP POPULARITY
# --------------------------------------------------

fig.add_trace(
    go.Bar(
        x=maps["map"],
        y=maps["maps_played"],
        marker=dict(color="#26a69a"),
        text=maps["maps_played"],
        textposition="outside",
        customdata=maps[
            ["total_rounds", "average_rounds_per_map"]
        ],
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Maps Played: %{y}<br>"
            "Total Rounds: %{customdata[0]}<br>"
            "Average Rounds: %{customdata[1]:.2f}"
            "<extra></extra>"
        )
    ),
    row=3, col=1
)

# --------------------------------------------------
# CHART 6: TEAM WIN RATE BY MAP
# --------------------------------------------------

fig.add_trace(
    go.Heatmap(
        z=heatmap_data.values,
        x=heatmap_data.columns.tolist(),
        y=heatmap_data.index.tolist(),
        customdata=heatmap_played.values,
        colorscale="RdYlGn",
        zmin=0,
        zmax=100,
        colorbar=dict(
            title="Win Rate %",
            x=1.02,
            y=0.16,
            len=0.25
        ),
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Map: %{x}<br>"
            "Win Rate: %{z:.2f}%<br>"
            "Maps Played: %{customdata}"
            "<extra></extra>"
        )
    ),
    row=3, col=2
)

# --------------------------------------------------
# AXIS FORMATTING
# --------------------------------------------------

fig.update_xaxes(
    title_text="Performance Score",
    range=[0, 110],
    row=1, col=1
)

fig.update_xaxes(
    title_text="Match Win Rate (%)",
    range=[0, 100],
    row=1, col=2
)

fig.update_yaxes(
    title_text="Map Win Rate (%)",
    range=[0, 100],
    row=1, col=2
)

fig.update_xaxes(
    title_text="Player Impact Score",
    range=[0, 110],
    row=2, col=1
)

fig.update_xaxes(
    title_text="Total Kills",
    row=2, col=2
)

fig.update_xaxes(
    title_text="Map",
    row=3, col=1
)

fig.update_yaxes(
    title_text="Maps Played",
    row=3, col=1
)

fig.update_xaxes(
    title_text="Map",
    row=3, col=2
)

fig.update_yaxes(
    title_text="Team",
    row=3, col=2
)

# --------------------------------------------------
# FINAL DASHBOARD DESIGN
# --------------------------------------------------

fig.update_layout(
    title=dict(
        text=(
            "VALORANT CHAMPIONS SHANGHAI 2026"
            "<br><sup>Tournament Analytics Dashboard</sup>"
        ),
        x=0.5,
        xanchor="center",
        font=dict(size=25)
    ),
    template="plotly_dark",
    height=1550,
    width=1600,
    showlegend=False,
    margin=dict(l=130, r=120, t=130, b=80),
    hoverlabel=dict(font_size=13),
    font=dict(size=12)
)

# --------------------------------------------------
# EXPORT HTML
# --------------------------------------------------

output_file = OUTPUT / "champions_shanghai_dashboard.html"

fig.write_html(
    output_file,
    include_plotlyjs=True,
    full_html=True,
    auto_open=False
)

print("\nDASHBOARD CREATED")
print("=" * 60)
print(f"Output: {output_file}")
print(f"Charts created: 6")
print(f"Teams displayed: {len(teams)}")
print(f"Players displayed: 15 per player chart")
print(f"Maps displayed: {len(maps)}")
print("\nOpen the HTML file in your browser to explore.")
