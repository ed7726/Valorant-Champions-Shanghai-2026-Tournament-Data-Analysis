
import pandas as pd

FILE = "data/team_performance_rankings.csv"

print("Loading team performance rankings...")

df = pd.read_csv(FILE)

# Original ranking weights.
weights = {
    "score_match_win_rate": 0.30,
    "score_map_win_rate": 0.25,
    "score_team_kd": 0.15,
    "score_average_player_impact": 0.20,
    "score_round_win_rate": 0.10
}

print("\nRANKING FORMULA VALIDATION")
print("=" * 85)

# Confirm weights total 100%.
total_weight = sum(weights.values())

print(f"Total category weight: {total_weight * 100:.2f}%")

if abs(total_weight - 1.0) < 0.000001:
    print("PASS: Category weights add up to 100%.")
else:
    print("FAIL: Category weights do not add up to 100%.")

# Independently recalculate weighted scores.
df["recalculated_score"] = sum(
    df[column] * weight
    for column, weight in weights.items()
)

# Compare against the saved final score.
df["score_difference"] = (
    df["team_performance_score"] - df["recalculated_score"]
)

# The original script rounds final scores to 2 decimal places.
df["score_matches"] = (
    df["team_performance_score"].round(2)
    == df["recalculated_score"].round(2)
)

print("\nTEAM SCORE COMPARISON")
print("-" * 85)

print(
    f"{'Team':<25}"
    f"{'CSV Score':>12}"
    f"{'Calculated':>14}"
    f"{'Difference':>14}"
    f"{'Result':>12}"
)

print("-" * 85)

for _, row in df.iterrows():
    result = "PASS" if row["score_matches"] else "FAIL"

    print(
        f"{row['team']:<25}"
        f"{row['team_performance_score']:>12.2f}"
        f"{row['recalculated_score']:>14.2f}"
        f"{row['score_difference']:>14.4f}"
        f"{result:>12}"
    )

# Check whether the ranking order is preserved.
df["recalculated_rank"] = (
    df["recalculated_score"]
    .rank(method="min", ascending=False)
    .astype(int)
)

rank_mismatches = df[
    df["rank"] != df["recalculated_rank"]
]

score_mismatches = df[~df["score_matches"]]

print("\nVALIDATION SUMMARY")
print("=" * 85)

print(f"Teams checked: {len(df)}")
print(f"Category weights checked: {len(weights)}")
print(f"Score comparisons: {len(df)}")
print(f"Score mismatches: {len(score_mismatches)}")
print(f"Ranking position mismatches: {len(rank_mismatches)}")

if len(rank_mismatches) > 0:
    print("\nRANKING MISMATCH DETAILS:")
    for _, row in rank_mismatches.iterrows():
        print(
            f"{row['team']}: CSV rank {row['rank']}, "
            f"recalculated rank {row['recalculated_rank']}"
        )

# Final result.
print("\nFINAL RESULT")
print("=" * 85)

if (
    abs(total_weight - 1.0) < 0.000001
    and len(score_mismatches) == 0
    and len(rank_mismatches) == 0
):
    print("SUCCESS: All weighted team scores and rankings are valid.")
else:
    print("WARNING: One or more ranking formula checks failed.")
