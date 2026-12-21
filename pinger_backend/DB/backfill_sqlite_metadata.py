"""Register legacy PNG files that do not yet have SQLite metadata."""

import argparse
import re
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
UUID_PNG_PATTERN = re.compile(r"^[0-9a-f]{32}\.png$")


def backfill_missing_images(
    app,
    *,
    apply: bool = False,
    image_type: str = "generated",
    prune_missing: bool = False,
) -> int:
    """Add unregistered PNGs; leave files and DB untouched unless apply=True."""
    if image_type not in {"generated", "raw"}:
        raise ValueError("image_type must be 'generated' or 'raw'")

    image_dir = Path(app.config["UPLOAD_FOLDER"])
    database = app.config["DATABASE"]
    image_dir.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT id, filename FROM image_metadata"
        ).fetchall()
        known_ids = {row["id"] for row in rows}
        known_filenames = {row["filename"] for row in rows}

        candidates = []
        reserved_ids = set(known_ids)
        reserved_filenames = set(known_filenames)
        for source in sorted(image_dir.iterdir()):
            if not source.is_file() or source.suffix.lower() != ".png":
                continue
            if source.name in known_filenames:
                continue
            try:
                with source.open("rb") as image_file:
                    if image_file.read(len(PNG_SIGNATURE)) != PNG_SIGNATURE:
                        print("건너뜀 (PNG 시그니처 불일치): {}".format(source.name))
                        continue
                modified_at = datetime.fromtimestamp(
                    source.stat().st_mtime, timezone.utc
                ).isoformat()
            except OSError as error:
                print("건너뜀 (파일 읽기 실패): {} ({})".format(source.name, error))
                continue

            if UUID_PNG_PATTERN.fullmatch(source.name) and source.stem not in reserved_ids:
                image_id = source.stem
                target = source
            else:
                image_id = uuid.uuid4().hex
                target = image_dir / "{}.png".format(image_id)
                while image_id in reserved_ids or target.name in reserved_filenames or target.exists():
                    image_id = uuid.uuid4().hex
                    target = image_dir / "{}.png".format(image_id)

            reserved_ids.add(image_id)
            reserved_filenames.add(target.name)
            display_name = source.stem[:100] or "Legacy image"
            candidates.append(
                {
                    "id": image_id,
                    "source": source,
                    "target": target,
                    "image_type": image_type,
                    "display_name": display_name,
                    "created_at": modified_at,
                }
            )

        missing_rows = []
        if prune_missing:
            for row in rows:
                if not (image_dir / row["filename"]).is_file():
                    missing_rows.append(row["id"])

        for item in candidates:
            print(
                "{} → {} [{}]".format(
                    item["source"].name,
                    item["target"].name,
                    item["image_type"],
                )
            )

        if missing_rows:
            print(
                "누락 파일로 삭제 예정인 SQLite 행: {}".format(
                    ", ".join(missing_rows)
                )
            )

        if not apply:
            print(
                "미리보기: {}개 파일을 등록할 수 있습니다. --apply로 반영하세요.".format(
                    len(candidates)
                )
            )
            return len(candidates)

        renamed = []
        try:
            if prune_missing:
                connection.executemany(
                    "DELETE FROM image_metadata WHERE id = ?",
                    [(image_id,) for image_id in missing_rows],
                )
            for item in candidates:
                if item["source"] != item["target"]:
                    item["source"].rename(item["target"])
                    renamed.append(item)
                connection.execute(
                    """INSERT INTO image_metadata
                       (id, image_type, display_name, filename, prompt, sketch_json, created_at)
                       VALUES (?, ?, ?, ?, ?, NULL, ?)""",
                    (
                        item["id"],
                        item["image_type"],
                        item["display_name"],
                        item["target"].name,
                        "Unknown",
                        item["created_at"],
                    ),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            for item in reversed(renamed):
                if item["target"].exists():
                    item["target"].rename(item["source"])
            raise

    print(
        "SQLite 메타데이터 등록 완료: {}개{}".format(
            len(candidates),
            ", 누락 행 삭제: {}개".format(len(missing_rows)) if prune_missing else "",
        )
    )
    return len(candidates)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SQLite에 없는 기존 PNG 파일을 메타데이터로 등록합니다."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="미리보기 대신 SQLite에 등록하고 비 UUID 파일은 UUID 파일명으로 변경합니다.",
    )
    parser.add_argument(
        "--image-type",
        choices=("generated", "raw"),
        default="generated",
        help="등록할 파일 종류 (기본값: generated)",
    )
    parser.add_argument(
        "--prune-missing",
        action="store_true",
        help="이미지 파일이 없는 기존 SQLite 행을 삭제합니다.",
    )
    parser.add_argument(
        "--database",
        help="대상 SQLite 파일 경로 (기본값: pinger_backend/DB/pinger.sqlite3)",
    )
    parser.add_argument(
        "--upload-folder",
        help="기존 PNG가 있는 폴더 경로 (기본값: pinger_backend/images)",
    )
    args = parser.parse_args()
    test_config = {}
    if args.database:
        test_config["DATABASE"] = str(Path(args.database).expanduser().resolve())
    if args.upload_folder:
        test_config["UPLOAD_FOLDER"] = str(
            Path(args.upload_folder).expanduser().resolve()
        )
    backfill_missing_images(
        create_app(test_config or None),
        apply=args.apply,
        image_type=args.image_type,
        prune_missing=args.prune_missing,
    )


if __name__ == "__main__":
    main()
