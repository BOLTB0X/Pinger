# Flask API and SQLite

The backend stores raw sketch PNGs and AI-generated PNGs in the same local image directory and records their metadata in SQLite. It does not require Firebase credentials.

## Run locally

```zsh
cd pinger_backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python app.py
```

Open `http://127.0.0.1:5001/health`; a healthy response is `{"status":"ok","database":"sqlite"}`. The database is created at `pinger_backend/pinger.sqlite3`, and image files are written to `pinger_backend/images/`.

For Flutter Web on the same Mac, set `FLASK_URL=http://127.0.0.1:5001` in `pinger_application/.env`. The API permits local browser origins for development. Keep the local Flask process on its default `127.0.0.1` host while testing in Chrome.

REST does not require ngrok. Use ngrok only when another device or network needs to reach the Mac. For a phone on the same Wi-Fi, the Mac's local IP can be used instead. Do not commit or share the ngrok authtoken. The API has no user authentication, so expose it only for short development sessions.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check Flask and SQLite startup |
| `POST` | `/sketches` | Save an original drawing PNG without AI generation |
| `POST` | `/create` | Save a generated PNG and its prompt |
| `GET` | `/read?limit=10` | List raw and generated images together |
| `GET` | `/images/<uuid>.png` | Serve a stored PNG |
| `PUT` | `/update/<id>` | Change the display name in metadata |
| `DELETE` | `/delete/<id>` | Delete metadata and its PNG |

Uploads use the `image` multipart field. `/sketches` accepts an optional `filename`; `/create` accepts `prompt` and an optional `filename`. Both accept optional sketch JSON in the `sketch` field. Only PNG files up to 16 MB are accepted. User supplied names are display labels only; disk names are UUIDs.

## SQLite schema

The schema is created on startup with direct SQL in `app.py`:

```sql
CREATE TABLE IF NOT EXISTS image_metadata (
    id TEXT PRIMARY KEY,
    image_type TEXT NOT NULL CHECK (image_type IN ('generated', 'raw')),
    display_name TEXT NOT NULL,
    filename TEXT NOT NULL UNIQUE,
    prompt TEXT NOT NULL DEFAULT '',
    sketch_json TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_image_metadata_created_at
    ON image_metadata(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_image_metadata_type_created_at
    ON image_metadata(image_type, created_at DESC);
```

`id` identifies the API record, while `filename` is a server-generated UUID PNG name. Both record identifiers and stored filenames are independent of the user supplied display name. The general time index supports the combined newest-first list; the composite index supports filtering by `image_type` and newest-first ordering.

## CRUD verification

```zsh
python -m pytest
```

The tests use temporary SQLite databases and image folders. They cover health, raw and generated creation, combined listing, image retrieval, rename, deletion, unsafe display names, invalid PNGs, and limit validation.

Existing files in `images/` are not automatically imported into SQLite. If previous Firestore records need to appear in `/read`, migrate their metadata explicitly before relying on the new list.
