# [Pinger](https://github.com/BOLTB0X/Pinger)

<div align="center">

   <img src="https://github.com/BOLTB0X/Pinger/blob/Backend_modify_generate/Img/Pinger-main.png?raw=true"  style="border:1px solid #ddd; border-radius:4px;" />

   | Category | Detail |
   |---|---|
   | **Type** | Solo Project - 기획·설계·구현·테스트 전 과정을 단독으로 수행 |
   | **Period** | `2025.06 ~ 2025.07` (1차), `2026.12` (2차) |
   | **AI** | Gemini(1차) Copilot(2차) |
   | **Aim** | 각 개발 분야에서 핵심적인 '기본' 들로 구성한 프로젝트 |

</div>


> Github의 [README](https://github.com/BOLTB0X/Pinger)에서 관련 Code와 Demo Gif를 확인하실 수 있습니다.

---

## Development Environment

- **IDE**: *Visual Studio Code*
- **Client**: *Flutter* / *Dart*
- **Server**: *Python* / *Flask (REST API)*
- **DB**: *SQLite*
- **AI**: *ControlNet·Stable Diffusion v1.5 (Colab 환경: Hugging Face 모델 사용, 직접 개발 아님)*
- **OS**: *macOS*, *Window 11*

---

## Architecture

<div align="center">
  <img src="./img/aric-flow.png" width="70%" style="border:1px solid #ddd; border-radius:4px;" />
  <br>
  <p><strong> AI 생성 이미지 </strong></p>
</div>

---

## Features

### Client

<div align="center">
  <img src="./img/drawing.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./img/붓다_sk.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./img/cat_sk.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./img/프롬프트입력.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
</div>

- **Edit,Prompt** : 모바일은 드래그, 웹은 마우스로 드로잉 기능(펜 굵기, 지우개, Undo/Redo, 전체 삭제), 드로잉 기반으로 AI를 생성할 프롬프트 입력
- **Sketch Save & Reload:** 원본 손그림 PNG와 편집 가능한 선 데이터를 함께 저장하고, 목록에서 불러와 이어서 편집

### Backend

<div align="center">

  <img src="./img/세이브-ing.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./Img/세이브-com.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./img/붓다-세이브-ing.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./img/붓다-세이브-com.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <br>

   | <img src="./Img/이미지리스트-불러오기_덕.png" width="150" height="170"> <img src="./Img/이미지리스트-불러오기_스타.png" width="150" height="170"> | <img src="./Img/덕본원.png" width="150" height="170"> <img src="./Img/스타복원.png" width="150" height="170"> |
   | :---: | :---: |
   | 불러오기(ListView) | 불러오기(스케치 이미지) |

</div>

- **Generate:** 스케치 + 프롬프트 → ControlNet 이미지 생성 → 저장(AI 서버: Colab / mock)
- **저장:** `POST /sketches`로 PNG와 `SketchDTO` 배열(JSON)을 보내면 서버가 형식을 검증한 뒤 `sketch_json`에 저장
- ***REST API(CRUD):** `GET`(`/images/<uuid>.png`), `POST`(`/sketches`), `PUT`(`/update/<id>` ),  `DELETE`( `/delete/<id>`) 등
- **불러오기:** `GET /read` 응답의 `sketch` 필드를 클라이언트가 파싱해 `DrawingManager.loadSketches(...)`로 캔버스에 복원
- **DB:** 이미지 메타데이터와 스케치 JSON은 `pinger_backend/DB/pinger.sqlite3`의 `image_metadata` 테이블에 저장

---


## 1. 프로젝트에서 본인이 맡은 역할 및 구현 범위 (기획·설계·구현·테스트를 수행)

- **구현:** Flutter 드로잉 캔버스·목록·스케치 불러오기, Flask REST API, SQLite 스키마와 인덱스, 업로드 검증(PNG 시그니처·16MB·UUID 파일명), 기존 파일 백필 스크립트, pytest
- **가져다 쓴 것:** ControlNet·Stable Diffusion v1.5 모델(Hugging Face). 이미지 생성 모델은 직접 개발하지 않았습니다.
- **AI 도구 활용:** Copilot은 구현 초안과 테스트 초안 작성에 활용했고, 요구사항 정의·구조 설계·코드 리뷰와 수정·검증은 직접 수행했습니다.

## 2. 개발 과정에서 가장 중요했던 의사결정과 사유

### 2-1. 손그림을 PNG로만 저장하지 않고, 편집 가능한 선 데이터(`sketch_json`)를 함께 저장

- **배경:** PNG만 저장하면 불러온 뒤에는 이미지로만 볼 수 있고 캔버스에서 이어서 수정할 수 없었습니다.
- **결정:** 선 데이터(점 목록 + 굵기)를 JSON으로 DB에 저장하고, PNG는 미리보기·파일용으로만 둡니다. 서버는 PNG를 선으로 역변환하지 않습니다.
- **이유:** PNG에서 선을 복원하는 것은 정보 손실이 크고 복잡합니다. AI로 스케치를 추출하는 방법도 검토했지만 사용자가 실제로 그린 선과 달라질 수 있어, 직접 그린 선 데이터를 서버 DB에 저장하는 쪽을 택했습니다. 그러면 기기와 세션이 달라도 복원됩니다.
- **트레이드오프:** 이전 레코드에는 선 데이터가 없어 앱이 안내하고, 목록 응답이 `sketch` 크기만큼 커집니다.

---

### 2-2. 필요하지 않은 비동기 구조는 도입하지 않기: **202 작업** 을 시도했다가 취소

- **배경:** AI 생성은 수십 단계의 추론이라 응답이 길어, 요청 동안 HTTP 연결을 점유합니다.
- **시도:** `/generate`를 `202 Accepted` + 상태 조회 URL 방식으로 바꿔 보았습니다.
- **결정:** 되돌렸습니다. 인프로세스 작업 상태는 서버나 Colab이 재시작되면 사라지는 반쪽짜리 구조이고, 제대로 하려면 영속 큐가 필요해 "단순한 구조에서 필요한 것을 완벽히 한다"는 프로젝트 컨셉을 벗어나기 때문입니다.
- **한계와 남긴 과제:** 생성 요청은 지금 동기 호출입니다. 영속 큐와 함께 개선하는 과제로 남겼습니다.

---

<br/>

## 3. 해결하기 가장 어려웠던 문제와 해결 과정

**로컬 이미지 파일과 메타데이터가 어긋나던 문제**

- **증상:** 목록에서 누락되거나 삭제 대상이 맞지 않았습니다.
- **원인:** 기존 구현은 파일은 로컬 디스크, 메타데이터는 Firestore에 따로 저장했고, 사용자가 입력한 이름을 그대로 디스크 파일명으로 사용했습니다. 이름 변경은 파일명 변경(`os.rename`)과 Firestore 갱신 두 번이었고, `../` 같은 이름은 저장 폴더를 벗어날 수 있는 구조였습니다.
- **해결:**
  - DB의 `id`와 디스크 파일명을 서버가 만든 UUID로 고정하고, 사용자 이름은 `display_name`으로 분리해 이름 변경은 메타데이터만 수정하게 했습니다.
  - 메타데이터를 SQLite로 모아 `PRIMARY KEY`, `UNIQUE`, `CHECK`와 시간 인덱스로 어긋날 가능성을 줄이고 복구 수단을 만들었습니다.
  - 기존 PNG는 백필 스크립트로 등록합니다(기본 미리보기, `--apply`로 적용, 반복 실행해도 중복 없음, PNG 시그니처 검사, `--prune-missing`으로 사라진 파일의 행 정리).

```py
# 변경 전: 사용자 입력이 곧 파일 경로
image_path = os.path.join(UPLOAD_FOLDER, filename + ".png")

# 변경 후: 서버가 만든 UUID만 경로에 사용
image_id = uuid.uuid4().hex
stored_filename = f"{image_id}.png"
```

- **확인:** 경로 조작 요청(`../../outside`)이 저장 폴더를 벗어나지 않는지, 백필 미리보기와 반복 실행의 결과를 pytest로 확인했습니다.
- **한계:** 이전 Firestore의 프롬프트는 옮기지 못해 `Unknown`으로 채워졌습니다.

---

## 4. 프로젝트를 다시 개발한다면 개선하고 싶은 부분

- **AI 생성 요청 구조:** 작업 제출·상태 조회(`202`)와 영속 큐로 바꾸고, 중복 요청·재시도 정책과 Colab 재시작 시 복구를 정의하도록 개선해보고 싶습니다.
- **조회 API:** 목록은 가볍게 두고 `GET /sketches/<id>`로 스케치를 분리하며, 지금의 `limit`뿐인 목록은 커서 기반 페이지 처리로 확장하도록 개선해보고 싶습니다.
- **관계 모델링:** 이미지와 태그를 SQL로 관리해 태그 기준 조회·필터링을 지원하고, 프롬프트·스케치·생성 이미지를 함께 다루는 걸 구상해봤습니다.
- **서비스화:** 인증과 사용자별 데이터, 처음부터 설계한 마이그레이션·동기화 정책, 배포와 CI

## 5. 구현한 기능이 정상적으로 동작하는지 검증한 방법

**1. 앱 화면 흐름 확인**: 스케치 → 생성(로딩·성공·실패) → 저장 → 목록 → 이름 변경·삭제 → 스케치 불러오기·재편집을 Chrome과 모바일에서 직접 확인했습니다.
 
**2. 캔버스 Undo/Redo 동작 검증**
- **원인:** 그리는 중인 스케치, 완료된 스케치, 이력이 나뉘어 처리되면서 각 클래스의 책임이 모호했습니다.
- **수정:** `PathHistory`는 Undo/Redo 이력만 관리하고, `DrawingManager`가 스케치 시작·점 추가·완료 시 이력 반영을 담당하도록 역할을 다시 나누고 메서드를 정리했습니다.
- **확인:** Flutter 앱에서 그리기 → Undo → Redo → 새 선 그리기(Redo 이력 초기화) → 전체 삭제 → 저장된 스케치 불러오기 흐름을 직접 실행해 확인했습니다.

**3. SQLite 도입 과정에서 삭제·조회 요청에 잘못된 식별자가 전달될 가능성 검증**
- **원인:** Firestore 문서 식별자(`doc_id`), SQLite 이미지 UUID, 실제 저장 파일명을 같은 개념으로 취급했습니다.
- **수정:** 신규 로컬 API는 이미지 `id`(UUID)로 조회·삭제·수정하고, `filename`(`<UUID>.png`)은 실제 파일 경로로 분리했습니다. 기존 응답과의 호환을 위해 `doc_id` 필드는 유지했습니다. 관련 DTO와 API 요청, 삭제·이름 변경 코드를 하나씩 점검해 고쳤습니다.
- **확인:** 기존 SQLite 행과 로컬 파일을 기준으로 조회·삭제·이름 변경과 UUID 경로 제약을 pytest와 직접 실행으로 확인했습니다.

---
