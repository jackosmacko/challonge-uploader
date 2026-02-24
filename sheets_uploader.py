import csv
import os
import sys

from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build

load_dotenv()

SHEETS_ID = os.getenv("SHEETS_ID")
GSA_KEY_PATH = os.getenv("GSA_KEY_PATH")
INPUT_FILE = "output.csv"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_sheets_service():
    if not GSA_KEY_PATH:
        print("Error: GSA_KEY_PATH not set in .env")
        print("  Set it to the path of your service account JSON key file.")
        sys.exit(1)
    if not os.path.exists(GSA_KEY_PATH):
        print(f"Error: Service account key file not found: {GSA_KEY_PATH}")
        sys.exit(1)
    creds = service_account.Credentials.from_service_account_file(
        GSA_KEY_PATH, scopes=SCOPES
    )
    return build("sheets", "v4", credentials=creds)


def read_csv():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        sys.exit(1)
    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    # Strip trailing empty rows
    while rows and all(cell == "" for cell in rows[-1]):
        rows.pop()
    if not rows:
        print(f"{INPUT_FILE} is empty.")
        sys.exit(0)
    return rows


def get_sheet_row_count(service):
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=SHEETS_ID, range="A:A")
        .execute()
    )
    return len(result.get("values", []))


def append_to_sheet(service, rows):
    existing_rows = get_sheet_row_count(service)

    if existing_rows == 0:
        # Sheet is empty — write header + data
        data_to_write = rows
    else:
        # Sheet already has data — skip the CSV header row
        data_to_write = rows[1:]

    if not data_to_write:
        print("No new rows to append (CSV only contained a header).")
        return 0

    body = {"values": data_to_write}
    result = (
        service.spreadsheets()
        .values()
        .append(
            spreadsheetId=SHEETS_ID,
            range="A1",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body=body,
        )
        .execute()
    )
    return result.get("updates", {}).get("updatedRows", 0)


def main():
    if not SHEETS_ID:
        print("Error: SHEETS_ID not set in .env")
        sys.exit(1)

    print("Connecting to Google Sheets...")
    service = get_sheets_service()

    print(f"Reading {INPUT_FILE}...")
    rows = read_csv()
    data_rows = rows[1:]  # Exclude header for count display
    print(f"Found {len(data_rows)} data row(s) in {INPUT_FILE}.")

    written = append_to_sheet(service, rows)
    print(f"Done. {written} row(s) written to Google Sheet (ID: {SHEETS_ID}).")


if __name__ == "__main__":
    main()
