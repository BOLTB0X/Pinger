import 'package:material_ui/material_ui.dart';
import '../models/sketch.dart';
import '../models/path_history.dart';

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
    notifyListeners();
  } // clear

  void loadSketches(List<Sketch> sketches) {
    _history.clear();
    _currentSketch = null;
    for (final sketch in sketches) {
      _history.add(sketch);
    }
    notifyListeners();
  } // loadSketches

  void undo() {
    _history.undo();
    notifyListeners();
  } // undo

  void redo() {
    _history.redo();
    notifyListeners();
  } // undo
} // DrawingManager
