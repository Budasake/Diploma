/// Server error codes → Mongolian messages (same texts as the website).
const _messages = {
  'network': 'Сервертэй холбогдож чадсангүй. Интернэт холболтоо шалгаад дахин оролдоно уу.',
  'email_taken': 'Энэ имэйл хаягаар бүртгэл аль хэдийн үүссэн байна.',
  'invalid_credentials': 'Имэйл эсвэл нууц үг буруу байна.',
  'not_authenticated': 'Та эхлээд нэвтэрнэ үү.',
  'invalid_join_code': 'Ийм кодтой хичээл олдсонгүй. Кодоо шалгана уу.',
  'already_enrolled': 'Та энэ хичээлд аль хэдийн нэгдсэн байна.',
  'course_not_found': 'Хичээл олдсонгүй.',
  'unsupported_file_type': 'Зөвхөн PDF болон DOCX файл оруулна уу.',
  'file_too_large': 'Файл хэт том байна (дээд хэмжээ 50 MB).',
  'lab_not_found': 'Лабораторийн ажил олдсонгүй.',
  'lab_closed': 'Илгээх хугацаа дууссан. Багш хоцорч илгээхийг зөвшөөрөөгүй.',
  'already_graded': 'Багш үнэлгээ өгсөн тул дахин илгээх боломжгүй.',
  'students_only': 'Зөвхөн оюутан ажлаа илгээнэ.',
  'empty_message': 'Асуултаа бичнэ үү.',
  'llm_limit_reached': 'Өнөөдрийн AI ашиглалтын хязгаар дууссан. Маргааш дахин оролдоно уу.',
  'invalid_organization': 'Байгууллагаа жагсаалтаас сонгоно уу.',
  'registration_closed': 'Одоогоор шинээр бүртгүүлэх боломжгүй. Багштайгаа холбогдоно уу.',
  'students_only_app': 'Энэ апп зөвхөн оюутанд зориулагдсан. Багш вэб хувилбарыг ашиглана уу.',
  'material_not_ready': 'Файл бэлэн болоогүй байна.',
};

String errorText(String code) => _messages[code] ?? 'Алдаа гарлаа. Дахин оролдоно уу.';
