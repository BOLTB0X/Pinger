from io import BytesIO
import sqlite3

import pytest

from app import create_app
from DB.backfill_sqlite_metadata import backfill_missing_images


PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"test image body"


@pytest.fixture
def client(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "test.sqlite3"),
            "UPLOAD_FOLDER": str(tmp_path / "images"),
        }
    )
    return app.test_client()


def test_health_reports_sqlite(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "sqlite"}


def test_raw_and_generated_images_share_list(client):
    raw_response = client.post(
        "/sketches",
        data={
            "filename": "내 손그림",
            "sketch": '[{"points":[],"strokeWidth":4}]',
            "image": (BytesIO(PNG_BYTES), "sketch.png"),
        },
        content_type="multipart/form-data",
    )
    generated_response = client.post(
        "/create",
        data={
            "filename": "generated",
            "prompt": "a blue bird",
            "image": (BytesIO(PNG_BYTES), "generated.png"),
        },
        content_type="multipart/form-data",
    )

    assert raw_response.status_code == 201
    assert generated_response.status_code == 201
    rows = client.get("/read?limit=10").get_json()
    assert {row["image_type"] for row in rows} == {"raw", "generated"}
    assert next(row for row in rows if row["image_type"] == "raw")["filename"] == "내 손그림.png"
    assert next(row for row in rows if row["image_type"] == "raw")["sketch"] == '[{"points":[],"strokeWidth":4}]'


def test_saved_image_can_be_read_renamed_and_deleted(client, tmp_path):
    saved = client.post(
        "/sketches",
        data={"filename": "first", "image": (BytesIO(PNG_BYTES), "first.png")},
        content_type="multipart/form-data",
    ).get_json()
    image_id = saved["doc_id"]

    image_response = client.get("/" + saved["image_url"])
    assert image_response.status_code == 200
    assert image_response.data == PNG_BYTES

    renamed = client.put(f"/update/{image_id}", data={"filename": "두 번째"})
    assert renamed.status_code == 200
    row = client.get("/read").get_json()[0]
    assert row["filename"] == "두 번째.png"
    assert row["image_url"] == saved["image_url"]

    stored_path = tmp_path / "images" / image_id
    assert not stored_path.exists()
    actual_image_path = tmp_path / "images" / row["image_url"].split("/")[-1]
    assert actual_image_path.exists()

    deleted = client.delete(f"/delete/{image_id}")
    assert deleted.status_code == 200
    assert client.get("/read").get_json() == []
    assert not actual_image_path.exists()


def test_untrusted_filename_never_controls_storage_path(client, tmp_path):
    saved = client.post(
        "/sketches",
        data={
            "filename": "../../outside",
            "image": (BytesIO(PNG_BYTES), "../../outside.png"),
        },
        content_type="multipart/form-data",
    ).get_json()

    filename = saved["image_url"].split("/")[-1]
    assert filename.endswith(".png")
    assert len(filename) == 36
    assert (tmp_path / "images" / filename).is_file()
    assert not (tmp_path / "outside.png").exists()


def test_invalid_images_and_limit_are_rejected(client):
    not_png = client.post(
        "/sketches",
        data={"image": (BytesIO(b"not a png"), "image.png")},
        content_type="multipart/form-data",
    )
    invalid_limit = client.get("/read?limit=not-a-number")

    assert not_png.status_code == 415
    assert invalid_limit.status_code == 400


def test_invalid_sketch_json_is_rejected(client):
    response = client.post(
        "/sketches",
        data={
            "filename": "invalid sketch",
            "sketch": "{invalid",
            "image": (BytesIO(PNG_BYTES), "sketch.png"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "sketch must contain valid JSON."}


def test_png_extension_is_not_duplicated_in_display_name(client):
    client.post(
        "/sketches",
        data={"filename": "draft.png", "image": (BytesIO(PNG_BYTES), "draft.png")},
        content_type="multipart/form-data",
    )

    assert client.get("/read").get_json()[0]["filename"] == "draft.png"


def test_backfill_previews_without_mutating_files_or_database(tmp_path):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    source = image_dir / "old drawing.png"
    source.write_bytes(PNG_BYTES)
    database = tmp_path / "test.sqlite3"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database),
            "UPLOAD_FOLDER": str(image_dir),
        }
    )

    count = backfill_missing_images(app)

    assert count == 1
    assert source.exists()
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM image_metadata").fetchone()[0] == 0


def test_backfill_registers_legacy_png_idempotently(tmp_path):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    source = image_dir / "old drawing.png"
    source.write_bytes(PNG_BYTES)
    database = tmp_path / "test.sqlite3"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database),
            "UPLOAD_FOLDER": str(image_dir),
        }
    )

    assert backfill_missing_images(app, apply=True) == 1
    assert backfill_missing_images(app, apply=True) == 0
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT image_type, display_name, filename, prompt, sketch_json "
            "FROM image_metadata"
        ).fetchone()

    assert row[0:2] == ("generated", "old drawing")
    assert row[3] == "Unknown"
    assert row[4] is None
    assert row[2].endswith(".png")
    assert len(row[2]) == 36
    assert not source.exists()
    assert (image_dir / row[2]).is_file()
