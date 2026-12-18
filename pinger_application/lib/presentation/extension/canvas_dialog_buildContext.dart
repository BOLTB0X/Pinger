import 'dart:typed_data';
import 'package:material_ui/material_ui.dart';
import '../widget/state_dialog.dart';
import '../widget/generated_image_bottomsheet.dart';
import '../widget/loading_dialog.dart';

extension CanvasDialogBuildContext on BuildContext {
  Future<String?> showSketchActionDialog() {
    return showDialog<String>(
      context: this,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: Colors.white,
        title: const Text('Save drawing'),
        content: const Text(
          'Choose AI image generation or save the original sketch.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, 'raw'),
            child: const Text('Save original sketch'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, 'generate'),
            child: const Text('Generate AI image'),
          ),
        ],
      ),
    );
  }

  Future<String?> showRawSketchNameDialog({required String initialName}) async {
    final controller = TextEditingController(text: initialName);
    final filename = await showDialog<String>(
      context: this,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: Colors.white,
        title: const Text('Save original sketch'),
        content: TextField(
          controller: controller,
          autofocus: true,
          decoration: const InputDecoration(
            labelText: 'File name',
            suffixText: '.png',
          ),
          onSubmitted: (value) {
            if (value.trim().isNotEmpty) {
              Navigator.pop(dialogContext, value.trim());
            }
          },
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () {
              final name = controller.text.trim();
              if (name.isNotEmpty) Navigator.pop(dialogContext, name);
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
    controller.dispose();
    return filename;
  }

  void showStateDialog(String title, String content, VoidCallback onConfirm) {
    showDialog(
      context: this,
      builder: (_) =>
          StateDialog(title: title, content: content, onConfirm: onConfirm),
    );
  } // showErrorDialog

  void showLoadingDialog(String content) {
    showDialog(
      context: this,
      barrierDismissible: false,
      builder: (_) => LoadingDialog(content: content),
    );
  } // showLoadingDialog

  void showGeneratedImageBottomSheet(
    Uint8List imageBytes,
    VoidCallback onClose,
  ) {
    showModalBottomSheet(
      context: this,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (_) =>
          GeneratedImageBottomSheet(imageBytes: imageBytes, onClose: onClose),
    );
  } // showGeneratedImageBottomSheet

  Future<bool?> showConfirmDialog({
    required String title,
    required String content,
    String cancelText = "Cancel",
    required String confirmText,
  }) {
    return showDialog<bool>(
      context: this,
      builder: (_) => AlertDialog(
        backgroundColor: Colors.white,
        title: Text(title, style: TextStyle(color: Colors.blue)),
        content: Text(content),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(this, false),
            child: Text(cancelText, style: TextStyle(color: Colors.blueGrey)),
          ),
          TextButton(
            onPressed: () => Navigator.pop(this, true),
            child: Text(confirmText, style: TextStyle(color: Colors.blue)),
          ),
        ],
      ),
    );
  } // showConfirmDialog
} // CanvasDialogBuildContext
