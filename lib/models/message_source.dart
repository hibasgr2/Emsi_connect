class MessageSource {
  final String source;
  final int pageNumber;
  final double similarity;

  const MessageSource({
    required this.source,
    required this.pageNumber,
    required this.similarity,
  });

  factory MessageSource.fromJson(Map<String, dynamic> json) {
    return MessageSource(
      source: json['source'] as String,
      pageNumber: (json['page_number'] as num).toInt(),
      similarity: (json['similarity'] as num).toDouble(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'source': source,
      'page_number': pageNumber,
      'similarity': similarity,
    };
  }
}
