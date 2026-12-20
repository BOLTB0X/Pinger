# Flask API와 SQLite

백엔드는 AI 생성 이미지와 원본 손그림 PNG를 같은 이미지 디렉터리에 저장하고, 두 이미지의 메타데이터를 SQLite에서 함께 관리합니다. Firebase 인증 정보는 필요하지 않습니다.

## 로컬 실행

```zsh
cd pinger_backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python app.py
```

브라우저에서 `http://127.0.0.1:5001/health`를 열어 `{"status":"ok","database":"sqlite"}` 응답을 확인합니다. SQLite 파일은 `pinger_backend/DB/pinger.sqlite3`에 만들어지고, 이미지 파일은 `pinger_backend/images/`에 저장됩니다.

같은 Mac에서 Flutter Web을 실행할 때는 `pinger_application/.env`에 다음 값을 설정합니다.

```env
FLASK_URL=http://127.0.0.1:5001
```

개발 중인 로컬 브라우저 origin은 API에서 허용합니다. Chrome으로 확인할 때 Flask는 기본값인 `127.0.0.1`에서 실행하면 됩니다.

REST API를 쓰는 데 ngrok은 필요하지 않습니다. 다른 기기나 외부 네트워크에서 Mac에 접속할 때만 터널을 사용하세요. ngrok 설정이 초기화된 경우, 터널을 열기 전에 개인 터미널에서 `ngrok config add-authtoken <인증키>`를 다시 실행하고 `ngrok http 5001`로 Flask 포트를 연결합니다. 인증키는 저장소, 앱의 `.env`, 채팅에 넣지 마세요. 로컬 Flask API에는 사용자 인증이 없으므로 개발 확인이 끝나면 터널을 종료하세요. 자세한 내용은 [ngrok Agent 인증키 안내](https://ngrok.com/docs/gateway/agent/authtokens)를 참고하세요.

## API 경로

| 메서드 | 경로 | 용도 |
| --- | --- | --- |
| `GET` | `/health` | Flask와 SQLite 기동 상태 확인 |
| `POST` | `/sketches` | AI 생성 없이 원본 손그림 PNG 저장 |
| `POST` | `/create` | 생성된 PNG와 프롬프트 저장 |
| `GET` | `/read?limit=10` | 원본·생성 이미지 통합 목록 조회 |
| `GET` | `/images/<uuid>.png` | 저장된 PNG 제공 |
| `PUT` | `/update/<id>` | 메타데이터의 표시 이름 수정 |
| `DELETE` | `/delete/<id>` | 메타데이터와 PNG 삭제 |

업로드 파일은 multipart의 `image` 필드로 보냅니다. `/sketches`는 선택적으로 `filename`을 받고, `/create`는 `prompt`와 선택적 `filename`을 받습니다. 두 경로 모두 선택적 `sketch` JSON을 받을 수 있습니다. PNG 형식만 허용하고 파일 크기는 16MB 이하로 제한합니다. 사용자가 보낸 이름은 표시용으로만 저장하고 실제 디스크 파일명은 UUID로 생성합니다.

캔버스의 편집 가능한 선을 다시 불러오려면 `/sketches` 요청의 `sketch` 필드에 `SketchDTO` 배열을 JSON 문자열로 보내야 합니다. 예:

```json
[{"points":[{"x":10,"y":20},{"x":11,"y":21}],"strokeWidth":4}]
```

Flask는 이 값을 검증한 뒤 `image_metadata.sketch_json`에 그대로 저장하고 `/read` 응답의 `sketch`로 반환합니다. PNG는 미리보기/파일용으로만 저장되며, 서버가 PNG를 다시 선 데이터로 변환하지 않습니다. 백필 또는 이전 버전에서 생성된 레거시 메타데이터는 `sketch_json`이 없을 수 있으며, 이 경우 앱은 불러오기 대신 스케치 정보가 없다는 안내를 표시해야 합니다.

## SQLite 테이블과 인덱스

아래 SQL은 `app.py`에서 직접 실행해 스키마를 생성합니다.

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

`id`는 API 레코드를 식별하고, `filename`은 서버가 만든 UUID PNG 파일명을 저장합니다. 두 값 모두 사용자 표시 이름과 별개입니다. 시간 인덱스는 전체 이미지를 최신순으로 정렬할 때 사용하고, 복합 인덱스는 이미지 종류별 최신순 조회를 지원합니다.

## CRUD 검증

```zsh
python -m pytest
```

테스트는 임시 SQLite DB와 이미지 디렉터리를 사용합니다. 서버 상태, 원본·생성 이미지 생성과 통합 목록, 이미지 조회, 이름 변경, 삭제, 경로 조작 방지, 잘못된 PNG와 limit 검증을 확인합니다.

기존 `images/` 파일은 SQLite에 자동 등록되지 않습니다. 이전 Firestore 메타데이터를 새 목록에서도 보여야 한다면, 새 목록을 사용하기 전에 기존 메타데이터를 별도로 마이그레이션해야 합니다.

### 기존 PNG 파일을 기본 메타데이터로 등록

`images/` 폴더에 파일은 있지만 SQLite 행이 없는 PNG를 찾으려면 먼저 미리보기 명령을 실행합니다.

```zsh
python DB/backfill_sqlite_metadata.py
```

기본 실행은 DB와 파일을 바꾸지 않습니다. 목록을 확인한 뒤 실제로 등록하려면 `--apply`를 추가합니다.

```zsh
python DB/backfill_sqlite_metadata.py --apply
```

이 스크립트는 이전 Firebase 동기화 코드처럼 누락된 파일의 기본 레코드를 만듭니다. 기존 파일명은 표시 이름으로 보존하고, DB `id`와 디스크 파일명은 UUID로 생성하며, `prompt`는 `Unknown`, `created_at`은 파일 수정 시각으로 채웁니다. 별도 지정이 없으면 `image_type`은 `generated`입니다. 폴더의 모든 미등록 이미지가 원본 손그림인 경우에만 `--image-type raw`를 사용하세요. Firestore 문서의 프롬프트나 메타데이터를 가져오는 작업은 포함하지 않습니다.

기본 경로가 아닌 SQLite나 이미지 폴더를 대상으로 할 때는 다음 옵션을 사용할 수 있습니다.

```zsh
python DB/backfill_sqlite_metadata.py --apply \
  --database /path/to/pinger.sqlite3 \
  --upload-folder /path/to/images \
  --image-type raw
```
