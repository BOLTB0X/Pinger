import '../entities/generative_image.dart';
import '../models/generated_image.dart';
import '../models/sketch.dart';
import 'dart:typed_data';

abstract class ImageRepository {
  Future<GenerativeImage?> generateFromSketch(
    String base64Sketch,
    String prompt,
  ); // generateFromSketch

  Future<String?> saveGeneratedImage(
    Uint8List image,
    String prompt,
    String filename,
    List<Sketch> sketches,
  ); // saveGeneratedImage

  Future<String?> saveRawSketch(
    Uint8List image,
    String filename,
    List<Sketch> sketches,
  );

  Future<List<GeneratedImage>> fetchGeneratedImageList({
    int limit = 10,
  }); // fetchGeneratedImageList

  Future<bool> deleteImage(String docId);

  Future<bool> updateImageTitle(
    String docId,
    String newFileName,
  ); // updateImageTitle
} // ImageRepository
