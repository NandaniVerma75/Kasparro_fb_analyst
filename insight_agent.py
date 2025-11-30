# src/agents/insight_agent.py
from typing import Dict, Any, List
from src.agents.base_agent import BaseAgent

class InsightAgent(BaseAgent):
    """
    Generates simple, data-grounded hypotheses using heuristics.
    """

    def generate_insights(self, summary: Dict[str, Any], plan: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        hypotheses = []
        # Heuristic: find campaigns with big roas drop between last two days (if time_series exists)
        ts = summary.get("time_series", [])
        if ts and len(ts) >= 2:
            last = ts[-1].get("roas", None)
            prev = ts[-2].get("roas", None)
            if last is not None and prev is not None:
                try:
                    pct_change = (last - prev) / (prev if prev != 0 else 1)
                except Exception:
                    pct_change = 0
                if pct_change < -0.10:
                    hypotheses.append({
                        "id": "h1",
                        "type": "time_series_roas_drop",
                        "description": f"ROAS dropped by {pct_change:.2%} between the last two days.",
                        "confidence": 0.6,
                        "evidence": [{"last_roas": last, "prev_roas": prev}]
                    })

        # Campaign-level: low CTR detection
        for c in summary.get("by_campaign", [])[:20]:
            if c.get("ctr", 0) < 0.01 and c.get("impressions", 0) > 100:
                hypotheses.append({
                    "id": f"h_low_ctr_{c.get('campaign_name')}",
                    "type": "creative_underperformance",
                    "campaign": c.get("campaign_name"),
                    "description": f"Campaign {c.get('campaign_name')} has CTR {c.get('ctr'):.4f} with >100 impressions.",
                    "confidence": 0.5,
                    "evidence": c
                })

        # If no hypotheses found, add a fallback hypothesis
        if not hypotheses:
            hypotheses.append({
                "id": "h_fallback",
                "type": "no_strong_signal",
                "description": "No strong signals found in summary; suggest deeper checks (audience change, budget shifts).",
                "confidence": 0.3,
                "evidence": []
            })

        return hypotheses
