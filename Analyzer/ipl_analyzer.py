"""Data preparation and analysis routines for the IPL Match Analyzer."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


class IPLMatchAnalyzer:
    """Load, clean, analyse, and visualise an IPL matches CSV file."""

    TEAM_ALIASES: Dict[str, str] = {
        "Delhi Daredevils": "Delhi Capitals",
        "Kings XI Punjab": "Punjab Kings",
        "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
        "Rising Pune Supergiant": "Rising Pune Supergiants",
    }
    # These aliases refer to the same grounds in different dataset releases.
    VENUE_ALIASES: Dict[str, str] = {
        "M Chinnaswamy Stadium": "M. Chinnaswamy Stadium",
        "Punjab Cricket Association IS Bindra Stadium, Mohali": "Punjab Cricket Association Stadium, Mohali",
        "MA Chidambaram Stadium, Chepauk": "MA Chidambaram Stadium",
        "MA Chidambaram Stadium, Chepauk, Chennai": "MA Chidambaram Stadium",
    }

    def __init__(self, file_path: str | Path = "data/matches.csv") -> None:
        self.file_path = Path(file_path)
        if not self.file_path.exists() and self.file_path == Path("data/matches.csv"):
            # Supports the supplied workspace, where matches.csv is at the root.
            self.file_path = Path("matches.csv")
        try:
            self.raw_data = pd.read_csv(self.file_path)
        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"Dataset not found: {file_path}. Put matches.csv in data/ or the project root."
            ) from exc
        self.data = self._clean_data(self.raw_data.copy())

    @staticmethod
    def _clean_text(value: object) -> object:
        if isinstance(value, str):
            value = " ".join(value.split())
            return np.nan if value.lower() in {"", "na", "n/a", "nan", "none"} else value
        return value

    def _clean_data(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Normalise text fields, aliases, missing values, and chronological seasons."""
        frame.columns = frame.columns.str.strip()
        for column in frame.select_dtypes(include="object").columns:
            frame[column] = frame[column].map(self._clean_text)

        for column in ("team1", "team2", "toss_winner", "winner"):
            if column in frame:
                frame[column] = frame[column].replace(self.TEAM_ALIASES)
        if "venue" in frame:
            frame["venue"] = frame["venue"].replace(self.VENUE_ALIASES)
        if "date" in frame:
            frame["date"] = pd.to_datetime(frame["date"], errors="coerce")

        # Keep unknown values last while retaining the IPL's natural year ordering.
        seasons = sorted(frame["season"].dropna().unique(), key=self._season_key)
        frame["season"] = pd.Categorical(frame["season"], categories=seasons, ordered=True)
        return frame

    @staticmethod
    def _season_key(season: object) -> Tuple[int, str]:
        text = str(season)
        try:
            return int(text[:4]), text
        except ValueError:
            return 9999, text

    @property
    def decided_matches(self) -> pd.DataFrame:
        """Matches with a recorded winner, excluding no-results."""
        winners = self.data["winner"].notna()
        no_result = self.data["result"].astype("string").str.lower().eq("no result")
        return self.data.loc[winners & ~no_result].copy()

    def dataset_overview(self) -> Dict[str, object]:
        return {
            "rows": len(self.data),
            "columns": len(self.data.columns),
            "column_names": list(self.data.columns),
            "data_types": self.data.dtypes.astype(str).to_dict(),
            "missing_values": self.data.isna().sum().to_dict(),
            "seasons": [str(season) for season in self.data["season"].cat.categories],
        }

    def team_performance(self) -> pd.DataFrame:
        decided = self.decided_matches
        played = pd.concat([decided["team1"], decided["team2"]]).value_counts()
        wins = decided["winner"].value_counts()
        table = pd.DataFrame({"matches_played": played, "matches_won": wins}).fillna(0)
        table["matches_played"] = table["matches_played"].astype(int)
        table["matches_won"] = table["matches_won"].astype(int)
        table["win_percentage"] = (100 * table["matches_won"] / table["matches_played"]).round(2)
        return table.sort_values(["matches_won", "win_percentage"], ascending=False)

    def toss_analysis(self) -> Dict[str, float | int]:
        decided = self.decided_matches
        toss_won_match = decided["toss_winner"].eq(decided["winner"])
        count = int(toss_won_match.sum())
        total = len(decided)
        return {
            "matches_with_winner": total,
            "toss_winner_won": count,
            "toss_winner_lost": total - count,
            "toss_winner_win_percentage": round(100 * count / total, 2) if total else 0.0,
        }

    def venue_analysis(self, venue: str) -> Tuple[str | None, Dict[str, int] | None]:
        entered_venue = " ".join(venue.split())
        entered_venue = self.VENUE_ALIASES.get(entered_venue, entered_venue)
        normalized = entered_venue.casefold()
        venues = self.data["venue"].dropna().unique()
        match = next((item for item in venues if str(item).casefold() == normalized), None)
        if match is None:
            return None, None
        games = self.decided_matches.loc[self.decided_matches["venue"].eq(match)].copy()
        toss_bat = games["toss_decision"].astype("string").str.lower().eq("bat")
        toss_team_won = games["toss_winner"].eq(games["winner"])
        winner_batted_first = (toss_team_won & toss_bat) | (~toss_team_won & ~toss_bat)
        return str(match), {
            "decided_matches": len(games),
            "won_batting_first": int(winner_batted_first.sum()),
            "won_fielding_first": int((~winner_batted_first).sum()),
        }

    def top_players(self, limit: int = 10) -> pd.Series:
        return self.decided_matches["player_of_match"].dropna().value_counts().head(limit)

    def normalize_team(self, team: str) -> str | None:
        candidate = self.TEAM_ALIASES.get(" ".join(team.split()), " ".join(team.split()))
        teams = pd.concat([self.data["team1"], self.data["team2"]]).dropna().unique()
        return next((item for item in teams if str(item).casefold() == candidate.casefold()), None)

    def head_to_head(self, first: str, second: str) -> Tuple[str | None, str | None, Dict[str, int] | None]:
        team_a, team_b = self.normalize_team(first), self.normalize_team(second)
        if not team_a or not team_b or team_a == team_b:
            return team_a, team_b, None
        involved = ((self.data["team1"] == team_a) & (self.data["team2"] == team_b)) | ((self.data["team1"] == team_b) & (self.data["team2"] == team_a))
        games = self.data.loc[involved]
        return team_a, team_b, {
            "matches_played": len(games),
            f"{team_a}_wins": int(games["winner"].eq(team_a).sum()),
            f"{team_b}_wins": int(games["winner"].eq(team_b).sum()),
            "no_results": int(len(games) - games["winner"].isin([team_a, team_b]).sum()),
        }

    def plot_charts(self) -> None:
        performance = self.team_performance().sort_values("matches_won")
        toss = self.toss_analysis()
        season_counts = self.data.groupby("season", observed=False).size()

        fig, axes = plt.subplots(3, 1, figsize=(12, 16))
        axes[0].bar(performance.index, performance["matches_won"], color="royalblue")
        axes[0].set(title="IPL Wins by Team", xlabel="Team", ylabel="Matches Won")
        axes[0].tick_params(axis="x", rotation=45)
        axes[1].pie([toss["toss_winner_won"], toss["toss_winner_lost"]], labels=["Toss winner won", "Toss winner lost"], autopct="%1.1f%%", startangle=90)
        axes[1].set_title("Toss Winner Match Outcome")
        axes[2].plot(season_counts.index.astype(str), season_counts.values, marker="o", color="darkorange")
        axes[2].set(title="IPL Matches Played by Season", xlabel="Season", ylabel="Matches Played")
        axes[2].tick_params(axis="x", rotation=45)
        fig.tight_layout()
        plt.show()

    def report_text(self) -> str:
        toss = self.toss_analysis()
        return "\n".join([
            "IPL MATCH ANALYZER REPORT", "=" * 25,
            f"Rows: {len(self.data)}", f"Seasons: {', '.join(self.dataset_overview()['seasons'])}",
            "", "TEAM PERFORMANCE", self.team_performance().to_string(),
            "", "TOSS ANALYSIS", *(f"{key}: {value}" for key, value in toss.items()),
            "", "TOP 10 PLAYER OF THE MATCH", self.top_players().to_string(), "",
        ])

    def save_report(self, filename: str) -> Path:
        path = Path(filename)
        if path.suffix.lower() == ".csv":
            rows: List[Dict[str, object]] = []
            rows.extend({"section": "team_performance", "item": name, **values} for name, values in self.team_performance().to_dict("index").items())
            rows.extend({"section": "toss_analysis", "item": key, "value": value} for key, value in self.toss_analysis().items())
            rows.extend({"section": "top_players", "item": name, "value": value} for name, value in self.top_players().items())
            pd.DataFrame(rows).to_csv(path, index=False)
        else:
            if not path.suffix:
                path = path.with_suffix(".txt")
            path.write_text(self.report_text(), encoding="utf-8")
        return path
