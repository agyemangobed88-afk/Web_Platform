# Component 4: Web platform (Obed Agyemang)

## 1. Create and activate a virtual environment

Windows (CMD):

```
python -m venv .venv
.venv\Scripts\activate.bat
```

macOS / Linux:

```
python3 -m venv .venv
source .venv/bin/activate
```

## 2. Install libraries

```
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Run

```
python -m uvicorn app.main:app --reload
# then open http://127.0.0.1:8000
```

## 4. Test

```
python -m pytest -q tests
```

## Inputs and outputs

Reads features.csv, rules_forecast.csv, dl_forecast.csv and summary.json from the sibling component folders, from the folder in the PLATFORM_DATA environment variable, or from sample_data\ when run alone.

## Notes

Pages and API: / dashboard; GET /api/sprints; GET /api/forecast/latest; GET /api/forecast/{sprint_index}; POST /api/whatif; GET /api/comparison; interactive docs at /docs.

The platform recommends the rule-based model unless the comparison shows the LSTM is significantly better on held-out sprints.

Shortcut: `setup_and_run.bat` (Windows) or `./setup_and_run.sh` (macOS/Linux) does steps 1 to 4.

## Team section (glass 3D card carousel)

Built with plain CSS 3D + `backdrop-filter` (no paid components, no build step).

- `GET /api/team` lists members; `POST /api/team/{id}/photo` takes the raw JPEG/PNG bytes (max 2 MB), resizes to 512 px and strips EXIF; `DELETE` removes it.
- Photos are saved in `data/team_photos/` (created on first upload). Use a passport-style headshot, not an ID document scan.
- Edit member text in `app/team.py`.
