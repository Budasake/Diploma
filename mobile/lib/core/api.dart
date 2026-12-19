import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'errors.dart';
import 'http_client.dart';

/// Server address. Change it without editing code:
///   flutter run --dart-define=API_URL=http://192.168.1.10:8000
const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://localhost:8000');

/// An error from the server, e.g. 401 `invalid_credentials`.
class ApiException implements Exception {
  ApiException(this.status, this.code);

  final int status;
  final String code;

  /// Mongolian text to show the user.
  String get message => errorText(code);

  @override
  String toString() => 'ApiException($status, $code)';
}

/// One Server-Sent Event of the AI chat stream (`meta`, `route`, `delta`, `done`).
class SseEvent {
  SseEvent(this.event, this.data);

  final String event;
  final Map<String, dynamic> data;
}

/// Talks to the FastAPI backend (which reads and writes the PostgreSQL database).
class Api {
  Api({http.Client? client}) : _client = client ?? createClient();

  final http.Client _client;

  /// Called on every 401, e.g. when the login cookie has expired.
  void Function()? onUnauthorized;

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$apiUrl/api$path').replace(queryParameters: query);

  Future<dynamic> get(String path, {Map<String, String>? query}) async =>
      _decode(await _send(() => _client.get(_uri(path, query))));

  Future<dynamic> post(String path, [Object? body]) async => _decode(await _send(
        () => _client.post(
          _uri(path),
          headers: {'content-type': 'application/json'},
          body: body == null ? null : jsonEncode(body),
        ),
      ));

  /// Sends a file as `multipart/form-data` (field name `file`).
  Future<dynamic> upload(String path, {required Uint8List bytes, required String filename}) async {
    final request = http.MultipartRequest('POST', _uri(path))
      ..files.add(http.MultipartFile.fromBytes('file', bytes, filename: filename));
    return _decode(await _send(() async => http.Response.fromStream(await _client.send(request))));
  }

  /// Raw bytes, e.g. a PDF to show in the viewer.
  Future<Uint8List> bytes(String path) async {
    final response = await _send(() => _client.get(_uri(path)));
    if (response.statusCode >= 400) _decode(response);
    return response.bodyBytes;
  }

  /// POST that answers with a stream of events (the AI chat).
  Stream<SseEvent> stream(String path, Object body) async* {
    final request = http.Request('POST', _uri(path))
      ..headers['content-type'] = 'application/json'
      ..headers['accept'] = 'text/event-stream'
      ..body = jsonEncode(body);
    final http.StreamedResponse response;
    try {
      response = await _client.send(request);
    } catch (_) {
      throw ApiException(0, 'network');
    }
    if (response.statusCode >= 400) {
      _decode(await http.Response.fromStream(response));
    }
    String? event;
    final data = StringBuffer();
    final lines = response.stream.transform(utf8.decoder).transform(const LineSplitter());
    await for (final line in lines) {
      if (line.isEmpty) {
        // A blank line ends one event.
        if (event != null && data.isNotEmpty) {
          yield SseEvent(event, jsonDecode(data.toString()) as Map<String, dynamic>);
        }
        event = null;
        data.clear();
      } else if (line.startsWith(':')) {
        // Heartbeat comment ("still thinking") — ignore.
      } else if (line.startsWith('event:')) {
        event = line.substring(6).trim();
      } else if (line.startsWith('data:')) {
        data.write(line.substring(5).trim());
      }
    }
  }

  Future<http.Response> _send(Future<http.Response> Function() call) async {
    try {
      return await call();
    } catch (_) {
      throw ApiException(0, 'network');
    }
  }

  dynamic _decode(http.Response response) {
    final text = utf8.decode(response.bodyBytes);
    final body = text.isEmpty ? null : jsonDecode(text);
    if (response.statusCode >= 400) {
      var code = 'error';
      if (body is Map && body['detail'] is String) code = body['detail'] as String;
      if (response.statusCode == 401) {
        if (code == 'error') code = 'not_authenticated';
        onUnauthorized?.call();
      }
      throw ApiException(response.statusCode, code);
    }
    return body;
  }
}
