"""Data access and staffing logic for the web platform (Component 4)."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
HORIZONS = (1, 2, 3)


def _first(*paths):
    for p in paths:
        if p and Path(p).exists():
            return Path(p)
    raise FileNotFoundError("missing input: " + " | ".join(str(p) for p in paths))


def paths():
    env = os.environ.get("PLATFORM_DATA")
    sample = HERE / "sample_data"
    return {
        "features": _first(env and Path(env) / "features.csv", ROOT / "Data-Integration/data/processed/features.csv", sample / "features.csv"),
        "rules": _first(env and Path(env) / "rules_forecast.csv", ROOT / "Rules-Based/predictions/rules_forecast.csv", sample / "rules_forecast.csv"),
        "dl": _first(env and Path(env) / "dl_forecast.csv", ROOT / "Deep-Learning/predictions/dl_forecast.csv", sample / "dl_forecast.csv"),
        "summary": _first(env and Path(env) / "summary.json", ROOT / "Comparison/reports/summary.json", sample / "summary.json"),
    }


class Store:
    def __init__(self):
        p = paths()
        self.features = pd.read_csv(p["features"])
        self.forecasts = {"rules": pd.read_csv(p["rules"]), "lstm": pd.read_csv(p["dl"])}
        self.summary = json.loads(Path(p["summary"]).read_text())

    # ---- history
    def sprints(self):
        cols = ["sprint_index", "sprint_name", "end_date", "split", "NoOfDevelopers_lag0", "demand_lag0",
                "remaining_scope_lag0", "velocity_per_developer_lag0", "rework_share_lag0"]
        d = self.features[cols].rename(columns={"NoOfDevelopers_lag0": "team_size", "demand_lag0": "demand",
                                                "remaining_scope_lag0": "remaining_scope",
                                                "velocity_per_developer_lag0": "velocity_per_developer",
                                                "rework_share_lag0": "rework_share"})
        return d.to_dict(orient="records")

    # ---- staffing recommendation
    def preferred_model(self) -> tuple[str, str]:
        """Use the LSTM only if it is significantly better on the held-out test; otherwise the simpler rules."""
        t = self.summary.get("tests", {}).get("rules_vs_lstm", {})
        if t.get("b_significantly_better"):
            return "lstm", "LSTM was significantly more accurate than the rules on held-out sprints."
        return "rules", "Rule-based model is the default: the LSTM was not shown to be better on held-out sprints."

    def forecast(self, sprint_index: int | None = None):
        origin = self.features[self.features["split"] == "forecast"]
        row = origin.iloc[-1] if sprint_index is None else self.features[self.features["sprint_index"] == sprint_index]
        if sprint_index is not None:
            if row.empty:
                raise KeyError(sprint_index)
            row = row.iloc[0]
        team = float(row["NoOfDevelopers_lag0"])
        out = {"sprint_index": int(row["sprint_index"]), "sprint_name": row["sprint_name"],
               "end_date": row["end_date"], "current_team_size": team, "models": {}}
        for name, f in self.forecasts.items():
            g = f[f["sprint_index"] == out["sprint_index"]].sort_values("horizon")
            out["models"][name] = [{
                "horizon": int(r.horizon), "predicted_developers": round(float(r.y_pred), 2),
                "recommended_developers": int(r.recommended_developers),
                "gap_vs_current_team": int(r.recommended_developers) - int(team),
                "status": status(int(r.recommended_developers), team),
                "actual_if_known": None if math.isnan(r.y_true) else round(float(r.y_true), 2)}
                for r in g.itertuples()]
        model, why = self.preferred_model()
        out["recommended_model"], out["recommendation_reason"] = model, why
        return out


def status(recommended: int, team: float, tolerance: int = 1) -> str:
    if recommended > team + tolerance:
        return "understaffed"
    if recommended < team - tolerance:
        return "overstaffed"
    return "ok"


def what_if(remaining_scope: float, velocity_per_developer: float, rework_share: float,
            team_size: float, sprints_available: int = 1) -> dict:
    """Same demand definition as the pipeline, optionally spread over several sprints."""
    eff = velocity_per_developer * (1 - rework_share)
    needed = remaining_scope / (eff * sprints_available)
    rec = math.ceil(needed)
    return {"required_developers": round(needed, 2), "recommended_developers": rec,
            "gap_vs_current_team": rec - int(team_size), "status": status(rec, team_size),
            "sprints_to_finish_with_current_team": round(remaining_scope / (eff * team_size), 2)}
