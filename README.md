# Pinger

<div align="center">

   <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/Pinger-main.png?raw=true" style="border:1px solid #ddd; border-radius:4px;" />
   <p><strong> 손그림을 저장하고 편집하며 AI 이미지로 변환하는 풀스택 서비스 </strong></p>
</div>

- **IDE**: *Visual Studio Code*
- **Client**: *Flutter* / *Dart*
- **Backend**: *Python* / *Flask (REST API)*
- **DB**: *SQLite* (이미지 메타데이터), *로컬 이미지 파일 저장*
- **AI**: *ControlNet·Stable Diffusion v1.5 (Colab 환경: Hugging Face 모델 사용, 직접 개발 아님)*
- **OS**: *macOS*, *Window 11*

---

## Architecture

<div align="center">
  <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/aric-flow.png?raw=true" style="border:1px solid #ddd; border-radius:4px;" />
  <br>
  <p><strong> AI 생성 이미지 </strong></p>
</div>

Flutter로 구현한 드로잉 화면에서 스케치를 작성하고, Flask 서버를 통해 AI 추론을 요청하여 생성된 이미지를 저장하고 관리할 수 있도록 구현했습니다.

화면부터 API, 데이터베이스, 외부 AI 추론 서버 연동까지 직접 설계하고 구현했으며, 다른 기기에서도 접속하여 기능을 확인할 수 있도록 실행 환경을 구성했습니다.

---

## Features

### Client - Drawing

<details>
<summary> Demo gif </summary>

<div align="center">
  <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/drawing.png?raw=true" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EB%B6%93%EB%8B%A4_sk.png?raw=true" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/cat_sk.png?raw=true" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
</div>

<p align="center">
  <table style="width:100%; text-align:center; border-spacing:20px;">
    <tr>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EB%8B%88%EC%B2%B4%20%EB%93%9C%EB%A1%9C%EC%9E%89.gif?raw=true" 
             alt="image 1" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EC%96%B8%EB%8D%94%EB%8D%94%EB%B6%80%EC%B2%98-%EB%93%9C%EB%A1%9C%EC%9E%89.gif?raw=true" 
             alt="image 2" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EC%9D%BC%EB%B0%98-draw.gif?raw=true" 
             alt="image 2" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
    </tr>
    <tr>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        ex 그리기 1
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        ex 그리기 2
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        ex 그리기 3
      </p>
      </td>
    </tr>
  </table>
</p>

</details>


<details>
<summary> 그리기 캔버스 (DrawingCanvas) Code </summary>

```dart
class DrawingCanvas extends StatelessWidget {
  final GlobalKey repaintKey;
  final bool isDrawingEnabled;

  const DrawingCanvas({
    super.key,
    required this.repaintKey,
    this.isDrawingEnabled = true,
  });

  @override
  Widget build(BuildContext context) {
    final manager = context.watch<DrawingManager>();

    return RepaintBoundary(
      key: repaintKey,
      child: GestureDetector(
        onPanStart: (details) {
          RenderBox box = context.findRenderObject() as RenderBox;
          Offset point = box.globalToLocal(details.globalPosition);
          isDrawingEnabled ? manager.startSketch(point) : null;
        },
        onPanUpdate: (details) {
          RenderBox box = context.findRenderObject() as RenderBox;
          Offset point = box.globalToLocal(details.globalPosition);
          isDrawingEnabled ? manager.addPoint(point) : null;
        },
        onPanEnd: (_) => isDrawingEnabled ? manager.endSketch() : null,
        child: Container(
          color: Colors.white,
          child: CustomPaint(
            painter: DrawingPainter(
              manager.sketches,
              currentPoint: manager.currentDrawingPoint,
            ),
            size: Size.infinite,
          ),
        ),
      ),
    );
  } // build
} // DrawingCanvas
```

</details>


<details>
<summary> 그리기 렌더링 (DrawingPainter) Code </summary>

```dart
class DrawingPainter extends CustomPainter {
  final List<Sketch> sketches;
  final Offset? currentPoint;

  DrawingPainter(this.sketches, {this.currentPoint});

  // Methods
  // ...

  @override
  void paint(Canvas canvas, Size size) {
    canvas.saveLayer(Offset.zero & size, Paint());

    for (final sketch in sketches) {
      canvas.drawPath(sketch.path, sketch.paint);
    }

    if (currentPoint != null) {
      final glowPaint = Paint()
        ..color = Colors.black.withValues(alpha: 0.2)
        ..style = PaintingStyle.fill
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8);

      canvas.drawCircle(currentPoint!, 16, glowPaint);
    }

    canvas.restore();
  } // paint

  @override
  bool shouldRepaint(covariant DrawingPainter oldDelegate) {
    return oldDelegate.sketches != sketches ||
        oldDelegate.currentPoint != currentPoint;
  } // shouldRepaint
} // DrawingPainter
```
</details>


