"""
Quizzes, flashcards and progress (M5) — everything comes from teacher-approved M4
content, so no endpoint here calls the LLM.

- Anyone who can see the course (students; the teacher can try it too): quizzes,
  flashcards, own progress.
- Teacher of the course (or admin): every enrolled student's progress.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.courses import get_managed_course, get_visible_course
from app.api.deps import CurrentUser, DbSession
from app.api.topics import get_topic
from app.learning import flashcards as cards
from app.learning import quiz
from app.models import (
    Enrollment,
    FlashcardReview,
    GlossaryTerm,
    Material,
    QuizAttempt,
    QuizQuestion,
    Topic,
    User,
)
from app.schemas.learning import (
    AttemptOut,
    FlashcardOut,
    FlashcardReviewIn,
    FlashcardReviewOut,
    FlashcardsOut,
    PracticeCheck,
    PracticeResult,
    ProgressOut,
    QuizQuestionOut,
    QuizResult,
    QuizResultItem,
    QuizStart,
    QuizStartOut,
    QuizSubmit,
    StudentProgress,
    StudentsProgressOut,
    TopicProgress,
)

router = APIRouter(prefix="/courses/{course_id}", tags=["learning"])


def _percent(score: int, total: int) -> int:
    return round(100 * score / total) if total else 0


# ---------- practice question under a chat answer ----------


@router.post("/practice/{question_id}", response_model=PracticeResult)
def check_practice(
    course_id: int, question_id: int, data: PracticeCheck, user: CurrentUser, db: DbSession
) -> PracticeResult:
    """Check the «check yourself» question shown under a chat answer. Graded here, so the
    correct answer reaches the page only after the student chose. Not saved: it's a
    quick self-check, not a quiz attempt, so it doesn't change progress scores."""
    course = get_visible_course(db, course_id, user)
    question = db.scalar(
        quiz.approved_questions_query(course.id).where(QuizQuestion.id == question_id)
    )
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="question_not_found")
    return PracticeResult(
        correct=data.chosen_index == question.correct_index,
        correct_index=question.correct_index,
        explanation=question.explanation,
        material_id=question.material_id,
        filename=question.material.filename,
        page=question.page,
    )


# ---------- quiz ----------


@router.post("/quiz", response_model=QuizStartOut, status_code=status.HTTP_201_CREATED)
def start_quiz(course_id: int, data: QuizStart, user: CurrentUser, db: DbSession) -> QuizStartOut:
    course = get_visible_course(db, course_id, user)
    if data.topic_id is not None:
        get_topic(db, course, data.topic_id)
    built = quiz.build_quiz(db, course.id, user.id, data.topic_id, data.size)
    if built is None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="no_quiz_questions")
    attempt, questions = built
    db.commit()
    return QuizStartOut(
        attempt_id=attempt.id,
        topic_id=attempt.topic_id,
        questions=[
            QuizQuestionOut(id=q.id, question=q.question, options=q.options) for q in questions
        ],
    )


@router.post("/quiz/{attempt_id}/submit", response_model=QuizResult)
def submit_quiz(
    course_id: int, attempt_id: int, data: QuizSubmit, user: CurrentUser, db: DbSession
) -> QuizResult:
    course = get_visible_course(db, course_id, user)
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None or attempt.course_id != course.id or attempt.student_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="attempt_not_found")
    if attempt.finished_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="quiz_finished")
    items = quiz.grade(db, attempt, data.answers)
    filenames = dict(
        db.execute(
            select(Material.id, Material.filename).where(
                Material.id.in_([i.question.material_id for i in items if i.question])
            )
        ).all()
    )
    db.commit()
    return QuizResult(
        attempt_id=attempt.id,
        score=attempt.score,
        total=attempt.total,
        items=[
            QuizResultItem(
                question_id=i.question_id,
                question=i.question.question if i.question else None,
                options=i.question.options if i.question else [],
                chosen_index=i.chosen_index,
                correct_index=i.question.correct_index if i.question else None,
                is_correct=i.is_correct,
                explanation=i.question.explanation if i.question else None,
                material_id=i.question.material_id if i.question else None,
                filename=filenames.get(i.question.material_id) if i.question else None,
                page=i.question.page if i.question else None,
            )
            for i in items
        ],
    )


@router.get("/quiz/attempts", response_model=list[AttemptOut])
def my_attempts(course_id: int, user: CurrentUser, db: DbSession) -> list[AttemptOut]:
    course = get_visible_course(db, course_id, user)
    rows = db.execute(
        select(QuizAttempt, Topic.title)
        .outerjoin(Topic, Topic.id == QuizAttempt.topic_id)
        .where(
            QuizAttempt.course_id == course.id,
            QuizAttempt.student_id == user.id,
            QuizAttempt.finished_at.is_not(None),
        )
        .order_by(QuizAttempt.finished_at.desc())
        .limit(20)
    ).all()
    return [
        AttemptOut(
            id=a.id,
            topic_id=a.topic_id,
            topic_title=title,
            score=a.score,
            total=a.total,
            finished_at=a.finished_at,
        )
        for a, title in rows
    ]


# ---------- flashcards ----------


