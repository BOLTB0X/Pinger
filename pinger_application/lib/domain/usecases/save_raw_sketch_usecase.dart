import 'dart:typed_data';

import '../repositories/image_repository.dart';
import '../models/sketch.dart';

class SaveRawSketchUseCase {
  final ImageRepository repository;

  SaveRawSketchUseCase({required this.repository});

  Future<String?> call(Uint8List image, String filename, List<Sketch> sketches) {
    return repository.saveRawSketch(image, filename, sketches);
  }
}