---

### Client - 편집

<details>
<summary> Demo gif </summary>

<p align="center">
  <table style="width:100%; text-align:center; border-spacing:20px;">
    <tr>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EA%B7%B8%EB%A6%BC%20%ED%9B%84%20%ED%85%8D%EC%8A%A4%ED%8A%B8%ED%95%84%EB%93%9C%20%ED%99%95%EC%9D%B8.gif?raw=true" 
             alt="image 1" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://raw.githubusercontent.com/BOLTB0X/Pinger/refs/heads/main/Img/%ED%8E%AD%EA%B7%84%20-%201.gif" 
             alt="image 1" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%ED%8E%9C-%EA%B5%B5%EA%B8%B0-%EC%A1%B0%EC%A0%95.gif?raw=true" 
             alt="image 2" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
    </tr>
    <tr>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        프롬프트 입력 1
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        프롬프트 입력 2
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        펜 굵기
      </p>
      </td>
    </tr>
  </table>
</p>

<p align="center">
  <table style="width:100%; text-align:center; border-spacing:20px;">
    <tr>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/undo.gif?raw=true" 
             alt="image 1" 
             style="width:180px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/redo.gif?raw=true" 
             alt="image 2" 
             style="width:180px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EC%A7%80%EC%9A%B0%EA%B0%9C.gif?raw=true" 
             alt="image 2" 
             style="width:180px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EC%A0%84%EC%B2%B4%EC%82%AD%EC%A0%9C.gif?raw=true" 
             alt="image 2" 
             style="width:180px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
    </tr>
    <tr>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        ⬅
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        ➡
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        지우개
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        전체삭제
      </p>
      </td>
    </tr>
  </table>
</p>

</details>

<details>
<summary> 경로 기록 (PathHistory) Code </summary>

```dart
class PathHistory {
  final List<Sketch> _sketches = [];
  final List<Sketch> _undone = [];

  List<Sketch> get sketches => List.unmodifiable(_sketches);

  // 새로운 스케치 추가
  void add(Sketch sketch) {
    _sketches.add(sketch);
    _undone.clear();
  }

  // 전체 삭제
  void clear() {
    _sketches.clear();
    _undone.clear();
  }

  // 실행 취소 (undo)
  void undo() {
    if (_sketches.isNotEmpty) {
      _undone.add(_sketches.removeLast());
    }
  }

  // 다시 실행 (redo)
  void redo() {
    if (_undone.isNotEmpty) {
      _sketches.add(_undone.removeLast());
    }
  }
} // PathHistory
```

</details>

<details>
<summary> 그리기 상태 관리 (DrawingManager) Code </summary>

```dart
class DrawingManager extends ChangeNotifier {
  final PathHistory _history = PathHistory();
  Sketch? _currentSketch;
  bool _eraseMode = false;
  double _strokeWidth = 4.0;

  List<Sketch> get sketches {
    if (_currentSketch == null) return _history.sketches;
    return [..._history.sketches, _currentSketch!];
  } // sketches

  Offset? get currentDrawingPoint {
    final metrics = _currentSketch?.path.computeMetrics().toList();
    if (metrics == null || metrics.isEmpty) return null;

    final lastMetric = metrics.last;
    final lastTangent = lastMetric.getTangentForOffset(lastMetric.length);
    return lastTangent?.position;
  } // currentDrawingPoint

  set eraseMode(bool val) {
    _eraseMode = val;
  } // eraseMode

  set strokeWidth(double val) {
    _strokeWidth = val;
  } // strokeWidth

  // Methods
  // ....

  void startSketch(Offset point, {Color color = Colors.black}) {
    final paint = Paint()
      ..color = _eraseMode ? const Color(0x00000000) : color
      ..blendMode = _eraseMode ? BlendMode.clear : BlendMode.srcOver
      ..strokeWidth = _eraseMode ? _strokeWidth * 5.0 : _strokeWidth
      ..strokeCap = StrokeCap.round
      ..style = PaintingStyle.stroke;

    final path = Path()..moveTo(point.dx, point.dy);
    _currentSketch = Sketch(path: path, paint: paint);
  } // startSketch

  void addPoint(Offset point) {
    _currentSketch?.path.lineTo(point.dx, point.dy);
    notifyListeners();
  } // addPoint

  void endSketch() {
    if (_currentSketch != null) {
      _history.add(_currentSketch!);
      _currentSketch = null;
      notifyListeners();
    }
  } // endSketch

  void clear() {
    _history.clear();
    _currentSketch = null;
  } // clear

  void undo() {
    _history.undo();
  } // undo

  void redo() {
    _history.redo();
  } // undo
} // DrawingManager
```

