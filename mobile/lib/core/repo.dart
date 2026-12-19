import 'package:flutter/widgets.dart';
import 'package:provider/provider.dart';

import '../models/models.dart';
import '../state/session.dart';
import 'api.dart';

/// Ready-made API calls that return model objects.
extension Repo on Api {
  Future<List<Course>> courses() async =>
      (await get('/courses') as List).map((j) => Course.fromJson(j as Map<String, dynamic>)).toList();

  Future<Course> course(int id) async => Course.fromJson(await get('/courses/$id') as Map<String, dynamic>);

  Future<Course> joinCourse(String code) async =>
      Course.fromJson(await post('/courses/join', {'join_code': code.trim()}) as Map<String, dynamic>);

  Future<List<CourseMaterial>> materials(int courseId) async =>
      (await get('/courses/$courseId/materials') as List)
          .map((j) => CourseMaterial.fromJson(j as Map<String, dynamic>))
          .where((m) => m.visibleNow)
          .toList();

  Future<List<Lab>> labs(int courseId) async =>
      (await get('/courses/$courseId/labs') as List).map((j) => Lab.fromJson(j as Map<String, dynamic>)).toList();

  Future<Lab> lab(int courseId, int labId) async =>
      Lab.fromJson(await get('/courses/$courseId/labs/$labId') as Map<String, dynamic>);

  /// Lab / assignment deadlines of all my courses between [from] and [to].
  Future<List<Deadline>> deadlines(DateTime from, DateTime to) async {
    final json = await get('/calendar', query: {
      'start': from.toUtc().toIso8601String(),
      'end': to.toUtc().toIso8601String(),
    }) as Map<String, dynamic>;
    return (json['items'] as List)
        .cast<Map<String, dynamic>>()
        .where((j) => j['type'] == 'lab' && j['lab_id'] != null)
        .map(Deadline.fromJson)
        .toList()
      ..sort((a, b) => a.dueAt.compareTo(b.dueAt));
  }

  /// Course progress: how many approved terms, how many mastered (Leitner box 4–5).
  Future<({int terms, int seen, int mastered})> progress(int courseId) async {
    final total = (await get('/courses/$courseId/progress') as Map<String, dynamic>)['total'] as Map<String, dynamic>;
    return (
      terms: total['term_count'] as int,
      seen: total['cards_seen'] as int,
      mastered: total['mastered'] as int,
    );
  }
}

/// `context.api` — shortcut to the one Api object.
extension ApiContext on BuildContext {
  Api get api => read<Session>().api;
}
