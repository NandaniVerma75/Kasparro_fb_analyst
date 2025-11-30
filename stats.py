# src/utils/stats.py
from math import sqrt, erf

def _phi(z: float) -> float:
    """Standard normal CDF using erf."""
    return 0.5 * (1.0 + erf(z / sqrt(2.0)))

def proportion_ztest(count1: int, nobs1: int, count2: int, nobs2: int) -> dict:
    """
    Two-sample z-test for proportions (manual implementation, no external libs).
    Returns z-stat and two-sided p-value.
    """
    # Prevent zero division
    if nobs1 <= 0 or nobs2 <= 0:
        return {"stat": 0.0, "p_value": 1.0}
    p1 = count1 / nobs1
    p2 = count2 / nobs2
    p_pool = (count1 + count2) / (nobs1 + nobs2)
    se = (p_pool * (1 - p_pool) * (1.0 / nobs1 + 1.0 / nobs2)) ** 0.5
    if se == 0:
        return {"stat": 0.0, "p_value": 1.0}
    z = (p1 - p2) / se
    # two-sided p-value
    pval = 2 * (1 - _phi(abs(z)))
    return {"stat": float(z), "p_value": float(pval)}

import pandas as pd

def safe_read_csv(path: str):
    """Read CSV with pandas safely and return dataframe."""
    return pd.read_csv(path)
