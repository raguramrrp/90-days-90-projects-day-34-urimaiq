from __future__ import annotations

from typing import Any, Dict
from app.models.schemes import Scheme


def calculate_scheme_benefit(scheme: Scheme, inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Compute estimated benefit strictly from a verified scheme's published formula config.

    Never invents formulas or guarantees entitlement.
    """
    cfg = scheme.benefit_calc_config
    if not cfg or scheme.verification_status != "verified":
        return {
            "scheme_id": scheme.id,
            "scheme_title": scheme.short_title,
            "available": False,
            "estimated_amount": None,
            "maximum_limit": None,
            "formula_explanation": (
                "An automated benefit calculation is not available because the official calculation formula "
                "varies by case or has not been published as a fixed formula. Please verify directly on the official portal."
            ),
            "inputs": inputs,
            "assumptions": [],
            "source_url": scheme.official_information_url,
            "disclaimer": "Estimate only — not a guaranteed government entitlement.",
        }

    calc_type = cfg.get("type")
    max_limit = cfg.get("max_limit")
    assumptions = list(cfg.get("assumptions", []))
    formula_desc = cfg.get("formula_description", "Based on verified official scheme guidelines.")
    estimated = 0.0

    if calc_type == "fixed":
        units = float(inputs.get("units", 12 if "monthly_amount" in cfg else 3))
        if "monthly_amount" in cfg:
            units = max(1.0, min(12.0, units))
            estimated = float(cfg["monthly_amount"]) * units
        elif "annual_amount" in cfg:
            # e.g. PM-KISAN 3 installments/year
            units = max(1.0, min(3.0, float(inputs.get("units", 3))))
            estimated = (float(cfg["annual_amount"]) / 3.0) * units
    elif calc_type == "percentage":
        project_cost = float(inputs.get("amount", 0))
        if project_cost <= 0:
            raise ValueError("Please enter a positive project cost amount.")
        pct = float(cfg.get("percentage", 0))
        estimated = project_cost * (pct / 100.0)
    elif calc_type == "unit":
        years = max(1.0, min(5.0, float(inputs.get("units", 3))))
        estimated = float(cfg.get("unit_rate", 0)) * years
    elif calc_type == "income_based":
        base = float(cfg.get("base_amount", 0))
        factor = float(inputs.get("units", 1))
        estimated = base * max(0.0, factor)
    elif calc_type == "max_limit":
        estimated = float(max_limit or 0)
    else:
        raise ValueError("Unsupported calculation configuration.")

    if max_limit is not None:
        estimated = min(estimated, float(max_limit))

    return {
        "scheme_id": scheme.id,
        "scheme_title": scheme.short_title,
        "available": True,
        "estimated_amount": round(estimated, 2),
        "maximum_limit": float(max_limit) if max_limit is not None else None,
        "formula_explanation": formula_desc,
        "inputs": inputs,
        "assumptions": assumptions,
        "source_url": scheme.official_information_url,
        "disclaimer": "Informational estimate based on verified guidelines. Not a guaranteed government entitlement or sanction.",
    }
