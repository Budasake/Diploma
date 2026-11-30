"""
Topics (M5): the teacher groups a course's materials («1-р долоо хоног: …»).

- Everyone who can see the course: list topics.
- Teacher of the course (or admin): create, rename / reorder, delete, put a file in a topic.
Deleting a topic keeps its files — they just become "without topic".
"""

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select

from app.api.courses import get_managed_course, get_visible_course
from app.api.deps import CurrentUser, DbSession
from app.models import Course, Material, Topic
from app.schemas.learning import MaterialTopicUpdate, TopicCreate, TopicOut, TopicUpdate
from app.schemas.material import MaterialOut

router = APIRouter(prefix="/courses/{course_id}", tags=["topics"])


def get_topic(db: DbSession, course: Course, topic_id: int) -> Topic:
    topic = db.get(Topic, topic_id)
    if topic is None or topic.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="topic_not_found")
    return topic


@router.get("/topics", response_model=list[TopicOut])
def list_topics(course_id: int, user: CurrentUser, db: DbSession) -> list[Topic]:
    course = get_visible_course(db, course_id, user)
    return list(
        db.scalars(
            select(Topic).where(Topic.course_id == course.id).order_by(Topic.position, Topic.id)
        )
    )


@router.post("/topics", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(course_id: int, data: TopicCreate, user: CurrentUser, db: DbSession) -> Topic:
    course = get_managed_course(db, course_id, user)
    last = db.scalar(select(func.max(Topic.position)).where(Topic.course_id == course.id))
    topic = Topic(course_id=course.id, title=data.title, position=(last or 0) + 1)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@router.patch("/topics/{topic_id}", response_model=TopicOut)
def update_topic(
    course_id: int, topic_id: int, data: TopicUpdate, user: CurrentUser, db: DbSession
) -> Topic:
    course = get_managed_course(db, course_id, user)
    topic = get_topic(db, course, topic_id)
    if data.title is not None:
        topic.title = data.title
    if data.position is not None:
        topic.position = data.position
    db.commit()
    db.refresh(topic)
    return topic


@router.delete("/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(course_id: int, topic_id: int, user: CurrentUser, db: DbSession) -> Response:
    course = get_managed_course(db, course_id, user)
    db.delete(get_topic(db, course, topic_id))  # materials.topic_id → NULL (ON DELETE SET NULL)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/materials/{material_id}/topic", response_model=MaterialOut)
def set_material_topic(
    course_id: int, material_id: int, data: MaterialTopicUpdate, user: CurrentUser, db: DbSession
) -> Material:
    course = get_managed_course(db, course_id, user)
    material = db.get(Material, material_id)
    if material is None or material.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")
    if data.topic_id is not None:
        get_topic(db, course, data.topic_id)
    material.topic_id = data.topic_id
    db.commit()
    db.refresh(material)
    return material
