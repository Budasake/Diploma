import '../core/format.dart';

// Dart classes for the JSON the server sends. Field names follow the API.

class User {
  User({required this.id, required this.email, required this.fullName, required this.role, this.organization});

  factory User.fromJson(Map<String, dynamic> j) => User(
        id: j['id'] as int,
        email: j['email'] as String,
        fullName: j['full_name'] as String,
        role: j['role'] as String,
        organization: (j['organization'] as Map<String, dynamic>?)?['name'] as String?,
      );

  final int id;
  final String email;
  final String fullName;
  final String role; // student | teacher | admin
  final String? organization;

  String get firstName => fullName.split(' ').first;

  /// "… Их Сургууль (ШУТИС)" → "ШУТИС"
  String? get organizationShort {
    final name = organization;
    if (name == null) return null;
    final m = RegExp(r'\(([^)]+)\)\s*$').firstMatch(name);
    return m?.group(1) ?? name;
  }

  String get initials {
    final parts = fullName.trim().split(RegExp(r'\s+'));
    return parts.take(2).map((p) => p.isEmpty ? '' : p[0].toUpperCase()).join();
  }
}

class Organization {
  Organization(this.id, this.name);

  factory Organization.fromJson(Map<String, dynamic> j) => Organization(j['id'] as int, j['name'] as String);

  final int id;
  final String name;
}

class Course {
  Course({
    required this.id,
    required this.title,
    this.code,
    required this.teacherName,
    this.startsOn,
    this.currentWeek,
  });

  factory Course.fromJson(Map<String, dynamic> j) => Course(
        id: j['id'] as int,
        title: j['title'] as String,
        code: j['code'] as String?,
        teacherName: j['teacher_name'] as String,
        startsOn: j['starts_on'] == null ? null : DateTime.parse(j['starts_on'] as String),
        currentWeek: j['current_week'] as int?,
      );

  final int id;
  final String title;
  final String? code;
  final String teacherName;
  final DateTime? startsOn;
  final int? currentWeek;

  /// Monday … Sunday of semester week [week] (null if the start date is not set).
  (DateTime, DateTime)? weekRange(int week) {
    final start = startsOn;
    if (start == null) return null;
    final from = start.add(Duration(days: (week - 1) * 7));
    return (from, from.add(const Duration(days: 6)));
  }
}

class CourseMaterial {
  CourseMaterial({
    required this.id,
    required this.kind,
    this.week,
    required this.filename,
    required this.fileType,
    required this.sizeBytes,
    this.pageCount,
    required this.visibleNow,
  });

  factory CourseMaterial.fromJson(Map<String, dynamic> j) => CourseMaterial(
        id: j['id'] as int,
        kind: j['kind'] as String,
        week: j['week'] as int?,
        filename: j['filename'] as String,
        fileType: j['file_type'] as String,
        sizeBytes: j['size_bytes'] as int,
        pageCount: j['page_count'] as int?,
        visibleNow: j['visible_now'] as bool? ?? true,
      );

  final int id;
  final String kind; // book | lecture | lab | assignment
  final int? week;
  final String filename;
  final String fileType; // pdf | docx
  final int sizeBytes;
  final int? pageCount;
  final bool visibleNow;

  bool get isPdf => fileType == 'pdf';

  /// "Лекц №5.pdf" → "Лекц №5"
  String get title => filename.replaceFirst(RegExp(r'\.(pdf|docx)$', caseSensitive: false), '');
}

class Submission {
  Submission({
    required this.filename,
    required this.sizeBytes,
    required this.submittedAt,
    required this.isLate,
    required this.attempt,
    required this.status,
    this.score,
    this.feedback,
  });

  factory Submission.fromJson(Map<String, dynamic> j) => Submission(
        filename: j['filename'] as String,
        sizeBytes: j['size_bytes'] as int,
        submittedAt: parseDate(j['submitted_at'])!,
        isLate: j['is_late'] as bool,
        attempt: j['attempt'] as int,
        status: j['status'] as String,
        score: (j['score'] as num?)?.toDouble(),
        feedback: j['feedback'] as String?,
      );