</details>

<details>
<summary> 스케치 불러오기 </summary>

현재 버전에는 스케치 전용 조회 엔드포인트가 없는데, 원본·생성 이미지 목록을 가져오는 `GET /read` 응답의 `sketch` 필드에 저장된 `SketchDTO` JSON이 함께 반환

```zsh
curl "http://127.0.0.1:5001/read?limit=10"
```

```json
[
  {
    "doc_id": "<uuid>",
    "image_type": "raw",
    "filename": "내 손그림.png",
    "prompt": "",
    "image_url": "images/<uuid>.png",
    "timestamp": "<ISO-8601>",
    "sketch": "[{\"points\":[{\"x\":10,\"y\":20}],\"strokeWidth\":4}]"
  }
]
```

`sketch`는 이미지가 저장될 때 받은 문자열을 검증 후 그대로 SQLite에 저장하며, `/read` 응답에서는 문자열로 반환됌

Flutter는 이를 `jsonDecode`한 뒤 `SketchDTO.fromJson(...)`으로 캔버스 선 데이터로 복원

```dart
final decoded = jsonDecode(image.sketchJson!) as List<dynamic>;
final sketches = decoded
    .map((item) => SketchDTO.fromJson(item as Map<String, dynamic>).toDomain())
    .toList();
drawingManager.loadSketches(sketches);
```

레거시 메타데이터에 `sketch_json`이 없을 수 있으며, 이 경우 앱에서 스케치 불러오기 안내를 표시해야 함

</details>

---


## Backend

### Backend - AI(Hugging Face 모델) 활용

<details>
<summary> Demo gif </summary>

<p align="center">
  <table style="width:100%; text-align:center; border-spacing:20px;">
    <tr>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EB%8B%88%EC%B2%B4%20%EB%B3%80%ED%99%98%20%EB%B0%8F%20%EC%A0%80%EC%9E%A5.gif?raw=true" 
             alt="image 1" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EC%96%B8%EB%8D%94%EB%8D%94%EB%B6%80%EC%B2%98-%EA%B2%B0%EA%B3%BC%20%EB%B0%8F%20%EC%A0%80%EC%9E%A5.gif?raw=true" 
             alt="image 2" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
      <td style="text-align:center; vertical-align:middle;">
        <p align="center">
        <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EB%A6%AC%EC%8A%A4%ED%8A%B8%EB%B7%B0.jpg?raw=true" 
             alt="image 2" 
             style="width:200px; height:400px; object-fit:contain; border:1px solid #ddd; border-radius:4px;"/>
        </p>
      </td>
    </tr>
    <tr>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        결과 반환 및 저장 1
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        결과 반환 및 저장 2
      </p>
      </td>
      <td style="text-align:center; font-size:14px; font-weight:bold;">
      <p align="center">
        list
      </p>
      </td>
    </tr>
  </table>
</p>

</details>


<details>
<summary> AI 이미지 생성 Code  </summary>

