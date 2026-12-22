
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = PROJECT_ROOT / "scripts"

BUILD_STEPS = [
    "build_player_profiles_v3.py",
    "add_team_comparison_v3.py",
    "add_mvp_analysis_v3.py",
    "add_map_insights_v3.py",
]

print("=" * 60)
print("BUILDING VALORANT CHAMPIONS SHANGHAI 2026 DASHBOARD V3")
print("=" * 60)

for script in BUILD_STEPS:
    print(f"\nRunning {script}...")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / script)],
        cwd=PROJECT_ROOT
    )

    if result.returncode != 0:
        print(f"\nBUILD FAILED: {script}")
        sys.exit(result.returncode)

print("\n" + "=" * 60)
print("DASHBOARD V3 BUILD COMPLETE")
print("=" * 60)
print(
    "Output:",
    PROJECT_ROOT / "visualizations" /
    "champions_shanghai_dashboard_v3.html"
)
