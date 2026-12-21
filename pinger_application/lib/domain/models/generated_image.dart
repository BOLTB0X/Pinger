import '../../data/models/generated_image_dto.dart';

class GeneratedImage {
  final String docId;
  final String prompt;
  final String filename;
  final String imageUrl;
  final DateTime timestamp;
  final String imageType;
  final String? sketchJson;

  GeneratedImage({
    required this.docId,
    required this.prompt,
    required this.filename,
    required this.imageUrl,
    required this.timestamp,
    this.imageType = 'generated',
    this.sketchJson,
  }); // init

  factory GeneratedImage.fromJson(Map<String, dynamic> json) {
    return GeneratedImage(
      docId: json['doc_id'],
      prompt: json['prompt'],
      filename: json['filename'],
      imageUrl: json['image_url'],
      timestamp: DateTime.parse(json['timestamp']),
      imageType: json['image_type'] ?? 'generated',
      sketchJson: json['sketch'],
    );
  } // fromJson

  GeneratedImageDTO toDTO() {
    return GeneratedImageDTO(
      docId: docId,
      prompt: prompt,
      filename: filename,
      imageUrl: imageUrl,
      timestamp: timestamp,
      imageType: imageType,
      sketchJson: sketchJson,
    );
  } // toDTO
} // GeneratedImage
