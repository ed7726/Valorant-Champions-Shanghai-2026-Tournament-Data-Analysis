
import pandas as pd
import numpy as np

PERFORMANCE_FILE = "data/player_performance.csv"
CONSISTENCY_FILE = "data/player_consistency.csv"
IMPACT_FILE = "data/player_impact_scores.csv"

print("Loading player data...")

performance = pd.read_csv(PERFORMANCE_FILE)
consistency = pd.read_csv(CONSISTENCY_FILE)
impact = pd.read_csv(IMPACT_FILE)

# Reproduce the original merge.
df = performance.merge(
    consistency,
    on=["player", "team"],
    suffixes=("_performance", "_consistency")
)

# Restore the performance versions of duplicated columns.
for column in ["average_kills_per_map", "maps_played"]:
    performance_column = column + "_performance"
    consistency_column = column + "_consistency"

    if performance_column in df.columns:
        df[column] = df[performance_column]
    elif consistency_column in df.columns:
        df[column] = df[consistency_column]

# Required metrics.
required = [
    "kills_per_round",
    "kd_ratio",
    "average_kills_per_map",
    "kill_standard_deviation",
    "maps_played"
]

for column in required:
    df[column] = pd.to_numeric(df[column], errors="coerce")

df = df.dropna(subset=required).copy()

print(f"Players in performance data: {len(performance)}")
print(f"Players in consistency data: {len(consistency)}")
print(f"Players available for scoring: {len(df)}")
print(f"Players in impact CSV: {len(impact)}")

# Percentile scoring functions.
def higher_is_better(series):
    return series.rank(pct=True, method="average") * 100

def lower_is_better(series):
    scores = series.rank(pct=True, method="average") * 100
    return 100 - scores + (100 / len(series))

# Independently recalculate all five category scores.
df["score_kills_per_round"] = higher_is_better(
    df["kills_per_round"]
)

df["score_kd_ratio"] = higher_is_better(
    df["kd_ratio"]
)

df["score_average_kills"] = higher_is_better(
    df["average_kills_per_map"]
)

df["score_consistency"] = lower_is_better(
    df["kill_standard_deviation"]
)

df["score_participation"] = higher_is_better(
    df["maps_played"]
)

# Original weights.
weights = {
    "score_kills_per_round": 0.30,
    "score_kd_ratio": 0.30,
    "score_average_kills": 0.20,
    "score_consistency": 0.10,
    "score_participation": 0.10
}

print("\nWEIGHT VALIDATION")
print("=" * 70)

total_weight = sum(weights.values())

print(f"Total weights: {total_weight * 100:.2f}%")

# Recalculate final Player Impact score.
df["recalculated_score"] = sum(
    df[column] * weight
    for column, weight in weights.items()
)

df["recalculated_score"] = df["recalculated_score"].round(2)

# Compare against original impact CSV.
merged = df.merge(
    impact,
    on=["player", "team"],
    suffixes=("_recalculated", "_original"),
    how="outer",
    indicator=True
)

print("\nPLAYER IMPACT SCORE VALIDATION")
print("=" * 85)

score_columns = {
    "score_kills_per_round": "score_kills_per_round",
    "score_kd_ratio": "score_kd_ratio",
    "score_average_kills": "score_average_kills",
    "score_consistency": "score_consistency",
    "score_participation": "score_participation"
}

mismatches = []

for _, row in merged.iterrows():
    player = row["player"]
    team = row["team"]

    if row["_merge"] != "both":
        mismatches.append(
            f"{player} ({team}): missing from one of the datasets"
        )
        continue

    # Check each individual category score.
    for original_column, recalculated_column in score_columns.items():
        original = row[original_column + "_original"]
        recalculated = row[recalculated_column + "_recalculated"]

        if not np.isclose(original, recalculated, atol=0.011):
            mismatches.append(
                f"{player} ({team}) | {original_column} | "
                f"Original: {original} | Recalculated: {recalculated}"
            )

    # Check final weighted score.
    original_score = row["player_impact_score"]
    calculated_score = row["recalculated_score"]

    if not np.isclose(original_score, calculated_score, atol=0.001):
        mismatches.append(
            f"{player} ({team}) | Final score | "
            f"Original: {original_score} | "
            f"Recalculated: {calculated_score}"
        )

print(f"Players compared: {len(merged)}")
print(f"Category scores checked: {len(merged) * 5}")
print(f"Final impact scores checked: {len(merged)}")
print(f"Total mismatches: {len(mismatches)}")

if mismatches:
    print("\nMISMATCH DETAILS:")
    for error in mismatches:
        print("-", error)
else:
    print("All category and final impact scores match.")

# Validate player eligibility.
print("\nELIGIBILITY VALIDATION")
print("=" * 70)

df["eligible_5_maps"] = df["maps_played"] >= 5

eligibility = df.merge(
    impact[["player", "team", "eligible_5_maps"]],
    on=["player", "team"],
    suffixes=("_recalculated", "_original")
)

eligibility_mismatches = eligibility[
    eligibility["eligible_5_maps_recalculated"]
    != eligibility["eligible_5_maps_original"]
]

print(f"Players with at least 5 maps: {df['eligible_5_maps'].sum()}")
print(f"Players below 5 maps: {(~df['eligible_5_maps']).sum()}")
print(f"Eligibility mismatches: {len(eligibility_mismatches)}")

# Validate ranking order.
print("\nRANKING VALIDATION")
print("=" * 70)

expected_order = (
    df.sort_values("recalculated_score", ascending=False)
    [["player", "team"]]
    .reset_index(drop=True)
)

original_order = (
    impact.sort_values("overall_rank")
    [["player", "team"]]
    .reset_index(drop=True)
)

ranking_matches = expected_order.equals(original_order)

print(f"Players ranked: {len(original_order)}")
print(f"Ranking order matches: {ranking_matches}")

if not ranking_matches:
    print("\nTop 10 recalculated:")
    print(expected_order.head(10).to_string(index=False))

    print("\nTop 10 original:")
    print(original_order.head(10).to_string(index=False))

# Final validation.
print("\nFINAL VALIDATION")
print("=" * 70)

passed = (
    abs(total_weight - 1.0) < 0.000001
    and len(mismatches) == 0
    and len(eligibility_mismatches) == 0
    and ranking_matches
    and len(merged) == len(df)
)

if passed:
    print("SUCCESS: All Player Impact calculations passed validation.")
else:
    print("WARNING: One or more validation checks failed.")
