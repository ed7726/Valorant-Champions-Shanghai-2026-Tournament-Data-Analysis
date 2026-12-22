
import os
import time
import requests
import json

url = "https://api-op.grid.gg/central-data/graphql"
api_key = os.getenv("GRID_API_KEY")

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

query = """
query ValorantTournaments($after: String) {
    tournaments(
        first: 50
        after: $after
        filter: {
            title: {
                id: {
                    in: ["6"]
                }
            }
        }
    ) {
        totalCount
        pageInfo {
            endCursor
            hasNextPage
        }
        edges {
            node {
                id
                name
            }
        }
    }
}
"""

after = None
matches = []
total = 0
pages = 0

while True:
    response = requests.post(
        url,
        headers=headers,
        json={
            "query": query,
            "variables": {"after": after}
        },
        timeout=30
    )

    result = response.json()

    if "errors" in result:
        error_text = json.dumps(result["errors"])

        if "rate limit" in error_text.lower():
            print("Rate limit reached. Waiting 65 seconds...")
            time.sleep(65)
            continue

        print("API ERROR:")
        print(json.dumps(result["errors"], indent=4))
        break

    data = result["data"]["tournaments"]
    total = data["totalCount"]
    pages += 1

    for edge in data["edges"]:
        tournament = edge["node"]
        name = tournament["name"]

        if "champions shanghai" in name.lower():
            matches.append(tournament)

    page_info = data["pageInfo"]

    print(f"Page {pages} checked | {len(matches)} Shanghai matches found")

    if not page_info["hasNextPage"]:
        break

    after = page_info["endCursor"]

    # Stay below GRID's 20 requests/minute Open Access limit.
    time.sleep(3.5)

print(f"\nTotal VALORANT tournaments: {total}")
print("\nCHAMPIONS SHANGHAI RESULTS\n")

for tournament in matches:
    print(f'{tournament["name"]} | ID: {tournament["id"]}')

if not matches:
    print("No Champions Shanghai tournament found.")
