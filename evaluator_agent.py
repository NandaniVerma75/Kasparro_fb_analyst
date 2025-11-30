# src/agents/evaluator_agent.py
from typing import List, Dict, Any
from src.agents.base_agent import BaseAgent
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from utils.stats import proportion_ztest

class EvaluatorAgent(BaseAgent):
    """
    Validates hypotheses using simple statistical checks / heuristics.
    """

    def evaluate(self, hypotheses: List[Dict[str, Any]], df) -> Dict[str, Any]:
        validated = []
        for h in hypotheses:
            h_copy = dict(h)
            if h.get("type") == "creative_underperformance":
                # For creative underperformance, we expect 'campaign' key
                campaign = h.get("campaign")
                # compute campaign-level ctr vs global ctr
                try:
                    camp_df = df[df["campaign_name"] == campaign]
                    campaign_clicks = int(camp_df["clicks"].sum())
                    campaign_impr = int(camp_df["impressions"].sum())
                    global_clicks = int(df["clicks"].sum())
                    global_impr = int(df["impressions"].sum())

                    if campaign_impr >= 50 and global_impr - campaign_impr >= 50:
                        stat = proportion_ztest(campaign_clicks, campaign_impr,
                                                global_clicks - campaign_clicks, global_impr - campaign_impr)
                        h_copy["stat_test"] = stat
                        # interpret p-value
                        pval = stat.get("p_value", 1.0)
                        h_copy["validated"] = pval < 0.05
                        h_copy["confidence"] = min(0.95, h_copy.get("confidence", 0.5) + (0.3 if pval < 0.05 else -0.1))
                    else:
                        h_copy["validated"] = False
                        h_copy["confidence"] = h_copy.get("confidence", 0.5) * 0.8
                except Exception as e:
                    h_copy["validated"] = False
                    h_copy["note"] = str(e)
            elif h.get("type") == "time_series_roas_drop":
                # simple rule: treat as validated if pct drop > config threshold
                evidence = h.get("evidence", [])
                if evidence and isinstance(evidence, list):
                    e = evidence[0]
                    prev = e.get("prev_roas", 0)
                    last = e.get("last_roas", 0)
                    if prev and prev > 0:
                        pct = (last - prev) / prev
                        h_copy["pct_change"] = pct
                        h_copy["validated"] = pct < -0.10
                        h_copy["confidence"] = min(0.95, h_copy.get("confidence", 0.5) + (0.3 if pct < -0.10 else -0.1))
                    else:
                        h_copy["validated"] = False
                else:
                    h_copy["validated"] = False
            else:
                h_copy["validated"] = False
            validated.append(h_copy)

        return {"validated_hypotheses": validated}
