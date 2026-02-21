# Challonge Uploader

A CLI tool that scrapes Super Smash Bros tournament results from Challonge and outputs them to a CSV file.

## Setup

1. Install dependencies:

   ```bash
   pip install requests python-dotenv
   ```

2. Create a `.env` file in the project root with your Challonge OAuth2 credentials:

   ```
   CHALLONGE_CLIENT_ID=your_client_id
   CHALLONGE_CLIENT_SECRET=your_client_secret
   ```

   Get your credentials from the [Challonge Developer Portal](https://connect.challonge.com).

## Usage

```bash
python3 scraper.py
```

The script will:

1. Fetch all completed Super Smash Bros tournaments from your Challonge account.
2. Prompt you to select tournaments using one of three methods:
   - **Most recent** - scrape only the latest tournament
   - **Last 3 months** - scrape all tournaments created in the past 90 days
   - **Manual selection** - pick specific tournaments from a numbered list
3. Ask for the format (e.g. 1v1, 2v2) for each selected tournament.
4. Write results to `output.csv`.

## Output Format

The generated CSV has the following columns:

| Column | Description |
|---|---|
| Company | Left blank (fill in manually) |
| Player Name | Participant's display name from Challonge |
| Placement | Final ranking in the tournament |
| Date | Tournament creation date (YYYY-MM-DD) |
| Format | Game format entered during scraping |
| Tournament Name | Name of the tournament on Challonge |
