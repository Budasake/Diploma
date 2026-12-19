import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:ai_tuslah/core/api.dart';
import 'package:ai_tuslah/state/session.dart';

const _student = {'id': 1, 'email': 'a@b.mn', 'full_name': 'Бат Болд', 'role': 'student'};

void main() {
  test('an expired login (401) logs the user out', () async {
    final api = Api(
      client: MockClient((request) async {
        if (request.url.path.endsWith('/auth/login')) {
          return http.Response(jsonEncode(_student), 200, headers: {'content-type': 'application/json; charset=utf-8'});
        }
        return http.Response(jsonEncode({'detail': 'not_authenticated'}), 401);
      }),
    );
    final session = Session(api);
    await session.login('a@b.mn', 'secret123');
    expect(session.loggedIn, isTrue);

    var notified = 0;
    session.addListener(() => notified++);
    await expectLater(api.get('/courses'), throwsA(isA<ApiException>()));
    expect(session.loggedIn, isFalse);
    expect(notified, 1);
  });

  test('a wrong password does not notify listeners', () async {
    final api = Api(client: MockClient((_) async => http.Response(jsonEncode({'detail': 'invalid_credentials'}), 401)));
    final session = Session(api);
    var notified = 0;
    session.addListener(() => notified++);
    await expectLater(session.login('a@b.mn', 'wrong'), throwsA(isA<ApiException>()));
    expect(notified, 0);
  });
}
