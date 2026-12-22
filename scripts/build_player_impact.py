
import csv
import math
from pathlib import Path

import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "player_performance.csv"
CONSISTENCY_FILE = BASE_DIR / "data" / "player_consistency.csv"
OUTPUT_FILE = BASE_DIR / "data" / "player_impact_scores.csv"

MIN_MAPS = 5

# Category weights
WEIGHTS = {
    "kills_per_round": 0.30,
    "kd_ratio": 0.30,
    "average_kills": 0.20,
    "consistency": 0.10,
    "participation": 0.10
}


def percentile_scores(series, higher_is_better=True):
    """
    Convert values into percentile scores from 0 to 100.
    Higher values receive higher scores when higher_is_better=True.
    """
    scores = series.rank(pct=True, method="average") * 100

    if not higher_is_better:
        scores = 100 - scores + (100 / len(series))

    return scores


# Load existing player analysis
performance = pd.read_csv(INPUT_FILE)
consistency = pd.read_csv(CONSISTENCY_FILE)

# Merge the two datasets
df = performance.merge(
    consistency,
    on=["player", "team"],
    suffixes=("_performance", "_consistency")
)

# Restore duplicate columns after the merge.
# Use the performance file as the primary source.
for column in ["average_kills_per_map", "maps_played"]:
    performance_column = column + "_performance"
    consistency_column = column + "_consistency"

    if performance_column in df.columns:
        df[column] = df[performance_column]
    elif consistency_column in df.columns:
        df[column] = df[consistency_column]

# Identify required columns
required_columns = [
    "kills_per_round",
    "kd_ratio",
    "average_kills_per_map",
    "kill_standard_deviation",
    "maps_played"
]

missing = [column for column in required_columns if column not in df.columns]

if missing:
    raise ValueError(
        f"Missing columns in input files: {missing}"
    )# Make sure all scoring fields are numeric.
for column in required_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# Exclude incomplete records from scoring.
df = df.dropna(subset=required_columns).copy()

# Calculate category percentile scores.
df["score_kills_per_round"] = percentile_scores(
    df["kills_per_round"]
)

df["score_kd_ratio"] = percentile_scores(
    df["kd_ratio"]
)

df["score_average_kills"] = percentile_scores(
    df["average_kills_per_map"]
)

# Lower standard deviation means more consistent performance.
df["score_consistency"] = percentile_scores(
    df["kill_standard_deviation"],
    higher_is_better=False
)

df["score_participation"] = percentile_scores(
    df["maps_played"]
)

# Calculate weighted Player Impact Score.
df["player_impact_score"] = (
    df["score_kills_per_round"] * WEIGHTS["kills_per_round"]
    + df["score_kd_ratio"] * WEIGHTS["kd_ratio"]
    + df["score_average_kills"] * WEIGHTS["average_kills"]
    + df["score_consistency"] * WEIGHTS["consistency"]
    + df["score_participation"] * WEIGHTS["participation"]
)

df["player_impact_score"] = df["player_impact_score"].round(2)

# Eligibility indicator.
df["eligible_5_maps"] = df["maps_played"] >= MIN_MAPS

# Rank all players.
df = df.sort_values(
    "player_impact_score",
    ascending=False
).reset_index(drop=True)

df.insert(0, "overall_rank", range(1, len(df) + 1))

# Create separate leaderboard of eligible players.
eligible = df[df["eligible_5_maps"]].copy()

eligible = eligible.sort_values(
    "player_impact_score",
    ascending=False
).reset_index(drop=True)

eligible["eligible_rank"] = range(1, len(eligible) + 1)

# Arrange useful columns first.
output_columns = [
    "overall_rank",
    "player",
    "team",
    "maps_played",
    "player_impact_score",
    "score_kills_per_round",
    "score_kd_ratio",
    "score_average_kills",
    "score_consistency",
    "score_participation",
    "kills_per_round",
    "kd_ratio",
    "average_kills_per_map",
    "kill_standard_deviation",
    "eligible_5_maps"
]

# Save complete player rankings.
df[output_columns].to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

# Display leaderboard.
print("\nPLAYER IMPACT SCORE ANALYSIS")
print("=" * 105)
print(f"Players scored: {len(df)}")
print(f"Players with at least {MIN_MAPS} maps: {len(eligible)}")
print("Scoring range: 0-100")
print("\nCATEGORY WEIGHTS")
print("-" * 50)

for category, weight in WEIGHTS.items():
    print(f"{category:<25} {weight * 100:>5.0f}%")

print("\nTOP 10 PLAYERS BY PLAYER IMPACT SCORE")
print("-" * 105)

print(
    f"{'Rank':<6}"
    f"{'Player':<17}"
    f"{'Team':<23}"
    f"{'Maps':>6}"
    f"{'Impact':>10}"
    f"{'K/R':>9}"
    f"{'K/D':>9}"
    f"{'Avg Kills':>12}"
)

for _, row in eligible.head(10).iterrows():
    print(
        f"{int(row['eligible_rank']):<6}"
        f"{row['player']:<17}"
        f"{row['team']:<23}"
        f"{int(row['maps_played']):>6}"
        f"{row['player_impact_score']:>10.2f}"
        f"{row['kills_per_round']:>9.3f}"
        f"{row['kd_ratio']:>9.2f}"
        f"{row['average_kills_per_map']:>12.2f}"
    )

print("\nCSV saved to:")
print(OUTPUT_FILE)
