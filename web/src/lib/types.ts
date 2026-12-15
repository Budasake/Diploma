export type Role = "student" | "teacher" | "admin";

/** Matches the backend's UserOut schema. */
export type User = {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  organization: Organization | null;
  created_at: string;
};

export type OrganizationKind = "university" | "school" | "company" | "other";

/** A school / university / company users pick at sign-up (admin keeps the list). */
export type Organization = { id: number; name: string; kind: OrganizationKind };

/** Admin view of an organization. */
export type AdminOrganization = Organization & { is_active: boolean; user_count: number; created_at: string };

export const ORGANIZATION_KINDS: OrganizationKind[] = ["university", "school", "company", "other"];

export const organizationKindLabel: Record<OrganizationKind, string> = {
  university: "Их, дээд сургууль",
  school: "Сургууль",
  company: "Компани, байгууллага",
  other: "Бусад",
};

/** Matches the backend's CourseOut schema. join_code is only sent to the course's teacher. */
export type Course = {
  id: number;
  title: string;
  code: string | null;
  description: string | null;
  teacher_name: string;
  student_count: number;
  created_at: string;
  join_code: string | null;
  starts_on: string | null; // "YYYY-MM-DD", first day of semester week 1
  current_week: number | null; // 1–16 while the semester runs
};

export type Student = {
  id: number;
  full_name: string;
  email: string;
  joined_at: string;
};

export type MaterialStatus = "processing" | "ready" | "no_text" | "failed";

/** Book = open to students at once; lecture / lab = the teacher opens them (by week). */
export type MaterialKind = "book" | "lecture" | "lab" | "assignment";

export const SEMESTER_WEEKS = 16;

export const KIND_LABEL: Record<MaterialKind, string> = {
  book: "Ном",
  lecture: "Лекц",
  lab: "Лаборатори",
  assignment: "Бие даалт",
};

/** Matches the backend's MaterialOut schema. */
export type Material = {
  id: number;
  course_id: number;
  topic_id: number | null;
  kind: MaterialKind;
  week: number | null; // semester week 1–16 (null for books / not placed)
  filename: string;
  file_type: "pdf" | "docx";
  size_bytes: number;
  status: MaterialStatus;
  error: string | null;
  page_count: number | null;
  /** PDF pages whose text was read from the image (OCR) — may contain mistakes. */
  ocr_pages?: number[] | null;
  chunk_count: number;
  created_at: string;
  processed_at: string | null;
  published_at: string | null; // null = hidden from students; future = scheduled
  visible_now: boolean; // students can open it right now
};

/** Hidden, scheduled for later, or visible to students. */
export type Visibility = "hidden" | "scheduled" | "published";

export function visibilityOf(m: Pick<Material, "published_at" | "visible_now">): Visibility {
  if (m.published_at === null) return "hidden";
  return new Date(m.published_at).getTime() > Date.now() ? "scheduled" : "published";
}

// ---------- calendar ----------

export type EventKind = "lesson" | "lab" | "exam" | "deadline" | "other";

export const eventKindLabel: Record<EventKind, string> = {
  lesson: "Лекц / семинар",
  lab: "Лаборатори",
  exam: "Шалгалт",
  deadline: "Эцсийн хугацаа",
  other: "Бусад",
};

export type CalendarItem = {
  type: "event" | "unlock" | "review" | "lab";
  key: string;
  title: string;
  starts_at: string;
  ends_at: string | null;
  course_id: number;
  course_title: string;
  kind: EventKind | null;
  description: string | null;
  event_id: number | null;
  material_id: number | null;
  unlocked: boolean | null;
  count: number | null;
  lab_id?: number | null;
  lab_kind?: WorkKind | null;
  submitted?: boolean | null; // labs, students: handed in
};

export type CalendarCourse = { id: number; title: string; can_manage: boolean };

export type CalendarData = { courses: CalendarCourse[]; items: CalendarItem[] };

/** URL that opens/downloads the original file (PDFs open in the browser). */
export function materialFileUrl(m: Pick<Material, "id" | "course_id">): string {
  return `/api/courses/${m.course_id}/materials/${m.id}/file`;
}

/** One piece of text the AI can search (what it "read" from a file). */
export type Chunk = { id: number; position: number; page: number | null; text: string };

/** Matches the backend's FaqOut schema. */
export type FaqItem = {
  id: number;
  category: string | null;
  question: string;
  answer: string;
  source: "import" | "manual";
  position: number;
  created_at: string;
  updated_at: string;
};

export type FaqImportResult = { found: number; added: number; updated: number; unchanged: number };

export type SearchResult = {
  query: string;
  faq: { id: number; category: string | null; question: string; answer: string; similarity: number }[];
  chunks: {
    material_id: number;
    filename: string;
    page: number | null;
    text: string;
    similarity: number; // meaning
    keyword_score: number; // > 0 when the passage contains the question's keywords
  }[];
};

export type Route = "rule" | "precomputed" | "faq" | "cache" | "not_found" | "llm" | "error";

