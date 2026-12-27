import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:syncfusion_flutter_pdfviewer/pdfviewer.dart';
import 'dart:typed_data';

class PdfViewerPage extends StatefulWidget {
  final String pdfPath;
  final int pageNumber;

  const PdfViewerPage({
    super.key,
    required this.pdfPath,
    required this.pageNumber,
  });

  @override
  State<PdfViewerPage> createState() => _PdfViewerPageState();
}

class _PdfViewerPageState extends State<PdfViewerPage> {
  final PdfViewerController _controller = PdfViewerController();

  bool _loading = true;
  String? _error;
  // List<int>? _pdfBytes;
  Uint8List? _pdfBytes;

  @override
  void initState() {
    super.initState();
    loadPdf();
  }

  Future<void> loadPdf() async {
    try {
      final response = await http.get(Uri.parse(widget.pdfPath));

      debugPrint('HTTP Status: ${response.statusCode}');
      debugPrint('Content-Type: ${response.headers['content-type']}');
      debugPrint('PDF size: ${response.bodyBytes.length}');

      if (response.statusCode != 200) {
        throw Exception('HTTP ${response.statusCode}');
      }

      final bytes = response.bodyBytes;

      if (bytes.length < 5 ||
          String.fromCharCodes(bytes.take(5)) != '%PDF-') {
        throw Exception('La réponse reçue n est pas un PDF valide.');
      }

      if (!mounted) return;

      setState(() {
        // _pdfBytes = bytes;
        _pdfBytes = Uint8List.fromList(bytes);
        _loading = false;
      });
    } catch (e) {
      debugPrint('Erreur chargement PDF: $e');

      if (!mounted) return;

      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Brochure EMSI - Page ${widget.pageNumber}'),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!))
              // :
              :SfPdfViewer.memory(
            _pdfBytes!,
            initialPageNumber: widget.pageNumber,
            onDocumentLoadFailed: (details) {
              debugPrint('Erreur: ${details.description}');
            },
          )
    );
  }
}
