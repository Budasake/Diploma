import 'package:flutter_test/flutter_test.dart';

import 'package:ai_tuslah/core/format.dart';
import 'package:ai_tuslah/models/models.dart';

void main() {
  test('time left is shown in days, hours or as overdue', () {
    final now = DateTime(2026, 12, 12, 12);
    expect(timeLeft(DateTime(2026, 12, 14, 23, 59), now: now), '2 хоног үлдсэн');
    expect(timeLeft(DateTime(2026, 12, 12, 18), now: now), '6 цаг үлдсэн');
    expect(timeLeft(DateTime(2026, 12, 11), now: now), 'Хугацаа дууссан');
  });

  test('a returned lab cannot be submitted again', () {
    final lab = Lab.fromJson({
      'id': 1, 'course_id': 7, 'kind': 'lab', 'title': 'Лаб 1', 'instructions': null,
      'material_id': null, 'material_filename': null, 'week': 1, 'max_score': 10,
      'due_at': null, 'allow_late': false, 'is_past_due': false,
      'my_submission': {
        'filename': 'a.pdf', 'size_bytes': 10, 'submitted_at': '2026-12-01T10:00:00Z',
        'is_late': false, 'attempt': 1, 'status': 'returned', 'score': 9, 'feedback': 'Сайн',
      },
    });
    expect(lab.canSubmit, isFalse);
    expect(lab.mySubmission!.score, 9);
  });

  test('citation label shows file name and page', () {
    final c = Citation.fromJson({'n': 1, 'material_id': 3, 'filename': 'Лекц №5.pdf', 'page': 12});
    expect(c.label, '[1] Лекц №5 · х.12');
  });

  test('long school names are shortened to the part in brackets', () {
    final u = User.fromJson({
      'id': 1, 'email': 'a@b.mn', 'full_name': 'Тэмүүлэн Бат', 'role': 'student',
      'organization': {'id': 1, 'name': 'Шинжлэх Ухаан, Технологийн Их Сургууль (ШУТИС)'},
    });
    expect(u.organizationShort, 'ШУТИС');
    expect(u.initials, 'ТБ');
  });
}
