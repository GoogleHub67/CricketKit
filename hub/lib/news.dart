import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:xml/xml.dart';

class CricketArticle {
  const CricketArticle({required this.title, required this.url, this.summary = '', this.publishedAt = '', this.imageUrl});
  final String title, url, summary, publishedAt;
  final String? imageUrl;
}

class CricketNewsApi {
  static const feedUrl = 'https://www.espncricinfo.com/rss/content/story/feeds/0.xml';

  static Future<List<CricketArticle>> fetch() async {
    final response = await http.get(Uri.parse(feedUrl), headers: {'Accept': 'application/rss+xml, application/xml, text/xml'}).timeout(const Duration(seconds: 18));
    if (response.statusCode != 200) throw Exception('ESPNcricinfo news returned HTTP ${response.statusCode}.');
    return parseFeed(response.body);
  }

  static List<CricketArticle> parseFeed(String source) {
    final document = XmlDocument.parse(source);
    final items = document.findAllElements('item');
    return items.map((item) {
      String value(String name) => item.getElement(name)?.innerText.trim() ?? '';
      final enclosure = item.getElement('enclosure')?.getAttribute('url');
      final mediaItems = item.findElements('media:content');
      final media = mediaItems.isEmpty ? null : mediaItems.first.getAttribute('url');
      final link = value('link');
      return CricketArticle(
        title: value('title'),
        url: link,
        summary: value('description').replaceAll(RegExp(r'<[^>]*>'), '').trim(),
        publishedAt: value('pubDate'),
        imageUrl: enclosure ?? media,
      );
    }).where((article) => article.title.isNotEmpty && article.url.startsWith('http')).toList();
  }
}

class EditorialNewsSection extends StatelessWidget {
  const EditorialNewsSection({super.key, required this.articles, required this.loading, required this.error, required this.onRetry, required this.onOpen});
  final List<CricketArticle> articles;
  final bool loading;
  final String? error;
  final VoidCallback onRetry;
  final ValueChanged<String> onOpen;

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Row(children: [
      const Expanded(child: Text('EDITORIAL NEWS', style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 1.2))),
      IconButton(onPressed: loading ? null : onRetry, icon: const Icon(Icons.refresh, size: 19)),
    ]),
    const Text('Headlines and summaries from ESPNcricinfo. Full articles open at the publisher.', style: TextStyle(color: Colors.white54, fontSize: 12)),
    const SizedBox(height: 10),
    if (loading && articles.isEmpty) const Center(child: Padding(padding: EdgeInsets.all(18), child: CircularProgressIndicator())),
    if (error != null && articles.isEmpty) Card(child: ListTile(title: const Text('News could not be loaded'), subtitle: Text(error!), trailing: IconButton(onPressed: onRetry, icon: const Icon(Icons.refresh)))),
    if (!loading && articles.isEmpty && error == null) const Text('No articles are available right now.', style: TextStyle(color: Colors.white54)),
    ...articles.map((article) => Card(
      margin: const EdgeInsets.only(bottom: 9),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () => onOpen(article.url),
        child: Padding(padding: const EdgeInsets.all(14), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(article.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
          if (article.summary.isNotEmpty) ...[const SizedBox(height: 7), Text(article.summary, maxLines: 3, overflow: TextOverflow.ellipsis, style: const TextStyle(color: Colors.white70, fontSize: 12))],
          if (article.publishedAt.isNotEmpty) ...[const SizedBox(height: 8), Text(article.publishedAt, style: const TextStyle(color: Colors.white38, fontSize: 10))],
          const SizedBox(height: 5),
          const Row(children: [Text('READ ON ESPNCRICINFO', style: TextStyle(color: Color(0xFF65D6A0), fontSize: 9, fontWeight: FontWeight.bold, letterSpacing: 1)), Spacer(), Icon(Icons.open_in_new, size: 13, color: Color(0xFF65D6A0))]),
        ])),
      ),
    )),
  ]);
}
