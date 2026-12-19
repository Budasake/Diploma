// Picks the right HTTP client for the platform:
// - web: the browser keeps the login cookie (fetch with credentials, streams SSE)
// - Android / iOS: a small client that stores the cookie itself
export 'http_client_io.dart' if (dart.library.js_interop) 'http_client_web.dart';
