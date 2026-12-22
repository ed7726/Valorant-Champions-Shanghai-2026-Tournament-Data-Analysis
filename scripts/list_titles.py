
import os
import requests
import json

url = "https://api-op.grid.gg/central-data/graphql"
api_key = os.getenv("GRID_API_KEY")

if not api_key:
    print("ERROR: GRID_API_KEY is missing.")
    print("Set your API key in PowerShell and try again.")
    raise SystemExit

headers = {
    "x-api-key": api_key,
    "Content-Type": "application/json"
}

query = """
query Titles {
    titles {
        id
        name
    }
}
"""

response = requests.post(
    url,
    headers=headers,
    json={"query": query},
    timeout=30
)

print("Status:", response.status_code)

result = response.json()

if "errors" in result:
    print(json.dumps(result["errors"], indent=4))
else:
    titles = result["data"]["titles"]

    print("\nAVAILABLE GAME TITLES\n")

    for title in titles:
        print(f'{title["name"]} | ID: {title["id"]}')
