/** Turn backend error codes into Mongolian messages for the user. */
const messages: Record<string, string> = {
  email_taken: "Энэ имэйл хаягаар бүртгэл аль хэдийн үүссэн байна.",
  invalid_credentials: "Имэйл эсвэл нууц үг буруу байна.",
  inactive_user: "Таны бүртгэл идэвхгүй байна. Админтай холбогдоно уу.",
  not_authenticated: "Та эхлээд нэвтэрнэ үү.",
  forbidden: "Танд энэ үйлдлийг хийх эрх байхгүй.",
  invalid_join_code: "Ийм кодтой хичээл олдсонгүй. Кодоо шалгана уу.",
  already_enrolled: "Та энэ хичээлд аль хэдийн нэгдсэн байна.",
  course_not_found: "Хичээл олдсонгүй.",
  student_not_in_course: "Энэ оюутан хичээлд бүртгэлгүй байна.",
  material_not_found: "Материал олдсонгүй.",
  event_not_found: "Үйл явдал олдсонгүй.",
  ends_before_start: "Дуусах цаг эхлэх цагаас өмнө байж болохгүй.",
  invalid_range: "Хуанлийн хугацааны муж буруу байна.",
  unsupported_file_type: "Зөвхөн PDF болон DOCX файл оруулна уу.",
  file_too_large: "Файл хэт том байна (дээд хэмжээ 50 MB).",
  unsupported_hand_in_type:
    "Тайлан (PDF, DOCX) эсвэл кодын текст файл (.py, .cpp, .java, .js …) оруулна уу.",
  too_many_files: "Нэг удаад 3 хүртэл файл илгээнэ.",
  no_files: "Илгээх файлаа сонгоно уу.",
  empty_file: "Файл хоосон байна.",
  duplicate_material: "Энэ файл энэ хичээлд аль хэдийн орсон байна.",
  material_processing: "Файл боловсруулагдаж байна. Түр хүлээнэ үү.",
  semester_start_missing: "Эхлээд улирлын эхлэх өдрийг (1-р 7 хоногийн эхний өдөр) тохируулна уу.",
  week_missing: "Сонгосон файлд 7 хоног оноогоогүй байна. Эхлээд 7 хоногийг сонгоно уу.",
  lab_not_found: "Лабораторийн ажил олдсонгүй.",
  submission_not_found: "Илгээсэн ажил олдсонгүй.",
  due_needs_timezone: "Эцсийн хугацааг буруу хэлбэрээр илгээсэн байна.",
  due_before_open: "Дуусах хугацаа нээгдэх хугацаанаас хойш байх ёстой.",
  lab_closed: "Илгээх хугацаа дууссан. Багш хоцорч илгээхийг зөвшөөрөөгүй.",
  already_graded: "Багш үнэлгээ өгсөн тул дахин илгээх боломжгүй.",
  students_only: "Зөвхөн оюутан ажлаа илгээнэ.",
  score_too_high: "Оноо дээд онооноос их байж болохгүй.",
  faq_not_found: "Асуулт олдсонгүй.",
  faq_docx_only: "Түгээмэл асуултыг зөвхөн DOCX файлаас оруулна.",
  invalid_faq_file: "Файлыг уншиж чадсангүй. Word (DOCX) файл эсэхийг шалгана уу.",
  conversation_not_found: "Яриа олдсонгүй.",
  empty_message: "Асуултаа бичнэ үү.",
  faq_empty: "Файлаас «Асуулт: … / Хариулт: …» хэлбэрийн асуулт олдсонгүй.",
  material_not_ready: "Файл бэлэн болоогүй байна. Боловсруулалт дуусахыг хүлээнэ үү.",
  drafts_running: "Энэ материалын ноорог одоо бэлтгэгдэж байна. Түр хүлээнэ үү.",
  draft_not_found: "Ноорог олдсонгүй.",
  invalid_page: "Ийм хуудас энэ файлд байхгүй.",
  topic_not_found: "Сэдэв олдсонгүй.",
  no_quiz_questions: "Энд багшийн баталсан сорилын асуулт одоогоор алга.",
  attempt_not_found: "Сорил олдсонгүй.",
  question_not_found: "Энэ асуулт одоо байхгүй байна (багш өөрчилсөн байж магадгүй).",
  quiz_finished: "Энэ сорилыг аль хэдийн дуусгасан байна.",
  term_not_found: "Нэр томьёо олдсонгүй.",
  llm_limit_reached: "Өнөөдрийн AI ашиглалтын хязгаар дууссан. Маргааш дахин оролдоно уу.",
  invalid_organization: "Байгууллагаа жагсаалтаас сонгоно уу.",
  organization_not_found: "Байгууллага олдсонгүй.",
  organization_exists: "Ийм нэртэй байгууллага аль хэдийн бүртгэгдсэн байна.",
  organization_in_use: "Энэ байгууллагад хэрэглэгч бүртгэлтэй тул устгах боломжгүй. Оронд нь нуугаарай.",
  registration_closed: "Одоогоор шинээр бүртгүүлэх боломжгүй. Багш эсвэл админтай холбогдоно уу.",
  user_not_found: "Хэрэглэгч олдсонгүй.",
  cannot_change_self: "Өөрийнхөө админ эрхийг хасах эсвэл идэвхгүй болгох боломжгүй.",
  unknown_setting: "Ийм тохиргоо байхгүй.",
  invalid_setting: "Тохиргооны утга буруу байна.",
};

export const NETWORK_ERROR = "Сервертэй холбогдож чадсангүй. Түр хүлээгээд дахин оролдоно уу.";
const FALLBACK = "Алдаа гарлаа. Дахин оролдоно уу.";

/** Mongolian message for a backend error code (e.g. from an XHR response). */
export function messageForCode(code: unknown): string {
  return typeof code === "string" ? (messages[code] ?? FALLBACK) : FALLBACK;
}

export async function errorMessageFrom(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return messages[body.detail] ?? FALLBACK;
    if (res.status === 422) return "Оруулсан мэдээллээ шалгана уу.";
  } catch {
    // not JSON
  }
  return FALLBACK;
}

/** Only allow redirects to our own pages (never to another website). */
export function safeNextPath(next: string | null): string | null {
  if (!next || !next.startsWith("/") || next.startsWith("//")) return null;
  return next;
}
