# src/run.py
import typer
import yaml
from pathlib import Path
import sys
from datetime import datetime
import json

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.logger import get_logger

app = typer.Typer(help="Kasparro Agentic FB Analyst CLI")
logger = get_logger("orchestrator")


def load_config(conf_path: Path):
    """Load YAML config from the given path."""
    with open(conf_path, "r") as f:
        return yaml.safe_load(f)


@app.command()
def main(
    query: str = typer.Argument(
        "Analyze ROAS drop",
        help="The query describing the analysis task."
    ),
    config_path: str = typer.Option(
        "config/config.yaml",
        "--config-path",
        "-c",
        help="Path to the YAML configuration file."
    ),
    use_sample: bool = typer.Option(
        True,
        "--use-sample",
        "--no-use-sample",
        help="Set to True to use sample data, False to use full data.",
        show_default=True,
    ),
):
    """
    Orchestrator entrypoint.

    Example:
      python src/run.py "Analyze ROAS drop" --config-path=config/config.yaml --use-sample
    """
    # Handle older Click versions: if "--no-use-sample" is passed, override
    import sys
    if "--no-use-sample" in sys.argv:
        use_sample = False

    cfg = load_config(Path(config_path))
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

    # Import here to avoid import-time side-effects
    from src.agents.data_agent import DataAgent
    from src.agents.planner_agent import PlannerAgent
    from src.agents.insight_agent import InsightAgent
    from src.agents.evaluator_agent import EvaluatorAgent
    from src.agents.creative_generator_agent import CreativeGeneratorAgent

    # Instantiate agents
    data_agent = DataAgent(cfg)
    planner = PlannerAgent(cfg)
    insight_agent = InsightAgent(cfg)
    evaluator = EvaluatorAgent(cfg)
    creative_gen = CreativeGeneratorAgent(cfg)

    # 1. Load & summarize data
    logger.info("Loading & summarizing data")
    summary, df_sample = data_agent.summarize(sample=use_sample)

    # 2. Planner: split query into tasks
    logger.info("Planning tasks")
    plan = planner.plan(query=query, data_summary=summary)

    # 3. Insight Agent: generate hypotheses
    logger.info("Generating hypotheses")
    hypotheses = insight_agent.generate_insights(summary=summary, plan=plan)

    # 4. Evaluator: validate hypotheses
    logger.info("Evaluating hypotheses")
    validated = evaluator.evaluate(hypotheses=hypotheses, df=df_sample)

    # 5. Creative Gen: produce creative suggestions
    logger.info("Generating creatives")
    creatives = creative_gen.generate(validated_insights=validated, data_summary=summary)

    # 6. Save outputs
    reports_dir = Path(cfg.get("paths", {}).get("reports_dir", "reports"))
    reports_dir.mkdir(parents=True, exist_ok=True)

    insights_path = Path(cfg.get("paths", {}).get("insights", "reports/insights.json"))
    creatives_path = Path(cfg.get("paths", {}).get("creatives", "reports/creatives.json"))

    with open(insights_path, "w") as f:
        json.dump(validated, f, indent=2)
    with open(creatives_path, "w") as f:
        json.dump(creatives, f, indent=2)

    # Write a short markdown report
    report_md = reports_dir / "report.md"
    with open(report_md, "w") as f:
        f.write(f"# Kasparro Agentic FB Analyst Report\n\n")
        f.write(f"Query: {query}\n\n")
        f.write(f"Generated {len(validated.get('validated_hypotheses', []))} validated hypotheses.\n\n")
        f.write("## Top creative suggestions (sample)\n\n")
        for c in creatives.get("recommendations", [])[:5]:
            f.write(f"- {c.get('campaign_name')} — {c.get('type')}: {c.get('text')}\n")

    logger.info(f"Saved insights to {insights_path}")
    logger.info(f"Saved creatives to {creatives_path}")
    logger.info(f"Saved report to {report_md}")
    print("Pipeline finished.")


if __name__ == "__main__":
    app()