  final String filename;
  final int sizeBytes;
  final DateTime submittedAt;
  final bool isLate;
  final int attempt;
  final String status; // submitted | returned
  final double? score;
  final String? feedback;

  bool get returned => status == 'returned';
}

class Lab {
  Lab({
    required this.id,
    required this.courseId,
    required this.kind,
    required this.title,
    this.instructions,
    this.materialId,
    this.materialFilename,
    this.week,
    required this.maxScore,
    this.dueAt,
    required this.allowLate,
    required this.isPastDue,
    this.mySubmission,
  });

  factory Lab.fromJson(Map<String, dynamic> j) => Lab(
        id: j['id'] as int,
        courseId: j['course_id'] as int,
        kind: j['kind'] as String,
        title: j['title'] as String,
        instructions: j['instructions'] as String?,
        materialId: j['material_id'] as int?,
        materialFilename: j['material_filename'] as String?,
        week: j['week'] as int?,
        maxScore: j['max_score'] as int,
        dueAt: parseDate(j['due_at']),
        allowLate: j['allow_late'] as bool,
        isPastDue: j['is_past_due'] as bool,
        mySubmission: j['my_submission'] == null
            ? null
            : Submission.fromJson(j['my_submission'] as Map<String, dynamic>),
      );

  final int id;
  final int courseId;
  final String kind; // lab | assignment
  final String title;
  final String? instructions;
  final int? materialId;
  final String? materialFilename;
  final int? week;
  final int maxScore;
  final DateTime? dueAt;
  final bool allowLate;
  final bool isPastDue;
  final Submission? mySubmission;

  bool get isLab => kind == 'lab';

  /// Can the student (re)send work now?
  bool get canSubmit => !(mySubmission?.returned ?? false) && (!isPastDue || allowLate);
}

class Flashcard {
  Flashcard({
    required this.termId,
    required this.term,
    required this.definition,
    required this.materialId,
    required this.filename,
    this.page,
    this.box,
  });

  factory Flashcard.fromJson(Map<String, dynamic> j) => Flashcard(
        termId: j['term_id'] as int,
        term: j['term'] as String,
        definition: j['definition'] as String,
        materialId: j['material_id'] as int,
        filename: j['filename'] as String,
        page: j['page'] as int?,
        box: j['box'] as int?,
      );

  final int termId;
  final String term;
  final String definition;
  final int materialId;
  final String filename;
  final int? page;
  final int? box; // Leitner box 1–5, null = new card
}

class Citation {
  Citation({required this.n, required this.materialId, required this.filename, this.page});

  factory Citation.fromJson(Map<String, dynamic> j) => Citation(
        n: j['n'] as int,
        materialId: j['material_id'] as int,
        filename: j['filename'] as String,
        page: j['page'] as int?,
      );

  final int n;
  final int materialId;
  final String filename;
  final int? page;

  String get label {
    final name = filename.replaceFirst(RegExp(r'\.(pdf|docx)$', caseSensitive: false), '');
    return page == null ? '[$n] $name' : '[$n] $name · х.$page';
  }
}

/// A deadline from GET /calendar (type "lab").
class Deadline {
  Deadline({
    required this.labId,
    required this.kind,
    required this.title,
    required this.dueAt,
    required this.courseId,
    required this.courseTitle,
    required this.submitted,
  });

  factory Deadline.fromJson(Map<String, dynamic> j) => Deadline(
        labId: j['lab_id'] as int,
        kind: j['lab_kind'] as String? ?? 'lab',
        title: j['title'] as String,
        dueAt: parseDate(j['starts_at'])!,
        courseId: j['course_id'] as int,
        courseTitle: j['course_title'] as String,
        submitted: j['submitted'] as bool? ?? false,
      );

  final int labId;
  final String kind;
  final String title;
  final DateTime dueAt;
  final int courseId;
  final String courseTitle;
  final bool submitted;
}
