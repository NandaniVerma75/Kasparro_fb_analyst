# src/utils/llm_client.py
import os
from typing import Optional

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

def call_llm(prompt: str, model: str = "gpt-4o-mini", temperature: float = 0.2) -> str:
    """
    If OPENAI_API_KEY is set, call OpenAI. Otherwise return a deterministic echo-style response.
    This keeps the system runnable without credentials.
    """
    if OPENAI_API_KEY:
        try:
            import openai
            openai.api_key = OPENAI_API_KEY
            resp = openai.ChatCompletion.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
            )
            return resp.choices[0].message["content"]
        except Exception as e:
            return f"[LLM_ERROR] {str(e)}"
    # deterministic fallback
    # provide a short canned answer indicating a simulated LLM response
    return "[SIMULATED_LLM_RESPONSE] " + prompt[:800]
