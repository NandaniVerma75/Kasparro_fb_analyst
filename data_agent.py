from typing import Tuple, Dict, Any, Optional
from pathlib import Path
import sys
import math

# ensure project root is on sys.path so imports like "src.agents.base_agent" and "utils.*" resolve
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import numpy as np

from src.agents.base_agent import BaseAgent
from utils.stats import safe_read_csv


class DataAgent(BaseAgent):
    """
    Loads CSV and returns compact summary + DataFrame (sample or full).
    Provides create_sample(...) to write sample CSVs.
    """

    def __init__(self, config: Optional[Dict[str, Any]]):
        super().__init__(config)
        paths = config.get("paths", {}) if config else {}
        self.dataset_path = Path(paths.get("dataset_path", "data/synthetic_fb_ads_undergarments.csv"))
        self.sample_path = Path(paths.get("sample_data", "data/sample_fb_ads.csv"))

    def summarize(self, sample: bool = True) -> Tuple[Dict[str, Any], pd.DataFrame]:
        """
        Read the configured dataset (sample or full), normalize columns, compute aggregates and
        a simple daily time series. Returns (summary_dict, dataframe_used).
        """
        if sample and self.sample_path.exists():
            df = safe_read_csv(self.sample_path)
        else:
            df = safe_read_csv(self.dataset_path)

        if df is None or df.shape[0] == 0:
            return {
                "by_campaign": [],
                "time_series": [],
                "top_creatives": [],
                "n_rows": 0
            }, pd.DataFrame()

        # expected columns and safe defaults
        expected_cols = [
            "campaign_name", "adset_name", "date", "spend", "impressions", "clicks", "ctr",
            "purchases", "revenue", "roas", "creative_type", "creative_message",
            "audience_type", "platform", "country"
        ]

        for c in expected_cols:
            if c not in df.columns:
                if c in ("campaign_name", "adset_name", "creative_type", "creative_message", "audience_type", "platform", "country"):
                    df[c] = "unknown"
                elif c == "date":
                    df[c] = pd.NaT
                else:
                    df[c] = 0.0

        # Normalize date and numeric columns
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        numeric_cols = ["spend", "impressions", "clicks", "purchases", "revenue", "roas", "ctr"]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

        # Per-campaign aggregates
        by_campaign = df.groupby("campaign_name", dropna=False).agg({
            "spend": "sum",
            "impressions": "sum",
            "clicks": "sum",
            "purchases": "sum",
            "revenue": "sum"
        }).reset_index()

        by_campaign["ctr"] = by_campaign["clicks"] / by_campaign["impressions"].replace(0, 1)
        by_campaign["roas"] = by_campaign["revenue"] / by_campaign["spend"].replace(0.0001)

        # Daily time series
        if "date" in df.columns and df["date"].notna().any():
            ts_df = df.dropna(subset=["date"]).groupby(pd.Grouper(key="date", freq="D")).agg({
                "spend": "sum",
                "revenue": "sum",
                "impressions": "sum",
                "clicks": "sum"
            }).reset_index()
            ts_df["roas"] = ts_df["revenue"] / ts_df["spend"].replace(0.0001)
            ts_df["ctr"] = ts_df["clicks"] / ts_df["impressions"].replace(0, 1)

            time_series = []
            for _, r in ts_df.iterrows():
                time_series.append({
                    "date": r["date"].strftime("%Y-%m-%d") if not pd.isna(r["date"]) else None,
                    "spend": float(r["spend"]),
                    "revenue": float(r["revenue"]),
                    "roas": float(r["roas"]),
                    "ctr": float(r["ctr"])
                })
        else:
            time_series = []

        # Top creatives by CTR
        top_creatives = df.groupby("creative_message", dropna=False).agg({
            "impressions": "sum",
            "clicks": "sum"
        }).reset_index()
        top_creatives["ctr"] = top_creatives["clicks"] / top_creatives["impressions"].replace(0, 1)
        top_creatives = top_creatives.sort_values("ctr", ascending=False).head(20)
        top_creatives = top_creatives.fillna({"creative_message": "unknown"}).to_dict(orient="records")

        summary = {
            "by_campaign": by_campaign.to_dict(orient="records"),
            "time_series": time_series,
            "top_creatives": top_creatives,
            "n_rows": int(df.shape[0])
        }

        return summary, df

    def create_sample(
        self,
        frac: float = 0.1,
        n: Optional[int] = None,
        stratify_col: Optional[str] = None,
        random_state: int = 42,
    ) -> Path:
        """
        Create and save a sample CSV from the full dataset.
        - If n is provided, sample exactly n rows (bounded by dataset size).
        - Otherwise, sample a fraction `frac` of rows.
        - If stratify_col is provided, attempt to keep group proportions.
        Returns the Path to the saved sample file.
        """
        df = safe_read_csv(self.dataset_path)
        if df is None or df.shape[0] == 0:
            raise ValueError(f"Dataset not found or empty at {self.dataset_path}")

        total = len(df)
        if n is not None:
            n = max(0, int(n))
            n = min(n, total)
            if stratify_col and stratify_col in df.columns and n > 0:
                groups = df.groupby(stratify_col)
                counts = groups.size().to_dict()
                samples = []
                remaining = n
                keys = list(counts.keys())
                for i, key in enumerate(keys):
                    count = counts[key]
                    if i == len(keys) - 1:
                        n_i = remaining
                    else:
                        n_i = int(math.floor(count / total * n))
                        remaining -= n_i
                    if n_i > 0:
                        samples.append(groups.get_group(key).sample(n=min(n_i, count), random_state=random_state))
                if len(samples) == 0:
                    sample_df = pd.DataFrame(columns=df.columns)
                else:
                    sample_df = pd.concat(samples).sample(n=n, random_state=random_state)
            else:
                sample_df = df.sample(n=n, random_state=random_state)
        else:
            frac = float(max(0.0, min(1.0, frac)))
            if stratify_col and stratify_col in df.columns:
                sample_df = df.groupby(stratify_col, group_keys=False).apply(
                    lambda x: x.sample(frac=frac, random_state=random_state)
                )
            else:
                sample_df = df.sample(frac=frac, random_state=random_state)

        self.sample_path.parent.mkdir(parents=True, exist_ok=True)
        sample_df.to_csv(self.sample_path, index=False)
        return self.sample_path