```py
class ImageAI:
    def __init__(self):
        self.hed = HEDdetector.from_pretrained('lllyasviel/Annotators')

        # ControlNet Scribble 모델 로드
        self.controlnet = ControlNetModel.from_pretrained(
            "lllyasviel/sd-controlnet-scribble",
            torch_dtype=torch.float16
        )

        # Stable Diffusion 파이프라인 설정
        self.pipe = StableDiffusionControlNetPipeline.from_pretrained(
            "runwayml/stable-diffusion-v1-5",
            controlnet=self.controlnet,
            safety_checker=None,
            torch_dtype=torch.float16
        )

        self.pipe.scheduler = UniPCMultistepScheduler.from_config(self.pipe.scheduler.config)
        self.pipe.enable_model_cpu_offload()
    ## __init__(self)

    def generate_from_sketch(self, b64_string: str, prompt: str) -> str:
        init_image = self.__base64_to_pil(b64_string)

        detected_scribble = self.hed(init_image) # 선 감지

        output_image = self.pipe(
            prompt=prompt,
            image=detected_scribble,
            guidance_scale=7.5,
            num_inference_steps=30
        ).images[0]

        self.__save_to_drive(output_image, prompt)

        return self.__pil_to_base64(output_image)
    ## generate_from_sketch(self, b64_string: str, prompt: str)

    @staticmethod
    def __save_to_drive(img: Image.Image, prompt: str):
        save_dir = "/content/drive/MyDrive/"
        os.makedirs(save_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}.png"
        save_path = os.path.join(save_dir, filename)
        img.save(save_path)
        print(f"이미지가 Google Drive에 저장되었습니다: {save_path}")
    ## __save_to_drive(img: Image.Image, prompt: str)

    @staticmethod
    def __base64_to_pil(b64_string: str) -> Image.Image:
        img_bytes = base64.b64decode(b64_string)
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        return img
    ## __base64_to_pil(b64_string: str)

    @staticmethod
    def __pil_to_base64(img: Image.Image) -> str:
        buffered = io.BytesIO()
        img.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode()
    ## __pil_to_base64(img: Image.Image)
## class ImageAI
```

```py
@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    base64_image = data.get("image")
    prompt = data.get("prompt")

    if not base64_image or not prompt:
        return jsonify({"error": "Missing image or prompt"}), 400

    try:
        result_base64 = image_ai.generate_from_sketch(base64_image, prompt)
        return jsonify({"image": result_base64})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
## generate
```

</details>

<details>
<summary> Generate API </summary>

```py
@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    base64_image = data.get("image")
    prompt = data.get("prompt")

    if not base64_image or not prompt:
        return jsonify({"error": "Missing image or prompt"}), 400

    try:
        result_base64 = image_ai.generate_from_sketch(base64_image, prompt)
        return jsonify({"image": result_base64})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
## generate
```
</details>

---

### Backend - Firestore -> SQLite

<details>
<summary> SQLite </summary>

현재 백엔드는 Firebase/Firestore 대신 **Flask와 SQLite를 사용**

- 이미지 메타데이터와 스케치 JSON은 `pinger_backend/DB/pinger.sqlite3`의 `image_metadata` 테이블에 저장
- 실제 PNG 파일은 `pinger_backend/images/`에 UUID 기반 파일명으로 저장
- `pinger_backend/firebase/`의 코드는 과거 Firestore 및 이미지 동기화 유틸리티이며, 현재 실행 경로는 아님
- 기존 Firestore 문서를 새로운 SQLite 목록으로 바로 마이그레이션하는 코드는 포함되어 있지 않음
  - 기존 이미지가 파일로만 남아 있는 경우 `pinger_backend/DB/backfill_sqlite_metadata.py`로 메타데이터를 백필 가능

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
```

> 위 SQL의 실제 스키마는 [pinger_backend/app.py](pinger_backend/app.py)와 [백엔드 안내 문서](pinger_backend/README.md)에 있습니다. 아래의 과거 Firestore 예시는 마이그레이션 전 구현 참고용입니다.

</details>

### Backend - 이미지 저장·조회·수정·삭제 REST API

<details>
<summary> Demo gif </summary>

<div align="center">

  <img src="https://github.com/BOLTB0X/Pinger/blob/main/Img/%EC%84%B8%EC%9D%B4%EB%B8%8C-ing.png?raw=true" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./Img/세이브-com.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./Img/붓다-세이브-ing.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />
  <img src="./Img/붓다-세이브-com.png" width="130" height="240" style="border:1px solid #ddd; border-radius:4px;" />

  | <img src="./Img/star_생성.gif" width="250" height="250"> | <img src="./Img/이미지리스트-불러오기_스타.png" width="250" height="250"> | <img src="./Img/스타복원.png" width="250" height="250"> |
  | :---: | :---: | :---: |
  | 생성 이미지 | 복원 | 스케치 이미지 |

  | <img src="./Img/이미지리스트-불러오기_덕.png" width="300" height="300"> | <img src="./Img/덕본원.png" width="300" height="300"> |
  | :---: | :---: |
  | 복원 | 스케치 이미지 |

</div>
 </details>


<details>
<summary> Method + Path </summary>

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `POST` | `/sketches` | 원본 손그림 PNG와 선택적 스케치 JSON 저장 |
| `POST` | `/create` | 생성 이미지 PNG와 프롬프트 저장 |
| `GET` | `/read?limit=10` | 원본·생성 이미지 통합 목록 조회 |
| `GET` | `/images/<uuid>.png` | 저장된 PNG 조회 |
| `PUT` | `/update/<id>` | 표시 이름 수정 |
| `DELETE` | `/delete/<id>` | 메타데이터와 PNG 삭제 |

업로드는 `multipart/form-data`의 `image` 필드로 보내며, PNG만 허용하고 최대 16MB

저장 시 사용자가 보낸 이름은 표시용 `display_name`으로 저장되고, 디스크 파일명은 UUID로 생성

</details>

<details>
<summary> 이미지 저장·조회·수정·삭제 Code </summary>

```py
# 원본 스케치 저장
@app.post("/sketches")
def create_raw_sketch():
    image = request.files.get("image")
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

