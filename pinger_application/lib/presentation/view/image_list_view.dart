import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'dart:convert';
import '../../domain/models/generated_image.dart';
import '../../domain/entities/drawing_manager.dart';
import '../../data/models/sketch_dto.dart';
import '../viewmodel/image_list_viewmodel.dart';
import '../extension/canvas_dialog_buildContext.dart';

class ImageListView extends StatefulWidget {
  const ImageListView({super.key});

  @override
  State<ImageListView> createState() => _ImageListViewState();
} // ImageListView

class _ImageListViewState extends State<ImageListView> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) context.read<ImageListViewModel>().loadImages();
    });
  }

  @override
  Widget build(BuildContext context) {
    final viewModel = context.watch<ImageListViewModel>();

    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        title: const Text("Saved Images"),
        backgroundColor: Colors.blue,
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: viewModel.loadImages,
          ),
        ],
      ),
      body: viewModel.isLoading
          ? const Center(child: CircularProgressIndicator(color: Colors.blue))
          : viewModel.images.isEmpty
          ? const Center(
              child: Text(
                "No images found",
                style: TextStyle(color: Colors.black),
              ),
            )
          : RefreshIndicator(
              color: Colors.blue,
              onRefresh: viewModel.loadImages,
              child: ListView.builder(
                itemCount: viewModel.images.length,
                itemBuilder: (context, index) {
                  final image = viewModel.images[index];
                  final isEditing = viewModel.editingDocId == image.docId;
                  return isEditing
                      ? _buildEditingTile(context, viewModel, image)
                      : _buildImageTile(context, viewModel, image);
                },
              ),
            ),
    );
  } // build

  Widget _buildImageTile(
    BuildContext context,
    ImageListViewModel viewModel,
    GeneratedImage image,
  ) {
    return ListTile(
      leading: CachedNetworkImage(
        imageUrl: '${viewModel.url}/${image.imageUrl}',
        placeholder: (context, url) =>
            const CircularProgressIndicator(color: Colors.blue, strokeWidth: 2),
        errorWidget: (context, url, error) {
          CachedNetworkImage.evictFromCache(url);
          return const Icon(Icons.error);
        },
        width: 48,
        height: 48,
        fit: BoxFit.cover,
      ),
      title: Text(image.filename),
      subtitle: Text(image.imageType == 'raw' ? 'Raw sketch' : image.prompt),
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          IconButton(
            icon: const Icon(Icons.upload_file, color: Colors.green),
            tooltip: '캔버스로 불러오기',
            onPressed: () => _loadSketchOnCanvas(context, image),
          ),
          IconButton(
            icon: const Icon(Icons.edit, color: Colors.orange),
            tooltip: '이름 수정',
            onPressed: () => viewModel.startEditing(image),
          ),
          IconButton(
            icon: const Icon(Icons.delete, color: Colors.blue),
            tooltip: '삭제',
            onPressed: () => _confirmDelete(context, viewModel, image),
          ),
        ],
      ),
    );
  } // _buildImageTile

  Widget _buildEditingTile(
    BuildContext context,
    ImageListViewModel viewModel,
    GeneratedImage image,
  ) {
    return ListTile(
      leading: CachedNetworkImage(
        imageUrl: '${viewModel.url}/${image.imageUrl}',
        width: 48,
        height: 48,
        fit: BoxFit.cover,
      ),
      title: Row(
        children: [
          Expanded(
            child: TextField(
              controller: viewModel.editingController,
              autofocus: true,
              decoration: const InputDecoration(
                border: InputBorder.none,
                isDense: true,
              ),
              onSubmitted: (_) => viewModel.saveFileName(image),
            ),
          ),
          const Text('.png'),
        ],
      ),
      trailing: IconButton(
        icon: const Icon(Icons.check, color: Colors.blue),
        onPressed: () => viewModel.saveFileName(image),
      ),
    );
  } // _buildEditingTile

  void _loadSketchOnCanvas(BuildContext context, GeneratedImage image) {
    if (image.sketchJson == null || image.sketchJson!.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('캔버스에 불러올 스케치 정보가 없습니다.')),
      );
      return;
    }

    try {
      final decoded = jsonDecode(image.sketchJson!) as List<dynamic>;
      final sketches = decoded.map((item) {
        final json = Map<String, dynamic>.from(item as Map);
        return SketchDTO.fromJson(json).toDomain();
      }).toList();
      context.read<DrawingManager>().loadSketches(sketches);
      Navigator.pop(context);
    } catch (_) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('스케치 정보를 불러오지 못했습니다.')),
      );
    }
  }

  Future<void> _confirmDelete(
    BuildContext context,
    ImageListViewModel viewModel,
    GeneratedImage image,
  ) async {
    final confirm = await context.showConfirmDialog(
      title: 'Confirm deletion',
      content: 'Are you sure you want to delete "${image.filename}"?',
      confirmText: "Delete",
    );

    if (!mounted) return;

    if (confirm == true) {
      final success = await viewModel.deleteImage(image.docId);
      if (!mounted) return;
      if (success) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(const SnackBar(content: Text('Deleted successfully')));
      } else {
        context.showStateDialog(
          "Delete failed",
          "Failed to delete the image. Please try again later.",
          () => Navigator.pop(context),
        );
      }
    } // if
  } // _confirmDelete
} // _ImageListViewState
