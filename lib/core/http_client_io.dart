import 'package:http/http.dart' as http;

/// Android / iOS: remember the `access_token` cookie the server sets at login
/// and send it with every request (the browser does this by itself on web).
http.Client createClient() => _CookieClient(http.Client());

class _CookieClient extends http.BaseClient {
  _CookieClient(this._inner);

  final http.Client _inner;
  String? _cookie;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final cookie = _cookie;
    if (cookie != null) request.headers['cookie'] = cookie;
    final response = await _inner.send(request);
    final setCookie = response.headers['set-cookie'];
    if (setCookie != null && setCookie.startsWith('access_token=')) {
      final pair = setCookie.split(';').first;
      final value = pair.substring('access_token='.length).replaceAll('"', '');
      _cookie = value.isEmpty ? null : pair; // empty value = logged out
    }
    return response;
  }

  @override
  void close() => _inner.close();
}
