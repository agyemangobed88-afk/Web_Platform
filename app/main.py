"""FastAPI app:  uvicorn app.main:app --reload"""
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import team
from .service import Store, what_if

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="IT Project Resource Planning Platform", version="1.0")
store = Store()


class WhatIf(BaseModel):
    remaining_scope: float = Field(ge=0, description="remaining story points / estimate units")
    velocity_per_developer: float = Field(gt=0)
    rework_share: float = Field(ge=0, lt=1)
    team_size: float = Field(gt=0)
    sprints_available: int = Field(default=1, ge=1, le=12)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "sprints": len(store.features)}


@app.get("/api/sprints")
def sprints():
    return store.sprints()


@app.get("/api/forecast/latest")
def latest():
    return store.forecast()


@app.get("/api/forecast/{sprint_index}")
def forecast(sprint_index: int):
    try:
        return store.forecast(sprint_index)
    except KeyError:
        raise HTTPException(404, f"no forecast for sprint_index {sprint_index}")


@app.post("/api/whatif")
def whatif(body: WhatIf):
    return what_if(**body.model_dump())


@app.get("/api/comparison")
def comparison():
    return store.summary


@app.get("/api/team")
def team_list():
    return team.members()


@app.get("/api/team/{mid}/photo", include_in_schema=False)
def team_photo(mid: int):
    p = team.photo_path(mid)
    if not p:
        raise HTTPException(404, "no photo")
    return FileResponse(p, headers={"Cache-Control": "no-cache"})


@app.post("/api/team/{mid}/photo")
async def team_upload(mid: int, request: Request):
    """Send the raw image bytes as the request body (JPEG/PNG, max 2 MB)."""
    if mid not in {m["id"] for m in team.MEMBERS}:
        raise HTTPException(404, "unknown member")
    data = await request.body()
    try:
        return {"photo": team.save_photo(mid, data)}
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(400, "could not read image")


@app.delete("/api/team/{mid}/photo")
def team_photo_delete(mid: int):
    p = team.photo_path(mid)
    if p:
        p.unlink()
    return {"deleted": bool(p)}
