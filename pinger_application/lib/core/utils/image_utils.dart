import 'dart:ui' as ui;
import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/rendering.dart';
import 'package:flutter/widgets.dart';

class ImageUtils {
  static Future<Uint8List> extractAsPng(GlobalKey key) async {
    final boundary =
        key.currentContext!.findRenderObject() as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 3.0);
    final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
    if (byteData == null) {
      throw StateError('Could not encode the drawing as PNG.');
    }
    return byteData.buffer.asUint8List();
  }

  static Future<String> extractAsBase64(GlobalKey key) async {
    return base64Encode(await extractAsPng(key));
  } // extractAsBase64
} // ImageUtils
