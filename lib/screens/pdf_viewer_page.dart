import 'package:flutter/material.dart';
import 'package:syncfusion_flutter_pdfviewer/pdfviewer.dart';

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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Brochure EMSI - Page ${widget.pageNumber}'),
      ),
      body: SfPdfViewer.asset(
        widget.pdfPath,
        controller: _controller,
        onDocumentLoaded: (details) {
          final page = widget.pageNumber;

          if (page >= 1 && page <= details.document.pages.count) {
            _controller.jumpToPage(page);
          }
        },
      ),
    );
  }
}