# 생성 이미지 저장
@app.post("/create")
def create_generated_image():
    image = request.files.get("image")
    prompt = (request.form.get("prompt") or "").strip()
    display_name = request.form.get("filename") or "Generated image"
    sketch_json = request.form.get("sketch")
    return _save_image(
        app,
        image,
        image_type="generated",
        display_name=display_name,
        prompt=prompt,
        sketch_json=sketch_json,
    )
```

위와 같은 간략 코드는 실제 구현의 핵심을 표시한 것이며, 전체 구현과 응답 코드는 [pinger_backend/app.py](pinger_backend/app.py)를 참고

</details>


### Backend - Test Code

<details>
<summary> Intro </summary>

현재 백엔드 테스트는 `tmp_path` 아래의 임시 SQLite DB와 임시 이미지 폴더를 사용

각 테스트가 독립된 임시 저장소를 사용하므로 실제 운영 데이터나 이미지가 변경되지 않음

```zsh
cd pinger_backend
python -m pytest
```

전체 테스트는 [pinger_backend/tests/test_app.py](pinger_backend/tests/test_app.py)에서 확인할 수 있음


</details>


<details>
<summary><code>test_health_reports_sqlite(client)</code></summary>

`/health` 경로가 정상 응답하는지와 현재 데이터베이스가 SQLite로 설정되었는지 확인합니다.

```py
def test_health_reports_sqlite(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "sqlite"}
```

- `client.get("/health")`: Flask 테스트 클라이언트로 헬스 체크 요청을 보냄
- `status_code == 200`: 서버가 정상 상태로 응답했는지 확인
- `get_json() == ...`: 응답 본문이 Flask와 SQLite 상태를 정확히 나타내는지 확인

</details>

<details>
<summary><code>test_raw_and_generated_images_share_list(client)</code></summary>

원본 손그림(`/sketches`)과 생성 이미지(`/create`)가 각각 저장된 뒤, 통합 목록(`/read`)에 모두 포함되는지 확인

```py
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
```

- 두 경로의 업로드는 `multipart/form-data`로 전송
- 원본 행의 표시 이름과 스케치 JSON도 함께 검증
- 이 테스트는 원본과 생성 이미지가 서로 별도 목록이 아니라 하나의 SQLite 목록으로 통합되는 것을 보장

</details>

<details>
<summary><code>test_saved_image_can_be_read_renamed_and_deleted(client, tmp_path)</code></summary>

이미지 저장 후 조회, 표시 이름 변경, 삭제까지 이어지는 전체 CRUD 흐름을 확인

```py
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

    deleted = client.delete(f"/delete/{image_id}")
    assert deleted.status_code == 200
```

- 저장 응답의 `doc_id`와 `image_url`을 다음 요청에 사용
- 실제 응답 PNG 바이트가 저장한 바이트와 같은지 확인.
- 이름 변경은 디스크 파일의 물리적 이름이 아닌 메타데이터의 표시 이름을 변경하는 동작
- 삭제 후 목록과 실제 이미지 파일이 모두 제거되는지도 확인

</details>

<details>
<summary><code>test_untrusted_filename_never_controls_storage_path(client, tmp_path)</code></summary>

사용자가 전달한 파일명이 경로 조작에 사용되지 않고 서버가 생성한 안전한 UUID 파일명만 저장 경로로 사용하는지 확인

```py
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
```

- `../../outside` 같은 경로 문자를 업로드 이름으로 보내도 저장 위치를 벗어나지 않아야 함
- UUID 형태의 저장 파일명은 32자리 UUID와 `.png`를 합쳐 길이가 36인지 확인
- 외부 경로에 파일이 생성되지 않았는지도 검증

</details>

<details>
<summary><code>test_invalid_images_and_limit_are_rejected(client)</code></summary>

PNG가 아닌 업로드와 정수가 아닌 `limit` 파라미터가 올바르게 거절되는지 확인

```py
def test_invalid_images_and_limit_are_rejected(client):
    not_png = client.post(
        "/sketches",
        data={"image": (BytesIO(b"not a png"), "image.png")},
        content_type="multipart/form-data",
    )
    invalid_limit = client.get("/read?limit=not-a-number")

    assert not_png.status_code == 415
    assert invalid_limit.status_code == 400
