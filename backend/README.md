# SymbioLoop FastAPI backend

Run from this directory on Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --reload
```

Interactive docs: `http://127.0.0.1:8000/docs`.

Default database: SQLite file `symbioloop.db`, created automatically. MySQL can be configured through `DATABASE_URL` in `.env`.

## Main endpoints

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET/PATCH /api/profile`, `GET /api/industries`
- `GET/POST /api/waste`, `GET/PATCH/DELETE /api/waste/{id}`
- `GET/POST /api/requirements`, `PATCH/DELETE /api/requirements/{id}`
- `GET /api/matches`
- `GET/POST /api/exchanges`, `PATCH /api/exchanges/{id}`
- `GET /api/forecast`, `GET /api/optimization`, `POST /api/assistant`
- `GET /api/sustainability`, `POST /api/vision/predict`, `GET /api/dashboard`

All business endpoints require a bearer token. Register/login returns the token and industry record.

## Important limitations

This is a local development/demo backend, not a security-reviewed production service. Set a strong `JWT_SECRET`, restrict CORS, use HTTPS, configure backups and run tests before deployment. Image endpoint does not perform trained classification; forecasts and cost optimization are baseline estimates; the assistant is rule-based.


## Bundled COA dataset
The `data/` folder contains the expanded synthetic COA workbook and a CSV used by the application. `GET /api/industrial-data/summary` returns product counts and per-parameter quality statistics. The forecast endpoint uses live waste-listing history when present; otherwise it uses the bundled dataset as a demonstration baseline and explicitly flags that the source quantity unit is unknown. Do not treat generated rows as actual company data.