@router.get("/flashcards", response_model=FlashcardsOut)
def get_flashcards(
    course_id: int,
    user: CurrentUser,
    db: DbSession,
    topic_id: int | None = None,
    limit: int = 20,
) -> FlashcardsOut:
    course = get_visible_course(db, course_id, user)
    if topic_id is not None:
        get_topic(db, course, topic_id)
    picked, due, new, total, boxes = cards.due_cards(
        db, course.id, user.id, topic_id, min(max(limit, 1), 50)
    )
    return FlashcardsOut(
        cards=[
            FlashcardOut(
                term_id=t.id,
                term=t.term,
                definition=t.definition,
                material_id=t.material_id,
                filename=f,
                page=t.page,
                box=r.box if r else None,
            )
            for t, f, r in picked
        ],
        due_count=due,
        new_count=new,
        total=total,
        boxes=boxes,
    )


@router.post("/flashcards/{term_id}/review", response_model=FlashcardReviewOut)
def review_flashcard(
    course_id: int, term_id: int, data: FlashcardReviewIn, user: CurrentUser, db: DbSession
) -> FlashcardReviewOut:
    course = get_visible_course(db, course_id, user)
    visible = db.execute(
        cards.approved_terms_query(course.id).where(GlossaryTerm.id == term_id)
    ).first()
    if visible is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="term_not_found")
    review = cards.record_review(db, user.id, term_id, data.known)
    db.commit()
    return FlashcardReviewOut(term_id=term_id, box=review.box, next_review_at=review.next_review_at)


# ---------- progress ----------


@router.get("/progress", response_model=ProgressOut)
def my_progress(course_id: int, user: CurrentUser, db: DbSession) -> ProgressOut:
    """The user's own progress, per topic and for the whole course."""
    course = get_visible_course(db, course_id, user)
    now = datetime.now(UTC)
    topics = list(
        db.scalars(
            select(Topic).where(Topic.course_id == course.id).order_by(Topic.position, Topic.id)
        )
    )
    terms = [
        (t.id, topic)
        for t, _, topic in db.execute(
            cards.approved_terms_query(course.id).add_columns(Material.topic_id)
        )
    ]
    questions = [
        topic
        for _, topic in db.execute(
            quiz.approved_questions_query(course.id).with_only_columns(
                QuizQuestion.id, Material.topic_id
            )
        )
    ]
    reviews = {
        r.term_id: r
        for r in db.scalars(select(FlashcardReview).where(FlashcardReview.student_id == user.id))
    }
    attempts = list(
        db.scalars(
            select(QuizAttempt)
            .where(
                QuizAttempt.course_id == course.id,
                QuizAttempt.student_id == user.id,
                QuizAttempt.finished_at.is_not(None),
            )
            .order_by(QuizAttempt.finished_at)
        )
    )

    def row(topic_id: int | None, title: str, everything: bool = False) -> TopicProgress:
        ids = [tid for tid, t in terms if everything or t == topic_id]
        seen = [reviews[i] for i in ids if i in reviews]
        mine = [
            a for a in attempts if everything or (topic_id is not None and a.topic_id == topic_id)
        ]
        percents = [_percent(a.score, a.total) for a in mine]
        return TopicProgress(
            topic_id=topic_id,
            title=title,
            term_count=len(ids),
            cards_seen=len(seen),
            mastered=sum(r.box >= cards.MASTERED_BOX for r in seen),
            due_now=sum(r.next_review_at <= now for r in seen) + (len(ids) - len(seen)),
            quiz_count=sum(1 for t in questions if everything or t == topic_id),
            attempts=len(mine),
            best_percent=max(percents) if percents else None,
            last_percent=percents[-1] if percents else None,
        )

    rows = [row(t.id, t.title) for t in topics]
    loose = row(None, "Сэдэвгүй материал")
    if loose.term_count or loose.quiz_count:
        rows.append(loose)
    return ProgressOut(topics=rows, total=row(None, "Бүх хичээл", everything=True))


@router.get("/progress/students", response_model=StudentsProgressOut)
def students_progress(course_id: int, user: CurrentUser, db: DbSession) -> StudentsProgressOut:
    """Teacher view: each enrolled student's quizzes and flashcards."""
    course = get_managed_course(db, course_id, user)
    term_ids = [t.id for t, _ in db.execute(cards.approved_terms_query(course.id))]
    quiz_count = len(db.scalars(quiz.approved_questions_query(course.id)).all())
    students = db.scalars(
        select(User)
        .join(Enrollment, Enrollment.student_id == User.id)
        .where(Enrollment.course_id == course.id)
        .order_by(User.full_name)
    ).all()
    out = []
    for s in students:
        attempts = db.scalars(
            select(QuizAttempt).where(
                QuizAttempt.course_id == course.id,
                QuizAttempt.student_id == s.id,
                QuizAttempt.finished_at.is_not(None),
            )
        ).all()
        reviews = db.scalars(
            select(FlashcardReview).where(
                FlashcardReview.student_id == s.id, FlashcardReview.term_id.in_(term_ids)
            )
        ).all()
        moments = [a.finished_at for a in attempts] + [
            r.last_reviewed_at for r in reviews if r.last_reviewed_at
        ]
        percents = [_percent(a.score, a.total) for a in attempts]
        out.append(
            StudentProgress(
                student_id=s.id,
                full_name=s.full_name,
                email=s.email,
                attempts=len(attempts),
                average_percent=round(sum(percents) / len(percents)) if percents else None,
                cards_seen=len(reviews),
                mastered=sum(r.box >= cards.MASTERED_BOX for r in reviews),
                last_activity=max(moments) if moments else None,
            )
        )
    return StudentsProgressOut(term_count=len(term_ids), quiz_count=quiz_count, students=out)
