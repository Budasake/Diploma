import 'package:fetch_client/fetch_client.dart';
import 'package:http/http.dart' as http;

/// Web: use the browser's fetch so the login cookie is sent (credentials: include)
/// and the AI answer arrives piece by piece (streaming).
http.Client createClient() =>
    FetchClient(mode: RequestMode.cors, credentials: RequestCredentials.cors);