```

- PNG 시그니처가 아닌 데이터는 `415 Unsupported Media Type`을 기대
- 숫자로 변환할 수 없는 `limit`은 `400 Bad Request`를 기대
- 정상 범위를 벗어난 숫자 `limit`도 별도 구현 검증 대상

</details>

<details>
<summary><code>test_invalid_sketch_json_is_rejected(client)</code></summary>

스케치 필드가 유효한 JSON이 아닐 때 저장이 거절되는지 확인

```py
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
```

- 서버는 저장 전에 `json.loads()`로 스케치 데이터를 검증
- 잘못된 JSON에는 `400`과 지정된 오류 응답을 반환해야 함
- 잘못된 스케치가 유효한 이미지와 함께 들어와도 메타데이터가 저장되면 안 됌

</details>

<details>
<summary><code>test_png_extension_is_not_duplicated_in_display_name(client)</code></summary>

사용자 표시 이름에 이미 `.png`가 포함되어 있어도 저장 목록의 이름에 `.png.png`가 중복되지 않는지 확인

```py
def test_png_extension_is_not_duplicated_in_display_name(client):
    client.post(
        "/sketches",
        data={"filename": "draft.png", "image": (BytesIO(PNG_BYTES), "draft.png")},
        content_type="multipart/form-data",
    )

    assert client.get("/read").get_json()[0]["filename"] == "draft.png"
```

- `/read`의 `filename`은 표시 이름이며 실제 UUID 저장 파일명과 별개
- 표시 이름에 확장자가 이미 있으면 서버가 중복을 제거

</details>

<details>
<summary><code>test_backfill_previews_without_mutating_files_or_database(tmp_path)</code></summary>

백필 미리보기 모드가 파일이나 SQLite DB를 변경하지 않고 대상 개수만 반환하는지 확인

```py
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
        assert connection.execute(
            "SELECT COUNT(*) FROM image_metadata"
        ).fetchone()[0] == 0
```

- 기본 호출은 미리보기 동작이므로 `apply=True`를 전달하지 않음
- 미등록 이미지가 1개 발견되는지 확인
- 원본 파일과 SQLite 행 수가 그대로인지 확인하여 실제 변경이 없음을 검증

</details>

<details>
<summary><code>test_backfill_registers_legacy_png_idempotently(tmp_path)</code></summary>

기존 폴더의 레거시 PNG가 SQLite 메타데이터로 등록되고, 같은 백필을 다시 실행해도 중복 등록되지 않는지 확인

```py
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
```

- 첫 실행은 누락된 PNG를 1개 등록하고 등록된 개수를 반환
- 두 번째 실행은 이미 등록되었으므로 새로 등록할 항목이 없어야 함
- 생성된 메타데이터는 기본값(`generated`, `Unknown`)과 UUID 파일명 형식을 갖는지도 확인

</details>

---

### Backend - 구) 이미지 저장·조회·수정·삭제 API (Firestore ex)

<details>
<summary> 과거 이미지 저장·조회·수정·삭제 API Code </summary>

> 현재 Flask·SQLite 구현은 [백엔드 안내 문서](pinger_backend/README.md)를 참고하세요. 아래 코드는 Firestore를 사용하던 과거 구현 예시이며 현재 실행 코드와 다릅니다.

```py
@app.route("/create", methods=["POST"])
def create():
    print(">>> /create 엔드포인트에 POST 요청 수신됨!")
    if not db:
        return jsonify({"error": "Firebase 초기화 실패"}), 500

    image = request.files.get("image")
    prompt = request.form.get("prompt")
    filename = request.form.get("filename")

    if not image or not prompt or not filename:
        return jsonify({"error": "Missing data"}), 400

    try:
        base_name = filename
        extension = ".png"
        full_name = base_name + extension
        image_path = os.path.join(UPLOAD_FOLDER, full_name)

        count = 1
        while os.path.exists(image_path):
            full_name = f"{base_name}_{count}{extension}"
            image_path = os.path.join(UPLOAD_FOLDER, full_name)
            count += 1

        # 이미지 저장
        image.save(image_path)

        image_url = f"images/{full_name}"

        doc_ref = db.collection("generated_images").document()
        doc_ref.set({
            "doc_id": doc_ref.id,
            "prompt": prompt,
            "filename": full_name,
            "image_url": image_url,
            "timestamp": datetime.now().isoformat()
        })

        return jsonify({
            "message": "Saved successfully",
            "doc_id": doc_ref.id,
            "image_url": image_url
        }), 201

    except Exception as e:
        print(f"Error in create function: {e}")
        return jsonify({"error": str(e)}), 500
