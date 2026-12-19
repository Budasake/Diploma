/// Small date / size helpers with Mongolian words.
const weekdayShort = ['Да', 'Мя', 'Лх', 'Пү', 'Ба', 'Бя', 'Ня'];
const weekdayLong = ['Даваа', 'Мягмар', 'Лхагва', 'Пүрэв', 'Баасан', 'Бямба', 'Ням'];

String two(int n) => n.toString().padLeft(2, '0');

/// 12.14
String dayMonth(DateTime d) => '${two(d.month)}.${two(d.day)}';

/// 23:59
String hourMinute(DateTime d) => '${two(d.hour)}:${two(d.minute)}';

/// 12.14, 23:59
String dateTime(DateTime d) => '${dayMonth(d)}, ${hourMinute(d)}';

DateTime startOfDay(DateTime d) => DateTime(d.year, d.month, d.day);

/// Monday 00:00 of the week that contains [d].
DateTime startOfWeek(DateTime d) => startOfDay(d).subtract(Duration(days: d.weekday - 1));

/// "2 хоног үлдсэн", "5 цаг үлдсэн", "Хугацаа дууссан"
String timeLeft(DateTime due, {DateTime? now}) {
  final left = due.difference(now ?? DateTime.now());
  if (left.isNegative) return 'Хугацаа дууссан';
  if (left.inDays >= 1) return '${left.inDays} хоног үлдсэн';
  if (left.inHours >= 1) return '${left.inHours} цаг үлдсэн';
  return '${left.inMinutes} минут үлдсэн';
}

String fileSize(int bytes) {
  if (bytes >= 1024 * 1024) return '${(bytes / 1024 / 1024).toStringAsFixed(1)} MB';
  return '${(bytes / 1024).ceil()} KB';
}

DateTime? parseDate(Object? v) => v == null ? null : DateTime.parse(v as String).toLocal();
