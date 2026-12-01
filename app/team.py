"""Team members and headshot uploads (stored on local disk)."""
import io
from pathlib import Path

PHOTOS = Path(__file__).resolve().parents[1] / "data" / "team_photos"
MAX_BYTES = 2 * 1024 * 1024

MEMBERS = [
    {"id": 1, "name": "Nelson Amoakohene", "component": "1 · Data integration & feature pipeline",
     "work": "Links sprint and defect data, builds lag/rolling features and chronological splits (data leakage controls).",
     "outputs": ["features.csv", "sprint_table.csv", "metadata.json"]},
    {"id": 2, "name": "Stella Tawiah Andoh", "component": "2 · Rule-based estimation engine",
     "work": "Transparent rules R1-R6 with a validation-only grid search for demand forecasts.",
     "outputs": ["rules_forecast.csv", "rules_selected.yaml"]},
    {"id": 3, "name": "Immanuel Dare", "component": "3 · Deep learning estimation model",
     "work": "LSTM 5-seed ensemble with Huber loss and early stopping on validation.",
     "outputs": ["dl_forecast.csv", "models/*.pt", "training_log.csv"]},
    {"id": 4, "name": "Obed Agyemang", "component": "4 · Web platform",
     "work": "This platform: API, dashboard, what-if planner, team profiles.",
     "outputs": ["FastAPI service", "dashboard", "tests"]},
    {"id": 5, "name": "Lawrencia Twumasi", "component": "5 · Comparison & evaluation framework",
     "work": "MAE, RMSE, MASE, bias, under-staffing; Wilcoxon and block-bootstrap tests.",
     "outputs": ["comparison_metrics.csv", "summary.json", "figures"]},
]


def _kind(b: bytes):
    if b[:3] == b"\xff\xd8\xff":
        return "jpg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    return None


def photo_path(mid: int):
    for ext in ("jpg", "png"):
        p = PHOTOS / f"{mid}.{ext}"
        if p.exists():
            return p
    return None


def save_photo(mid: int, data: bytes) -> str:
    """Validate JPEG/PNG, resize to max 512 px and re-encode (drops EXIF)."""
    if len(data) > MAX_BYTES:
        raise ValueError("image larger than 2 MB")
    if _kind(data) is None:
        raise ValueError("only JPEG or PNG images are accepted")
    from PIL import Image
    img = Image.open(io.BytesIO(data))
    img.load()
    img = img.convert("RGB")
    img.thumbnail((512, 512))
    PHOTOS.mkdir(parents=True, exist_ok=True)
    for ext in ("jpg", "png"):
        old = PHOTOS / f"{mid}.{ext}"
        if old.exists():
            old.unlink()
    img.save(PHOTOS / f"{mid}.jpg", "JPEG", quality=88)
    return f"/api/team/{mid}/photo"


def members():
    out = []
    for m in MEMBERS:
        d = dict(m)
        d["photo"] = f"/api/team/{m['id']}/photo" if photo_path(m["id"]) else None
        out.append(d)
    return out