## create
```

```py
@app.route("/read", methods=["GET"])
def read():
    print(">>> /read 엔드포인트에 GET 요청 수신됨!")

    if not db:
        return jsonify({"error": "Firebase is not initialized."}), 500

    try:
        limit = int(request.args.get("limit", 10))
        docs = db.collection("generated_images") \
                 .order_by("timestamp", direction=firestore.Query.DESCENDING) \
                 .limit(limit) \
                 .stream()

        base_url = request.host_url.rstrip('/')
        result = []

        for doc in docs:
            data = doc.to_dict()
            data["id"] = doc.id

            data["image_url"] = f"images/{data['filename']}"
            result.append(data)

        return jsonify(result), 200
    except Exception as e:
        print(f"Error in read function: {e}")
        return jsonify({"error": str(e)}), 500
## read
```

```py
@app.route("/delete/<doc_id>", methods=["DELETE"])
def delete(doc_id):
    print(f">>> /delete/{doc_id} DELETE 요청 수신됨!")

    if not db:
        return jsonify({"error": "Firebase is not initialized."}), 500

    try:
        doc_ref = db.collection("generated_images").document(doc_id)
        doc = doc_ref.get()

        if not doc.exists:
            return jsonify({"message": "No document found with that doc_id"}), 404

        data = doc.to_dict()
        filename = data.get("filename")
        image_path = os.path.join(UPLOAD_FOLDER, filename)

        # 이미지 삭제
        if os.path.exists(image_path):
            os.remove(image_path)
            print(f"로컬 파일 삭제됨: {image_path}")
        else:
            print(f"파일 없음: {image_path}")

        # Firestore 삭제
        doc_ref.delete()

        return jsonify({"message": "Document and image deleted successfully"}), 200
    except Exception as e:
        print(f"Error in delete function: {e}")
        return jsonify({"error": str(e)}), 500
## delete
```

```py
@app.route("/update/<doc_id>", methods=["PUT"])
def update(doc_id):
    print(f">>> /update/{doc_id} PUT 요청 수신됨!")
    if not db:
        return jsonify({"error": "Firebase is not initialized."}), 500

    try:
        doc_ref = db.collection("generated_images").document(doc_id)
        doc = doc_ref.get()

        if not doc.exists:
            return jsonify({"message": "No document found with that doc_id"}), 404

        data = doc.to_dict()

        new_filename = request.form.get("filename")
        if not new_filename:
            return jsonify({"error": "filename 필드가 필요합니다."}), 400

        # 기존 파일 경로
        old_filename = data["filename"]
        image_path_old = os.path.join(UPLOAD_FOLDER, old_filename)

        # 새 파일 경로
        new_filename_full = new_filename + ".png"
        image_path_new = os.path.join(UPLOAD_FOLDER, new_filename_full)

        # 로컬 파일 이름 변경
        if os.path.exists(image_path_old):
            os.rename(image_path_old, image_path_new)
            print(f"파일명 변경 완료: {old_filename} -> {new_filename_full}")
        else:
            print(f"기존 이미지 없음: {image_path_old}")
            return jsonify({"error": "로컬 이미지 파일이 존재하지 않습니다."}), 404

        # Firestore 필드 업데이트
        doc_ref.update({
            "filename": new_filename_full,
            "image_url": f"images/{new_filename_full}"
        })

        return jsonify({"message": "Filename updated successfully"}), 200

    except Exception as e:
        print(f"Error in update function: {e}")
        return jsonify({"error": str(e)}), 500
