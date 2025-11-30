# src/agents/base_agent.py
from typing import Any, Dict
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.logger import get_logger

class BaseAgent:
    def __init__(self, config: Dict[str, Any]):
        self.config = config or {}
        self.logger = get_logger(self.__class__.__name__)
