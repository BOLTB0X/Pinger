import '../../domain/models/generated_image.dart';

class GeneratedImageDTO {
  final String docId;
  final String prompt;
  final String filename;
  final String imageUrl;
  final DateTime timestamp;
  final String imageType;
  final String? sketchJson;

  GeneratedImageDTO({
    required this.docId,
    required this.prompt,
    required this.filename,
    required this.imageUrl,
    required this.timestamp,
    this.imageType = 'generated',
    this.sketchJson,
  }); // init

  factory GeneratedImageDTO.fromJson(Map<String, dynamic> json) {
    return GeneratedImageDTO(
      docId: json['doc_id'],
      prompt: json['prompt'],
      filename: json['filename'],
      imageUrl: json['image_url'],
      timestamp: DateTime.parse(json['timestamp']),
      imageType: json['image_type'] ?? 'generated',
      sketchJson: json['sketch'],
    );
  } // fromJson

  Map<String, dynamic> toJson() {
    return {
      'doc_id': docId,
      'prompt': prompt,
      'filename': filename,
      'image_url': imageUrl,
      'timestamp': timestamp.toIso8601String(),
      'image_type': imageType,
      'sketch': sketchJson,
    };
  } // toJson

  GeneratedImage toDomain() {
    return GeneratedImage(
      docId: docId,
      prompt: prompt,
      filename: filename,
      imageUrl: imageUrl,
      timestamp: timestamp,
      imageType: imageType,
      sketchJson: sketchJson,
    );
  } // toDomain
} // GeneratedImageDTO