## update
```

</details>


<details>
<summary> 과거 데이터 유지보수 Code </summary>

firebase(NoSQL) DB 수정, 데이터 정리, 백업 등 코드

- [fix_add_doc_id.py](https://github.com/BOLTB0X/Pinger/blob/main/pinger_backend/firebase/fix_add_doc_id.py)

- [fix_image_urls.py](https://github.com/BOLTB0X/Pinger/blob/main/pinger_backend/firebase/fix_image_urls.py)

- [remove_images_to_firebase.py](https://github.com/BOLTB0X/Pinger/blob/main/pinger_backend/firebase/remove_images_to_firebase.py)

- [sync_images_to_firestore.py](https://github.com/BOLTB0X/Pinger/blob/main/pinger_backend/firebase/sync_images_to_firestore.py)

</details>


## 참고 자료

- [Hugging face](https://huggingface.co/)

    - [control_v11p_sd15_lineart](https://huggingface.co/lllyasviel/control_v11p_sd15_lineart)

    - [Stable Diffusion v1-5 ](https://huggingface.co/lllyasviel/sd-controlnet-scribble)

    - [ControlNet](https://huggingface.co/lllyasviel/ControlNet?source=post_page-----5f67979ea9a---------------------------------------)

    - [Interrogator](https://huggingface.co/spaces/pharmapsychotic/CLIP-Interrogator)

    - [AutoPipelineForImage2Image](https://huggingface.co/docs/diffusers/main/using-diffusers/img2img)

- [블로그 참조 - Hugging Face 회원가입, 토큰 발급, APIKEY 발급 방법, 개발 환경 설정](https://hunseop2772.tistory.com/372)

- [flutter dev - RenderRepaintBoundary](https://api.flutter.dev/flutter/rendering/RenderRepaintBoundary-class.html)

- [flutter dev - toImage](https://api.flutter.dev/flutter/rendering/RenderRepaintBoundary/toImage.html)

- [블로그 참고 - 뇌님 참고(HandshakeException: Handshake error in client (OS Error: CERTIFICATE_VERIFY_FAILED))](https://brain-nim.tistory.com/138)

- [Stackoverflow - Flutter HTTPS Handshake error in client (OS Error: CERTIFICATE_VERIFY_FAILED: ok(handshake.cc:363))](https://stackoverflow.com/questions/54928080/flutter-https-handshake-error-in-client-os-error-certificate-verify-failed-ok)

- [블로그 참고 - .env 파일 적용](https://velog.io/@marksen/Flutter-.env-%ED%8C%8C%EC%9D%BC-%EC%A0%81%EC%9A%A9)

- [블로그 참조 - tkayyoo(위젯으로 이미지 찍어내기)](https://tkayyoo.tistory.com/85)

- [블로그 참조 - Studying ITs(리눅스에서 파이썬 개발환경 구축)](https://authentic-information.tistory.com/35)

- [블로그 참조 - 고은별의 기술 공유 연구소(Flutter - 내가 만든 앱, 내 휴대폰으로 디버깅 하기)](https://luvris2.tistory.com/715#google_vignette)

- [블로그 참조 - 까사파파(FloatingActionButton 여러개 사용시 에러및 오류 해결 하는 법)](https://casapapa.tistory.com/40)

- [블로그 참조 - 영로그(클린 아키텍처 쉽게 이해하기)](https://heui-yong.github.io/flutter/post-flutter-clean-architecture/)

- [Flutter pub - painter](https://pub.dev/packages/painter)

- [블로그 참고 - 마느아의 전산 공부 블로그(AppBar 총정리(flutter))](https://learncom1234.tistory.com/17)

- [오픈 소스 - 플라스크 REST API 튜토리얼](https://colab.research.google.com/github/PyTorchKorea/tutorials-kr/blob/master/docs/_downloads/786469bd4d28fe2528b92a6d12fb189e/flask_rest_api_tutorial.ipynb)

- [블로그 참고 - dev-nam(키보드가 열렸는지 닫혔는지 확인하는 방법)](https://dev-nam.tistory.com/30)

- [블로그 참고 - 참깨빵위에참깨빵_(BottomSheet 사용법)](https://onlyfor-me-blog.tistory.com/1088)

- [Medium - Flutter Community(Build a Custom Bottom Navigation Bar in Flutter with Animated Icons from Rive)](https://medium.com/flutter-community/build-a-custom-bottom-navigation-bar-in-flutter-with-animated-icons-from-rive-13651bc80629)

- [블로그 참고 - day0404(Flutter Animation 만들기 (with Provider))](https://day0404.tistory.com/51)