export type Citation = { n: number; material_id: number; filename: string; page: number | null };

/** Matches the backend's MessageOut schema. */
export type ChatMessage = {
  id: number;
  role: "user" | "assistant";
  content: string;
  route: Route | null;
  citations: Citation[] | null;
  created_at: string;
};

/** Chat category: which files the answer comes from (null = all, e.g. the teacher's test chat). */
export type ChatScope = "book" | "lecture" | "lab";
export type Conversation = { id: number; title: string; scope: ChatScope | null; created_at: string; updated_at: string };
export type ChatStarters = Record<ChatScope, string[]>;

/** «Өөрийгөө шалгах» question under a chat answer (approved quiz item, no correct answer yet). */
export type PracticeQuestion = {
  id: number;
  question: string;
  options: string[];
  material_id: number;
  filename: string;
  page: number | null;
};

export type PracticeResult = {
  correct: boolean;
  correct_index: number;
  explanation: string | null;
  material_id: number;
  filename: string;
  page: number | null;
};
export type ConversationDetail = Conversation & { messages: ChatMessage[] };

// ---------- M4: AI drafts and teacher review ----------

export type ReviewStatus = "draft" | "approved" | "rejected";

/** One "write drafts for this material" run (matches the backend's JobOut). */
export type DraftJob = {
  id: number;
  material_id: number;
  status: "running" | "done" | "failed";
  error: string | null;
  llm_model: string | null;
  prompt_tokens: number | null;
  output_tokens: number | null;
  pages_used: number | null;
  stats: DraftJobStats | null;
  created_at: string;
  finished_at: string | null;
};

/** What one generation run added vs. skipped because the material already had it. */
export type DraftJobStats = {
  summary: "added" | "kept" | "none";
  terms_added: number;
  terms_skipped: number;
  quiz_added: number;
  quiz_skipped: number;
};

type Reviewed = {
  id: number;
  material_id: number;
  review_status: ReviewStatus;
  reviewed_at: string | null;
  updated_at: string;
};
export type DraftSummary = Reviewed & { content: string };
export type DraftTerm = Reviewed & { term: string; definition: string; page: number | null };
export type DraftQuiz = Reviewed & {
  question: string;
  options: string[];
  correct_index: number;
  explanation: string | null;
  page: number | null;
};

export type Drafts = { jobs: DraftJob[]; summaries: DraftSummary[]; glossary: DraftTerm[]; quiz: DraftQuiz[] };

/** What students see: approved content only (matches StudyOut). */
export type Study = {
  summaries: { material_id: number; filename: string; topic_id: number | null; content: string }[];
  glossary: {
    id: number;
    material_id: number;
    filename: string;
    topic_id: number | null;
    term: string;
    definition: string;
    page: number | null;
  }[];
  quiz_count: number;
};

// ---------- M5: topics, quizzes, flashcards, progress ----------

export type Topic = { id: number; title: string; position: number };

export type QuizStart = {
  attempt_id: number;
  topic_id: number | null;
  questions: { id: number; question: string; options: string[] }[];
};

export type QuizResult = {
  attempt_id: number;
  score: number;
  total: number;
  items: {
    question_id: number;
    question: string | null;
    options: string[];
    chosen_index: number | null;
    correct_index: number | null;
    is_correct: boolean;
    explanation: string | null;
    material_id: number | null;
    filename: string | null;
    page: number | null;
  }[];
};

export type QuizAttempt = {
  id: number;
  topic_id: number | null;
  topic_title: string | null;
  score: number;
  total: number;
  finished_at: string;
};

export type Flashcard = {
  term_id: number;
  term: string;
  definition: string;
  material_id: number;
  filename: string;
  page: number | null;
  box: number | null;
};
export type Flashcards = {
  cards: Flashcard[];
  due_count: number;
  new_count: number;
  total: number;
  boxes: number[]; // cards per Leitner box 1…5
};

export type TopicProgress = {
  topic_id: number | null;
  title: string;
  term_count: number;
  cards_seen: number;
  mastered: number;
  due_now: number;
  quiz_count: number;
  attempts: number;
  best_percent: number | null;
  last_percent: number | null;
};
export type Progress = { topics: TopicProgress[]; total: TopicProgress };

export type StudentsProgress = {
  term_count: number;
  quiz_count: number;
  students: {
    student_id: number;
    full_name: string;
    email: string;
    attempts: number;
    average_percent: number | null;
    cards_seen: number;
    mastered: number;
    last_activity: string | null;
  }[];
};

// ---------- M6: analytics and admin ----------

export type RouteSummary = {
  total: number;
  by_route: Record<Route, number>;
  avg_latency_ms: Partial<Record<Route, number>>;
  llm_calls: number;
  without_llm: number;
  llm_share: number | null;
  prompt_tokens: number;
  output_tokens: number;
};
export type DayCount = { date: string; total: number; llm: number };
export type DraftUsage = { jobs: number; prompt_tokens: number; output_tokens: number };

