import csv
import os
import sys
from datetime import datetime, timedelta

import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("CHALLONGE_CLIENT_ID")
CLIENT_SECRET = os.getenv("CHALLONGE_CLIENT_SECRET")
API_KEY = os.getenv("CHALLONGE_API_KEY")
BASE_URL = "https://api.challonge.com/v2.1"
TOKEN_URL = "https://api.challonge.com/oauth/token"
OUTPUT_FILE = "output.csv"

_auth_headers = None


def authenticate():
    global _auth_headers
    if _auth_headers:
        return _auth_headers

    # Try OAuth2 first
    if CLIENT_ID and CLIENT_SECRET:
        print("Authenticating with OAuth2...")
        resp = requests.post(TOKEN_URL, data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        })
        if resp.ok:
            token = resp.json()["access_token"]
            _auth_headers = {
                "Authorization": f"Bearer {token}",
                "Authorization-Type": "v2",
            }
            return _auth_headers
        else:
            print(f"OAuth2 failed (status {resp.status_code}), falling back to v1 API key...")

    # Fall back to v1 API key on v2.1 endpoint
    if API_KEY:
        print("Authenticating with v1 API key...")
        _auth_headers = {
            "Authorization": API_KEY,
            "Authorization-Type": "v1",
        }
        return _auth_headers

    print("Error: No valid credentials found. Create a .env file with either:")
    print("  CHALLONGE_CLIENT_ID=your_client_id")
    print("  CHALLONGE_CLIENT_SECRET=your_client_secret")
    print("or:")
    print("  CHALLONGE_API_KEY=your_v1_api_key")
    sys.exit(1)


def api_get(endpoint, params=None):
    if params is None:
        params = {}
    headers = {
        **authenticate(),
        "Content-Type": "application/vnd.api+json",
        "Accept": "application/json",
    }
    resp = requests.get(f"{BASE_URL}/{endpoint}", params=params, headers=headers)
    if not resp.ok:
        print(f"Error: Challonge API returned status {resp.status_code}")
        try:
            print(resp.json())
        except Exception:
            pass
        sys.exit(1)
    return resp.json()


def fetch_tournaments(created_after=None):
    params = {"state": "ended", "per_page": 100}
    if created_after:
        params["created_after"] = created_after.strftime("%m/%d/%Y")
    data = api_get("tournaments.json", params)
    tournaments = []
    for entry in data.get("data", []):
        attrs = entry.get("attributes", {})
        game = (attrs.get("game_name") or "").lower()
        if "smash" in game:
            tournaments.append({
                "id": entry["id"],
                "name": attrs.get("name", ""),
                "game_name": attrs.get("game_name", ""),
                "starts_at": attrs.get("starts_at", ""),
                "created_at": attrs.get("created_at", attrs.get("starts_at", "")),
            })
    tournaments.sort(key=lambda t: t["created_at"] or "", reverse=True)
    return tournaments


def fetch_participants(tournament_id):
    data = api_get(f"tournaments/{tournament_id}/participants.json")
    participants = []
    for entry in data.get("data", []):
        attrs = entry.get("attributes", {})
        participants.append({
            "name": attrs.get("name") or attrs.get("username", "Unknown"),
            "placement": attrs.get("final_rank"),
        })
    participants.sort(key=lambda p: p["placement"] or 999)
    return participants


def display_tournaments(tournaments):
    for i, t in enumerate(tournaments, 1):
        date = (t.get("starts_at") or t.get("created_at") or "")[:10]
        print(f"  {i}. {t['name']} ({date})")


def select_tournaments(tournaments):
    print("\nHow would you like to select tournaments?\n")
    print("  1. Most recent tournament")
    print("  2. All tournaments from the last 3 months")
    print("  3. Choose manually from list")
    choice = input("\nEnter choice (1/2/3): ").strip()

    if choice == "1":
        if not tournaments:
            print("No Smash tournaments found.")
            return []
        selected = [tournaments[0]]
        print(f"\nSelected: {selected[0]['name']}")
        return selected

    elif choice == "2":
        cutoff = datetime.now() - timedelta(days=90)
        recent = []
        for t in tournaments:
            date_str = t.get("created_at") or ""
            if not date_str:
                continue
            try:
                created = datetime.fromisoformat(date_str.replace("Z", "+00:00")).replace(tzinfo=None)
                if created >= cutoff:
                    recent.append(t)
            except ValueError:
                continue
        if not recent:
            print("No Smash tournaments found in the last 3 months.")
            return []
        print(f"\nFound {len(recent)} tournament(s) from the last 3 months:")
        display_tournaments(recent)
        return recent

    elif choice == "3":
        if not tournaments:
            print("No Smash tournaments found.")
            return []
        print("\nAvailable tournaments:")
        display_tournaments(tournaments)
        picks = input("\nEnter tournament numbers separated by commas (e.g. 1,3,5): ").strip()
        indices = []
        for p in picks.split(","):
            p = p.strip()
            if p.isdigit():
                idx = int(p) - 1
                if 0 <= idx < len(tournaments):
                    indices.append(idx)
        selected = [tournaments[i] for i in indices]
        if not selected:
            print("No valid selections made.")
        return selected

    else:
        print("Invalid choice.")
        return []


def write_csv(rows):
    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Company", "Player Name", "Placement", "Date", "Format", "Tournament Name"])
        for row in rows:
            writer.writerow(row)
    print(f"\nResults written to {OUTPUT_FILE}")


def main():
    authenticate()
    print("Fetching Smash tournaments...")
    tournaments = fetch_tournaments()

    if not tournaments:
        print("No Super Smash Bros tournaments found on your account.")
        sys.exit(0)

    print(f"Found {len(tournaments)} Smash tournament(s).")
    selected = select_tournaments(tournaments)

    if not selected:
        sys.exit(0)

    all_rows = []
    for t in selected:
        tournament_name = t["name"]
        tournament_date = (t.get("starts_at") or t.get("created_at") or "")[:10]
        tournament_id = t["id"]

        fmt = input(f"\nEnter format for '{tournament_name}' (e.g. 1v1, 2v2): ").strip() or "1v1"

        print(f"Fetching participants for '{tournament_name}'...")
        participants = fetch_participants(tournament_id)

        for p in participants:
            all_rows.append([
                "",  # Company - left blank
                p["name"],
                p["placement"],
                tournament_date,
                fmt,
                tournament_name,
            ])

    write_csv(all_rows)


if __name__ == "__main__":
    main()
