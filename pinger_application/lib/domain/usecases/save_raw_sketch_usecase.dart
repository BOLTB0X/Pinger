import 'dart:typed_data';

import '../repositories/image_repository.dart';

class SaveRawSketchUseCase {
  final ImageRepository repository;

  SaveRawSketchUseCase({required this.repository});

  Future<String?> call(Uint8List image, String filename) {
    return repository.saveRawSketch(image, filename);
  }
}
