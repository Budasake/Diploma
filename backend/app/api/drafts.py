"""
AI drafts (M4): the teacher asks Gemini to draft a summary, glossary terms and quiz
questions for a material, then reviews them. Students only ever see approved items.

- Teacher of the course (or admin): start a job, list drafts, edit, approve / reject.
- Enrolled student: GET /study — approved summaries and glossary only.
- Anyone else: 404, as with courses.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import func, select, update

from app.ai import embeddings
from app.ai.drafts import run_job
from app.api.courses import get_managed_course, get_visible_course
from app.api.deps import CurrentUser, DbSession
from app.core.system_settings import llm_limit_reached
from app.models import (
    Course,
    GenerationJob,
    GlossaryTerm,
    JobStatus,
    Material,
    MaterialStatus,
    QuizQuestion,
    ReviewStatus,
    Summary,
    User,
)
from app.schemas.draft import (
    ApproveAllResult,
    DraftsOut,
    GlossaryOut,
    GlossaryUpdate,
    JobOut,
    QuizOut,
    QuizUpdate,
    StudyOut,
    StudySummary,
    StudyTerm,
    SummaryOut,
    SummaryUpdate,
)

router = APIRouter(prefix="/courses/{course_id}", tags=["drafts"])


def _material(db: DbSession, course: Course, material_id: int) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")
    return material


def _item(db: DbSession, model, course: Course, item_id: int):
    item = db.get(model, item_id)
    if item is None or item.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="draft_not_found")
    return item


def _check_page(page: int | None, material: Material) -> None:
    if page is not None and (material.page_count is None or page > material.page_count):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="invalid_page")


def _set_review(item, new_status: ReviewStatus | None, user: User) -> None:
    if new_status is not None and new_status != item.review_status:
        item.review_status = new_status
        item.reviewed_by_id = user.id
        item.reviewed_at = datetime.now(UTC)


def _replace_old_summary(db: DbSession, summary: Summary) -> None:
    """A material has at most one approved summary: approving a new one retires the old."""
    if summary.review_status == ReviewStatus.approved:
        db.execute(
            update(Summary)
            .where(
                Summary.material_id == summary.material_id,
                Summary.id != summary.id,
                Summary.review_status == ReviewStatus.approved,
            )
            .values(review_status=ReviewStatus.rejected)
        )


# ---------- teacher: jobs ----------


@router.post(
    "/materials/{material_id}/drafts", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED
)
def generate_drafts(
    course_id: int,
    material_id: int,
    background: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
) -> GenerationJob:
    """Start one Gemini job for this material (answers at once; the job runs in the background)."""
    course = get_managed_course(db, course_id, user)
    material = _material(db, course, material_id)
    if material.status != MaterialStatus.ready:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="material_not_ready")
    running = db.scalar(
        select(GenerationJob.id).where(
            GenerationJob.material_id == material.id, GenerationJob.status == JobStatus.running
        )
    )
    if running is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="drafts_running")
    if llm_limit_reached(db):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="llm_limit_reached")
    job = GenerationJob(material_id=material.id, created_by_id=user.id)
    db.add(job)
    db.commit()
    db.refresh(job)
    background.add_task(run_job, job.id)
    return job


@router.get("/drafts", response_model=DraftsOut)
def list_drafts(
    course_id: int,
    user: CurrentUser,
    db: DbSession,
    material_id: int | None = None,
    review_status: ReviewStatus | None = None,
) -> DraftsOut:
    """Everything the AI wrote for the course (or one material), plus the newest job per file."""
    course = get_managed_course(db, course_id, user)

    def items(model):
        query = select(model).where(model.course_id == course.id).order_by(model.id)
        if material_id is not None:
            query = query.where(model.material_id == material_id)
        if review_status is not None:
            query = query.where(model.review_status == review_status)
        return list(db.scalars(query))

    newest = (
        select(func.max(GenerationJob.id))
        .join(Material, Material.id == GenerationJob.material_id)
        .where(Material.course_id == course.id)
        .group_by(GenerationJob.material_id)
    )
    jobs = db.scalars(select(GenerationJob).where(GenerationJob.id.in_(newest)))
    return DraftsOut(
        jobs=[JobOut.model_validate(j) for j in jobs],
        summaries=[SummaryOut.model_validate(s) for s in items(Summary)],
        glossary=[GlossaryOut.model_validate(t) for t in items(GlossaryTerm)],
        quiz=[QuizOut.model_validate(q) for q in items(QuizQuestion)],
    )


@router.post("/materials/{material_id}/drafts/approve-all", response_model=ApproveAllResult)
def approve_all(course_id: int, material_id: int, user: CurrentUser, db: DbSession):
    """Approve every remaining draft of a material at once (after the teacher read them)."""
    course = get_managed_course(db, course_id, user)
    material = _material(db, course, material_id)
    counts = {}
    for key, model in (("summaries", Summary), ("glossary", GlossaryTerm), ("quiz", QuizQuestion)):
        drafts = list(
            db.scalars(
                select(model)
                .where(model.material_id == material.id, model.review_status == ReviewStatus.draft)
                .order_by(model.id)
            )
        )
        for item in drafts:
            _set_review(item, ReviewStatus.approved, user)
            if model is Summary:
                db.flush()
                _replace_old_summary(db, item)
        counts[key] = len(drafts)
    db.commit()
    return ApproveAllResult(**counts)


# ---------- teacher: edit / review one item ----------


@router.patch("/summaries/{item_id}", response_model=SummaryOut)
def update_summary(
    course_id: int, item_id: int, data: SummaryUpdate, user: CurrentUser, db: DbSession
) -> Summary:
    course = get_managed_course(db, course_id, user)
    item = _item(db, Summary, course, item_id)
    if data.content is not None:
        item.content = data.content
    _set_review(item, data.review_status, user)
    _replace_old_summary(db, item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/glossary/{item_id}", response_model=GlossaryOut)
def update_glossary(
    course_id: int, item_id: int, data: GlossaryUpdate, user: CurrentUser, db: DbSession
) -> GlossaryTerm:
    course = get_managed_course(db, course_id, user)
    item = _item(db, GlossaryTerm, course, item_id)
    if data.term is not None and data.term != item.term:
        item.term = data.term
        item.embedding = embeddings.embed_texts([data.term])[0]  # the router matches by meaning
    if data.definition is not None:
        item.definition = data.definition
    if data.clear_page:
        item.page = None
    elif data.page is not None:
        _check_page(data.page, item.material)
        item.page = data.page
    _set_review(item, data.review_status, user)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/quiz/{item_id}", response_model=QuizOut)
def update_quiz(
    course_id: int, item_id: int, data: QuizUpdate, user: CurrentUser, db: DbSession
) -> QuizQuestion:
    course = get_managed_course(db, course_id, user)
    item = _item(db, QuizQuestion, course, item_id)
    if data.question is not None:
        item.question = data.question
    if data.options is not None:
        item.options = data.options
    if data.correct_index is not None:
        item.correct_index = data.correct_index
    if "explanation" in data.model_fields_set:
        item.explanation = data.explanation or None
    if data.clear_page:
        item.page = None
    elif data.page is not None:
        _check_page(data.page, item.material)
        item.page = data.page
    _set_review(item, data.review_status, user)
    db.commit()
    db.refresh(item)
    return item


# ---------- students: approved content only ----------


@router.get("/study", response_model=StudyOut)
def study(course_id: int, user: CurrentUser, db: DbSession) -> StudyOut:
    """Approved summaries and glossary of the course's ready materials."""
    course = get_visible_course(db, course_id, user)
    visible = (Material.course_id == course.id, Material.status == MaterialStatus.ready)
    approved = ReviewStatus.approved
    summaries = db.execute(
        select(Summary, Material.filename, Material.topic_id)
        .join(Material, Material.id == Summary.material_id)
        .where(*visible, Summary.review_status == approved)
        .order_by(Material.created_at, Material.id)
    ).all()
    terms = db.execute(
        select(GlossaryTerm, Material.filename, Material.topic_id)
        .join(Material, Material.id == GlossaryTerm.material_id)
        .where(*visible, GlossaryTerm.review_status == approved)
        .order_by(func.lower(GlossaryTerm.term))
    ).all()
    quiz_count = db.scalar(
        select(func.count(QuizQuestion.id))
        .join(Material, Material.id == QuizQuestion.material_id)
        .where(*visible, QuizQuestion.review_status == approved)
    )
    return StudyOut(
        summaries=[
            StudySummary(material_id=s.material_id, filename=f, topic_id=tp, content=s.content)
            for s, f, tp in summaries
        ],
        glossary=[
            StudyTerm(
                id=t.id,
                material_id=t.material_id,
                filename=f,
                topic_id=tp,
                term=t.term,
                definition=t.definition,
                page=t.page,
            )
            for t, f, tp in terms
        ],
        quiz_count=quiz_count or 0,
    )
