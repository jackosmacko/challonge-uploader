#!/usr/bin/env python3
"""Parse copy-pasted Challonge tournament results into CSV."""

import csv
import re
import sys

COMPANY_MAP = {
    "ATL": "Atlassian",
    "ATLAS": "Atlassian",
    "GOOG": "Google",
    "OPT": "Optiver",
    "CAN": "Canva",
}

HEADER_PREFIX = "Rank\t"
MATCH_HISTORY_RE = re.compile(r"^[WL\s]+$")
DASH_RE = re.compile(r"^[–—-]+$")


def parse_player_name(raw: str) -> tuple[str, str]:
    """Extract (company, player_name) from a raw participant name.

    Supports:
        Player (Company)  /  Player [Company]
        (Company) Player  /  [Company] Player
        Player  (no company)
    """
    # Trailing/leading brackets
    m = re.match(r"^(.+?)\s*[\(\[](.*?)[\)\]]\s*$", raw)
    if m:
        name, company = m.group(1).strip(), m.group(2).strip()
        company = COMPANY_MAP.get(company.upper(), company)
        return company, name

    m = re.match(r"^[\(\[](.*?)[\)\]]\s+(.+)$", raw)
    if m:
        company, name = m.group(1).strip(), m.group(2).strip()
        company = COMPANY_MAP.get(company.upper(), company)
        return company, name

    return "", raw.strip()


def parse_results(text: str) -> list[dict]:
    """Parse pasted Challonge standings into a list of {rank, name, company}."""
    lines = text.splitlines()
    entries = []
    current_rank = None

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith(HEADER_PREFIX) or line.startswith("Rank"):
            continue
        if DASH_RE.match(line):
            continue
        if MATCH_HISTORY_RE.match(line):
            continue

        if line.isdigit():
            current_rank = int(line)
            continue

        if current_rank is not None:
            company, name = parse_player_name(line)
            entries.append({"rank": current_rank, "name": name, "company": company})
            current_rank = None

    return entries


def main():
    # Read input from file argument or stdin
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            text = f.read()
    else:
        print("Paste tournament results below (Ctrl+D when done):")
        text = sys.stdin.read()

    entries = parse_results(text)
    if not entries:
        print("No results found in input.")
        sys.exit(1)

    print(f"\nParsed {len(entries)} entries.")

    # Collect tournament metadata
    tournament_name = input("Tournament name: ")
    date = input("Date (YYYY-MM-DD): ")
    fmt = input("Format (e.g. 1v1, 2v2): ")

    # Write CSV
    output_path = "output.csv"
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Company", "Player Name", "Placement", "Date", "Format", "Tournament Name"])
        for entry in entries:
            writer.writerow([
                entry["company"],
                entry["name"],
                entry["rank"],
                date,
                fmt,
                tournament_name,
            ])

    print(f"Wrote {len(entries)} rows to {output_path}")


if __name__ == "__main__":
    main()
