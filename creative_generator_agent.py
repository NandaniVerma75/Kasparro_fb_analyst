# src/agents/creative_generator_agent.py
from typing import Dict, Any, List
from src.agents.base_agent import BaseAgent
import random

class CreativeGeneratorAgent(BaseAgent):
    """
    Produces simple creative suggestions grounded in dataset messages.
    This is rule-based: it recombines high-performing phrases from top creatives and adds CTAs.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.num_suggestions = self.config.get("creatives", {}).get("num_suggestions", 5)
        self.ctas = ["Shop now", "Limited offer", "Buy today", "Learn more", "Get yours"]

    def _extract_phrases(self, creative_messages: List[Dict[str, Any]]):
        # Very naive phrase extraction: split on punctuation, keep words groups
        phrases = []
        for c in creative_messages:
            msg = c.get("creative_message") or c.get("creative_message", "")
            if not msg and isinstance(c, dict) and "creative_message" in c:
                msg = c["creative_message"]
            if not msg:
                continue
            parts = [p.strip() for p in msg.split(",") if p.strip()]
            for p in parts:
                if len(p.split()) <= 7 and len(p.split()) >= 2:
                    phrases.append(p)
        random.shuffle(phrases)
        return phrases[:20]

    def generate(self, validated_insights: Dict[str, Any], data_summary: Dict[str, Any]) -> Dict[str, Any]:
        # find low-ctr campaigns from validated insights
        recs = []
        top_messages = data_summary.get("top_creatives", [])
        phrase_pool = self._extract_phrases(top_messages)

        for h in validated_insights.get("validated_hypotheses", []):
            if h.get("type") == "creative_underperformance" and h.get("validated"):
                campaign = h.get("campaign")
                for i in range(self.num_suggestions):
                    phrase = random.choice(phrase_pool) if phrase_pool else "New seasonal style"
                    cta = random.choice(self.ctas)
                    headline = f"{phrase} — {cta}"
                    recs.append({
                        "campaign_name": campaign,
                        "type": "headline",
                        "text": headline,
                        "rationale": f"Recombines high-performing phrase '{phrase}' and CTA '{cta}'",
                        "source": "rule_based"
                    })

        # If none, produce generic suggestions
        if not recs:
            for i in range(self.num_suggestions):
                recs.append({
                    "campaign_name": "global",
                    "type": "headline",
                    "text": f"Shop our best-sellers — {random.choice(self.ctas)}",
                    "rationale": "Fallback global suggestion",
                    "source": "fallback"
                })

        return {"recommendations": recs}
