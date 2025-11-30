# src/agents/planner_agent.py
from typing import Dict, Any, List
from src.agents.base_agent import BaseAgent
import datetime

class PlannerAgent(BaseAgent):
    """
    Very small planner that returns an ordered set of subtasks as JSON.
    """

    def plan(self, query: str, data_summary: Dict[str, Any] = None) -> Dict[str, Any]:
        # Simple heuristic decomposition: data summary informs which tasks are relevant
        tasks = [
            {"id": "load_data", "desc": "Load dataset & produce summary", "priority": 1},
            {"id": "generate_insights", "desc": "Look for ROAS drops, CTR drops, and audience shifts", "priority": 2},
            {"id": "validate", "desc": "Run statistical checks for each hypothesis", "priority": 3},
            {"id": "generate_creatives", "desc": "Produce new creative ideas for low-CTR campaigns", "priority": 4},
            {"id": "report", "desc": "Produce final markdown report", "priority": 5}
        ]
        plan = {
            "query": query,
            "generated_at": datetime.datetime.utcnow().isoformat() + "Z",
            "tasks": tasks
        }
        return plan
