import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'dart:convert';
import 'dart:typed_data';
import 'dart:core';
import '../models/generated_image_dto.dart';
import '../models/sketch_dto.dart';

class RemoteApiService {
  final String colabURL;
  final String flaskURL;

  RemoteApiService({required this.colabURL, required this.flaskURL});

  Uri _colabURL(String path) => Uri.parse('$colabURL$path');
  Uri _flaskURL(String path) => Uri.parse('$flaskURL$path');

  Future<Uint8List?> postGenerateImage(
    String base64Sketch,
    String prompt,
  ) async {
    try {
      final apiUrl = _colabURL("/generate");

      final response = await http.post(
        apiUrl,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'image': base64Sketch, 'prompt': prompt}),
      );

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body);
        final base64Result = decoded['image'];
        if (base64Result == null) throw Exception("Response 'image' is null");
        return base64Decode(base64Result);
      } else {
        print('요청 실패: ${response.statusCode}, ${response.body}');
        return null;
      } // if - else
    } catch (e) {
      print("예외 발생: $e");
      return null;
    } // try - catch
  } // postImage

  Future<String?> postSaveImage({
    required Uint8List imageBytes,
    required String prompt,
    required String filename,
    required List<SketchDTO> sketches,
  }) async {
    try {
      final url = _flaskURL("/create");

      final request = http.MultipartRequest('POST', url)
        ..fields['prompt'] = prompt
        ..fields['filename'] = filename
        ..fields['sketch'] = jsonEncode(
          sketches.map((e) => e.toJson()).toList(),
        )
        ..files.add(
          http.MultipartFile.fromBytes(
            'image',
            imageBytes,
            filename: '$filename.png',
            contentType: MediaType('image', 'png'),
          ),
        ); // request

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 201) {
        final decoded = jsonDecode(response.body);
        return decoded["doc_id"];
      } else {
        print('저장 실패: ${response.statusCode} / ${response.body}');
        return null;
      } // if - else
    } catch (e) {
      print("예외 발생: $e");
      return null;
    } // try - catch
  } // postSaveImage

  Future<String?> postSaveRawSketch({
    required Uint8List imageBytes,
    required String filename,
    required List<SketchDTO> sketches,
  }) async {
    try {
      final request = http.MultipartRequest('POST', _flaskURL('/sketches'))
        ..fields['filename'] = filename
        ..fields['sketch'] = jsonEncode(
          sketches.map((e) => e.toJson()).toList(),
        )
        ..files.add(
          http.MultipartFile.fromBytes(
            'image',
            imageBytes,
            filename: 'sketch.png',
            contentType: MediaType('image', 'png'),
          ),
        );

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);
      if (response.statusCode == 201) {
        return jsonDecode(response.body)['doc_id'] as String;
      }
      print('손그림 저장 실패: ${response.statusCode} / ${response.body}');
      return null;
    } catch (e) {
      print('손그림 저장 요청 예외: $e');
      return null;
    }
  }

  Future<List<GeneratedImageDTO>> getGeneratedImageList({
    int limit = 10,
  }) async {
    try {
      final url = _flaskURL("/read?limit=$limit");
      final response = await http.get(url);

      if (response.statusCode == 200) {
        final List<dynamic> decoded = jsonDecode(response.body);
        return decoded.map((e) => GeneratedImageDTO.fromJson(e)).toList();
      } else {
        print("불러오기 실패: ${response.statusCode}, ${response.body}");
        return [];
      } // if - else
    } catch (e) {
      print("예외 발생: $e");
      return [];
    } // try - catch
  } // getGeneratedImageList

  Future<bool> deleteImage(String docId) async {
    try {
      final response = await http.delete(Uri.parse('$flaskURL/delete/$docId'));

      if (response.statusCode == 200) {
        return true;
      } else {
        print(
          'Failed to delete image: ${response.statusCode} ${response.body}',
        );
        return false;
      }
    } catch (e, stack) {
      print('Exception during deleteImage: $e\n$stack');
      return false;
    } // try - catch
  } // deleteImage

  Future<bool> updateImageTitle({
    required String docId,
    required String newFileName,
  }) async {
    try {
      final url = _flaskURL('/update/$docId');
      final response = await http.put(url, body: {'filename': newFileName});

      if (response.statusCode == 200) {
        return true;
      } else {
        print("수정 실패: ${response.statusCode}, ${response.body}");
        return false;
      }
    } catch (e, stack) {
      print('Exception during updateImageTitle: $e\n$stack');
      return false;
    }
  } // updateImageTitle
} // RemoteApiService
