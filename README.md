# IPL Match Analyzer

An interactive Python analysis project for IPL match data. It uses `data/matches.csv`; for compatibility with the supplied workspace it also detects a root-level `matches.csv` automatically.

## Dataset

The match dataset contains 1,095 rows and 20 columns: match ID, season, city, date, type, player of the match, venue, competing teams, toss details, result details, target details, super-over, method, and umpires. It covers the chronological seasons `2007/08` through `2024`.

During loading the analyzer converts blank/NA-style text to missing values, normalizes whitespace, applies historical team-name aliases (for example Delhi Daredevils becomes Delhi Capitals), standardizes selected venue aliases, parses dates, and orders seasons by their starting year. Decided-match calculations exclude no-results and matches without a winner.

## Run it

Install dependencies and start the menu:

```powershell
pip install pandas numpy matplotlib
python main.py
```

Choose menu options 1–8 for the analyses; choose 0 for a clean exit. Option 8 writes a text report by default, or a structured CSV report when the filename ends in `.csv`.

## Charts (option 7)

Option 7 opens one figure containing these three charts:

1. **Wins by team (bar chart):** Each bar is a normalized team name and its height is the number of decided matches it won. It makes relative franchise success easy to compare.
2. **Toss outcome (pie chart):** The slices divide decided matches into those won and lost by the toss winner. It directly shows how often winning the toss aligned with winning the match.
3. **Matches per season (line chart):** The points follow the chronological season order and show the number of recorded matches in each. The line highlights expansion, shorter seasons, or scheduling changes over time.

All charts have descriptive titles; the bar and line charts also label both axes.
