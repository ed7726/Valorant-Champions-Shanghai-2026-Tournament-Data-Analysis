
import json
import os
import time
from pathlib import Path

import requests


# --------------------------------------------------
# Configuration
# --------------------------------------------------

API_URL = "https://api-op.grid.gg/live-data-feed/series-state/graphql"

INPUT_FILE = Path("data/champions_shanghai_stats.json")
OUTPUT_FILE = Path("data/champions_shanghai_round_details.json")

REQUEST_DELAY = 3.5
MAX_RETRIES = 3


# --------------------------------------------------
# GraphQL query
# --------------------------------------------------

QUERY = """
query MatchDetails($id: ID!) {
    seriesState(id: $id) {
        games {
            sequenceNumber
            map {
                name
            }
            segments {
                sequenceNumber
                teams {
                    name
                    kills
                    deaths
                    players {
                        name
                        kills
                        deaths
                    }
                }
            }
        }
    }
}
"""


# --------------------------------------------------
# API request
# --------------------------------------------------

def fetch_match_details(match_id, headers):
    for attempt in range(1, MAX_RETRIES + 1):

        try:
            response = requests.post(
                API_URL,
                headers=headers,
                json={
                    "query": QUERY,
                    "variables": {"id": str(match_id)}
                },
                timeout=30
            )

            if response.status_code == 429 or response.status_code >= 500:
                print(f"  Server/rate-limit response: {response.status_code}")

                if attempt < MAX_RETRIES:
                    wait_time = 65 if response.status_code == 429 else 15
                    print(f"  Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                    continue

                return None

            response.raise_for_status()
            result = response.json()

            if "errors" in result:
                error_text = str(result["errors"])

                if "rate" in error_text.lower() and attempt < MAX_RETRIES:
                    print("  Rate limit detected. Waiting 65 seconds...")
                    time.sleep(65)
                    continue

                print(f"  GraphQL error: {result['errors']}")
                return None

            series_state = result.get("data", {}).get("seriesState")

            if series_state is None:
                print("  No series state returned.")
                return None

            return series_state

        except requests.RequestException as error:
            print(f"  Request failed: {error}")

            if attempt < MAX_RETRIES:
                time.sleep(10)

    return None


# --------------------------------------------------
# Main program
# --------------------------------------------------

def main():

    api_key = os.environ.get("GRID_API_KEY")

    if not api_key:
        print("ERROR: GRID_API_KEY is not set.")
        print('Set it in PowerShell with: $env:GRID_API_KEY="your-key"')
        return

    if not INPUT_FILE.exists():
        print(f"ERROR: Could not find {INPUT_FILE}")
        return

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }

    # Load original match statistics.
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        original_data = json.load(file)

    match_ids = list(original_data.keys())

    print(f"Found {len(match_ids)} matches in original statistics file.")

    # Load existing round details to support resuming.
    if OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            round_data = json.load(file)
    else:
        round_data = {}

    completed = 0
    skipped = 0
    failed = []

    for index, match_id in enumerate(match_ids, start=1):

        if match_id in round_data:
            print(f"[{index}/{len(match_ids)}] Match {match_id}: already collected.")
            skipped += 1
            continue

        print(f"\n[{index}/{len(match_ids)}] Collecting match {match_id}...")

        details = fetch_match_details(match_id, headers)

        if details is None:
            print(f"  FAILED: Match {match_id}")
            failed.append(match_id)
            continue

        games = details.get("games") or []

        round_data[match_id] = {
            "games": games
        }

        # Save after every successful match.
        with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
            json.dump(round_data, file, indent=2, ensure_ascii=False)

        completed += 1

        print(f"  Saved {len(games)} maps.")

        for game in games:
            map_name = (game.get("map") or {}).get("name", "Unknown")
            segments = game.get("segments") or []

            print(
                f"    Game {game.get('sequenceNumber')}: "
                f"{map_name} - {len(segments)} rounds"
            )

        # Respect GRID's request limit.
        if index < len(match_ids):
            time.sleep(REQUEST_DELAY)

    # Final report.
    print("\n-----------------------------------")
    print("COLLECTION COMPLETE")
    print("-----------------------------------")
    print(f"Total matches: {len(match_ids)}")
    print(f"Newly collected: {completed}")
    print(f"Already collected: {skipped}")
    print(f"Failed: {len(failed)}")
    print(f"Output: {OUTPUT_FILE}")

    if failed:
        print("\nFailed match IDs:")
        for match_id in failed:
            print(f"  {match_id}")

        print("\nRun the script again to retry failed matches.")


if __name__ == "__main__":
    main()