export type CourseAnalytics = {
  days: number;
  students_only: boolean;
  summary: RouteSummary;
  per_day: DayCount[];
  top_questions: { question: string; count: number; routes: Partial<Record<Route, number>> }[];
  not_found: { question: string; count: number; last_asked: string }[];
  faq_hits: { faq_item_id: number; question: string; count: number }[];
  drafts: DraftUsage;
};

export type AdminUser = {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  organization: Organization | null;
  created_at: string;
};

export type Usage = {
  days: number;
  summary: RouteSummary;
  per_day: DayCount[];
  courses: {
    course_id: number;
    title: string;
    teacher_name: string;
    questions: number;
    llm_calls: number;
    llm_share: number | null;
    tokens: number;
    draft_jobs: number;
  }[];
  drafts: DraftUsage;
  today: { llm_calls: number; limit: number };
  users: { student: number; teacher: number; admin: number; inactive: number };
};

export type SystemSettings = { daily_llm_limit: number; registration_open: boolean };

/** Group FAQ items by category, keeping their order. */
export function groupFaq(items: FaqItem[]): [string, FaqItem[]][] {
  const groups = new Map<string, FaqItem[]>();
  for (const item of items) {
    const key = item.category ?? "Бусад";
    groups.set(key, [...(groups.get(key) ?? []), item]);
  }
  return [...groups.entries()];
}

export const roleHome: Record<Role, string> = {
  student: "/student",
  teacher: "/teacher",
  admin: "/admin",
};

export const roleLabel: Record<Role, string> = {
  student: "Оюутан",
  teacher: "Багш",
  admin: "Админ",
};

// ---------- lab work (Лаборатори) ----------

export type SubmissionCounts = {
  students: number;
  submitted: number;
  late: number;
  ai_reviewed: number;
  returned: number;
};

/** One handed-in file: a PDF / DOCX report or a source-code / text file. */
export type SubmissionFile = {
  id: number;
  filename: string;
  file_type: string; // extension: pdf, docx, py, cpp …
  size_bytes: number;
};

/** A student's own hand-in. Grade only after the teacher returns it; never the AI review. */
export type MySubmission = {
  id: number;
  files: SubmissionFile[];
  note: string | null;
  submitted_at: string;
  is_late: boolean;
  attempt: number;
  status: "submitted" | "returned";
  score: number | null;
  feedback: string | null;
  returned_at: string | null;
};

/** Graded work: lab work or an assignment (бие даалт). Made from the uploaded task file. */
export type WorkKind = "lab" | "assignment";

export const WORK = {
  lab: { label: "Лаборатори", one: "Лабораторийн ажил", path: "labs" },
  assignment: { label: "Бие даалт", one: "Бие даалт", path: "assignments" },
} as const;

export type Lab = {
  id: number;
  course_id: number;
  kind: WorkKind;
  title: string;
  instructions: string | null;
  material_id: number | null;
  material_filename: string | null;
  week: number | null;
  max_score: number;
  opens_at: string | null; // null = its file is not published yet
  opens_with_file: boolean;
  due_at: string | null; // null = no deadline
  allow_late: boolean;
  is_open: boolean;
  is_past_due: boolean;
  created_at: string;
  counts: SubmissionCounts | null; // teacher
  my_submission: MySubmission | null; // student
};

export type AiReview = {
  score: number;
  summary: string;
  meets_requirements: boolean;
  strengths: string[];
  issues: string[];
  suggestions: string[];
};

export type SubmissionStatus = "submitted" | "ai_reviewed" | "ai_failed" | "returned";

export type TeacherSubmission = {
  id: number;
  student_id: number;
  student_name: string;
  student_email: string;
  files: SubmissionFile[];
  note: string | null;
  submitted_at: string;
  is_late: boolean;
  attempt: number;
  status: SubmissionStatus;
  ai_review: AiReview | null;
  ai_error: string | null;
  ai_model: string | null;
  ai_reviewed_at: string | null;
  score: number | null;
  feedback: string | null;
  returned_at: string | null;
};

export type RosterRow = {
  student_id: number;
  student_name: string;
  student_email: string;
  submission: TeacherSubmission | null;
};

export type LabSubmissions = { lab: Lab; rows: RosterRow[] };

export function submissionFileUrl(
  courseId: number,
  labId: number,
  submissionId: number,
  fileId: number,
): string {
  return `/api/courses/${courseId}/labs/${labId}/submissions/${submissionId}/files/${fileId}`;
}

/** A hand-in is 1–3 files: a PDF / DOCX report and / or source code (same list as the backend). */
export const MAX_HANDIN_FILES = 3;
export const CODE_EXTENSIONS = `py ipynb c h cpp cc hpp cs java kt kts scala go rs swift dart js jsx ts tsx mjs php rb pl
  lua r m sql sh bat ps1 html htm css scss xml json yaml yml toml ini txt md csv
  asm s hs ml fs ex erl clj lisp scm pas vb`.split(/\s+/);
export const HANDIN_EXTENSIONS = ["pdf", "docx", ...CODE_EXTENSIONS];
