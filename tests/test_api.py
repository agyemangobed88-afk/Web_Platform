import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import app  # noqa: E402
from app.service import status, what_if  # noqa: E402

client = TestClient(app)


def test_health_and_index():
    assert client.get("/api/health").json()["status"] == "ok"
    r = client.get("/")
    assert r.status_code == 200 and "Staffing recommendation" in r.text


def test_sprints_listing():
    rows = client.get("/api/sprints").json()
    assert len(rows) > 40 and {"sprint_index", "team_size", "demand"} <= set(rows[0])


def test_latest_forecast_has_both_models_and_three_horizons():
    f = client.get("/api/forecast/latest").json()
    assert set(f["models"]) == {"rules", "lstm"}
    for rows in f["models"].values():
        assert [r["horizon"] for r in rows] == [1, 2, 3]
        assert all(r["status"] in {"ok", "understaffed", "overstaffed"} for r in rows)
    assert f["recommended_model"] in {"rules", "lstm"}


def test_forecast_unknown_sprint_404():
    assert client.get("/api/forecast/99999").status_code == 404


def test_whatif_math():
    r = what_if(remaining_scope=40, velocity_per_developer=5, rework_share=0.2, team_size=8)
    assert r["required_developers"] == 10.0 and r["recommended_developers"] == 10
    assert r["gap_vs_current_team"] == 2 and r["status"] == "understaffed"
    r2 = what_if(40, 5, 0.2, 8, sprints_available=2)
    assert r2["required_developers"] == 5.0


def test_whatif_validation():
    bad = {"remaining_scope": 10, "velocity_per_developer": 0, "rework_share": 0.1, "team_size": 5}
    assert client.post("/api/whatif", json=bad).status_code == 422
    bad["velocity_per_developer"], bad["rework_share"] = 5, 1.0
    assert client.post("/api/whatif", json=bad).status_code == 422


def test_status_tolerance():
    assert status(10, 10) == "ok" and status(11, 10) == "ok"
    assert status(12, 10) == "understaffed" and status(8, 10) == "overstaffed"


def test_comparison_endpoint():
    s = client.get("/api/comparison").json()
    assert "verdict" in s and s["metrics"]


def test_team_and_photo(tmp_path, monkeypatch):
    import io
    from PIL import Image
    from app import team
    monkeypatch.setattr(team, "PHOTOS", tmp_path)
    assert len(client.get("/api/team").json()) == 5
    buf = io.BytesIO(); Image.new("RGB", (900, 700), "red").save(buf, "PNG")
    assert client.post("/api/team/4/photo", content=buf.getvalue()).status_code == 200
    r = client.get("/api/team/4/photo")
    assert r.status_code == 200 and max(Image.open(io.BytesIO(r.content)).size) <= 512
    assert client.post("/api/team/4/photo", content=b"not an image").status_code == 400
    assert client.post("/api/team/99/photo", content=b"x").status_code == 404
    assert client.delete("/api/team/4/photo").json()["deleted"] is True
