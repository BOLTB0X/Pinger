"""Local Flask API for saving generated images and original sketches."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, Optional
from urllib.parse import urlsplit

from flask import Flask, jsonify, request, send_from_directory


BASE_DIR = Path(__file__).resolve().parent
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_IMAGE_BYTES = 16 * 1024 * 1024


def create_app(test_config: Optional[Dict] = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=str(BASE_DIR / "DB" / "pinger.sqlite3"),
        UPLOAD_FOLDER=str(BASE_DIR / "images"),
        MAX_CONTENT_LENGTH=MAX_IMAGE_BYTES,
        CORS_ALLOWED_ORIGINS=os.getenv("CORS_ALLOWED_ORIGINS", ""),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    initialize_database(app)

    @app.after_request
    def add_local_cors_headers(response):
        origin = request.headers.get("Origin")
        if origin and _origin_is_allowed(origin, app.config["CORS_ALLOWED_ORIGINS"]):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Vary"] = "Origin"
        return response

    @app.errorhandler(413)
    def image_too_large(_error):
        return jsonify({"error": "Image is larger than 16 MB."}), 413

    @app.get("/")
    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "database": "sqlite"}), 200

    @app.post("/create")
    def create_generated_image():
        """Keep the existing generated-image save endpoint compatible."""
        image = request.files.get("image")
        prompt = (request.form.get("prompt") or "").strip()
        display_name = request.form.get("filename") or "Generated image"
        sketch_json = request.form.get("sketch")
        if image is None or not prompt:
            return jsonify({"error": "image and prompt are required."}), 400
        return _save_image(
            app,
            image,
            image_type="generated",
            display_name=display_name,
            prompt=prompt,
            sketch_json=sketch_json,
        )

    @app.post("/sketches")
    def create_raw_sketch():
        """Save a hand-drawn PNG without calling the image-generation service."""
        image = request.files.get("image")
        if image is None:
            return jsonify({"error": "image is required."}), 400
        display_name = request.form.get("filename") or "Raw sketch"
        sketch_json = request.form.get("sketch")
        return _save_image(
            app,
            image,
            image_type="raw",
            display_name=display_name,
            prompt="",
            sketch_json=sketch_json,
        )

    @app.get("/read")
    def read_images():
        raw_limit = request.args.get("limit", "10")
        try:
            limit = int(raw_limit)
        except ValueError:
            return jsonify({"error": "limit must be an integer."}), 400
        if not 1 <= limit <= 100:
            return jsonify({"error": "limit must be between 1 and 100."}), 400

        with _connect(app) as connection:
            rows = connection.execute(
                """SELECT id, image_type, display_name, filename, prompt,
                          sketch_json, created_at
                   FROM image_metadata
                   ORDER BY created_at DESC, id DESC""",
            ).fetchall()
        image_dir = Path(app.config["UPLOAD_FOLDER"])
        available_rows = [
            row for row in rows if (image_dir / row["filename"]).is_file()
        ]
        return jsonify([_serialize_image(row) for row in available_rows[:limit]]), 200

    @app.get("/images/<path:filename>")
    def serve_image(filename: str):
        # Only UUID-based PNG names created by this service can be addressed.
        if not re.fullmatch(r"[0-9a-f]{32}\.png", filename):
            return jsonify({"error": "Image not found."}), 404
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.delete("/delete/<image_id>")
    def delete_image(image_id: str):
        row = _find_image(app, image_id)
        if row is None:
            return jsonify({"error": "Image not found."}), 404

        with _connect(app) as connection:
            connection.execute("DELETE FROM image_metadata WHERE id = ?", (image_id,))
        image_path = Path(app.config["UPLOAD_FOLDER"]) / row["filename"]
        image_path.unlink(missing_ok=True)
        return jsonify({"message": "Image deleted."}), 200

    @app.put("/update/<image_id>")
    def update_image_name(image_id: str):
        new_name = (request.form.get("filename") or "").strip()
        if not new_name:
            return jsonify({"error": "filename is required."}), 400

        row = _find_image(app, image_id)
        if row is None:
            return jsonify({"error": "Image not found."}), 404

        display_name = _display_name(new_name)
        with _connect(app) as connection:
            connection.execute(
                "UPDATE image_metadata SET display_name = ? WHERE id = ?",
                (display_name, image_id),
            )
        return jsonify({"message": "Image name updated."}), 200

    return app


def initialize_database(app: Flask) -> None:
    with _connect(app) as connection:
        connection.executescript(
            """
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
            """
        )


def _save_image(
    app: Flask,
    image,
    *,
    image_type: str,
    display_name: str,
    prompt: str,
    sketch_json: Optional[str],
):
    if sketch_json:
        try:
            json.loads(sketch_json)
        except (TypeError, json.JSONDecodeError):
            return jsonify({"error": "sketch must contain valid JSON."}), 400

    image_bytes = image.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes:
        return jsonify({"error": "image is empty."}), 400
    if len(image_bytes) > MAX_IMAGE_BYTES:
        return jsonify({"error": "Image is larger than 16 MB."}), 413
    if not image_bytes.startswith(PNG_SIGNATURE):
        return jsonify({"error": "Only PNG images are supported."}), 415

    image_id = uuid.uuid4().hex
    stored_filename = f"{image_id}.png"
    image_path = Path(app.config["UPLOAD_FOLDER"]) / stored_filename
    created_at = datetime.now(timezone.utc).isoformat()
    safe_display_name = _display_name(display_name)

    try:
        image_path.write_bytes(image_bytes)
        with _connect(app) as connection:
            connection.execute(
                """INSERT INTO image_metadata
                   (id, image_type, display_name, filename, prompt, sketch_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    image_id,
                    image_type,
                    safe_display_name,
                    stored_filename,
                    prompt,
                    sketch_json,
                    created_at,
                ),
            )
    except sqlite3.Error:
        image_path.unlink(missing_ok=True)
        app.logger.exception("Could not save image metadata")
        return jsonify({"error": "Could not save image metadata."}), 500
    except OSError:
        image_path.unlink(missing_ok=True)
        app.logger.exception("Could not write image file")
        return jsonify({"error": "Could not save image file."}), 500

    return jsonify(
        {
            "message": "Image saved.",
            "doc_id": image_id,
            "image_url": f"images/{stored_filename}",
            "image_type": image_type,
        }
    ), 201


@contextmanager
def _connect(app: Flask) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _find_image(app: Flask, image_id: str):
    with _connect(app) as connection:
        return connection.execute(
            """SELECT id, image_type, display_name, filename, prompt, created_at
               FROM image_metadata WHERE id = ?""",
            (image_id,),
        ).fetchone()


def _serialize_image(row: sqlite3.Row) -> dict:
    return {
        "doc_id": row["id"],
        "image_type": row["image_type"],
        "filename": f"{row['display_name']}.png",
        "prompt": row["prompt"],
        "image_url": f"images/{row['filename']}",
        "timestamp": row["created_at"],
        "sketch": row["sketch_json"],
    }


def _display_name(value: str) -> str:
    # This is only a DB display label; the stored path always comes from a UUID.
    safe_name = re.sub(r"[\x00-\x1f/\\]", "_", value).strip(" ._")
    if safe_name.lower().endswith(".png"):
        safe_name = safe_name[:-4].rstrip(" ._")
    return safe_name[:100] or "Untitled image"


def _origin_is_allowed(origin: str, configured_origins: str) -> bool:
    allowed = {item.strip() for item in configured_origins.split(",") if item.strip()}
    if origin in allowed:
        return True
    parsed = urlsplit(origin)
    return parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}


app = create_app()


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5001"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host=host, port=port, debug=debug)
