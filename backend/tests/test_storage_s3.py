# ruff: noqa: F811  (pytest fixtures imported from test_materials are used as arguments)
"""Materials kept in an S3 bucket (Neon Object Storage), faked with moto."""

import boto3
import pytest
from moto import mock_aws

from app.api import courses as courses_api
from app.api import materials as materials_api
from app.core.config import get_settings
from app.core.storage import S3Storage
from app.ingest import pipeline
from tests.test_materials import (  # noqa: F401  (fixtures)
    DOCX,
    DOCX_MIME,
    PDF,
    count_chunks,
    course,
    enrolled_student,
    upload,
)

BUCKET = "materials"


@pytest.fixture
def s3(monkeypatch):
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        storage = S3Storage(client, BUCKET)
        for module in (materials_api, courses_api, pipeline):
            monkeypatch.setattr(module, "get_storage", lambda: storage)
        yield client


def keys(client) -> set[str]:
    return {o["Key"] for o in client.list_objects_v2(Bucket=BUCKET).get("Contents", [])}


def test_upload_goes_to_the_bucket_and_is_processed(teacher, course, s3):
    material = upload(teacher, course["id"]).json()

    (key,) = keys(s3)
    assert key.endswith(".pdf")
    got = teacher.get(f"/api/courses/{course['id']}/materials/{material['id']}").json()
    assert got["status"] == "ready"
    assert count_chunks(material["id"]) == 2
    assert list(get_settings().upload_dir.glob("*.part")) == []  # staging file removed


def test_student_opens_the_pdf_from_the_bucket(teacher, enrolled_student, course, s3):
    material_id = upload(teacher, course["id"]).json()["id"]

    response = enrolled_student.get(f"/api/courses/{course['id']}/materials/{material_id}/file")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("inline")
    assert response.content == PDF


def test_mongolian_docx_name_is_kept_for_download(teacher, course, s3):
    material_id = upload(teacher, course["id"], name="Лекц 1.docx", data=DOCX, mime=DOCX_MIME)
    material_id = material_id.json()["id"]

    response = teacher.get(f"/api/courses/{course['id']}/materials/{material_id}/file")

    assert response.headers["content-disposition"].startswith("attachment; filename*=utf-8''")
    assert response.content == DOCX


def test_missing_object_is_404(teacher, course, s3):
    material_id = upload(teacher, course["id"]).json()["id"]
    s3.delete_object(Bucket=BUCKET, Key=next(iter(keys(s3))))

    response = teacher.get(f"/api/courses/{course['id']}/materials/{material_id}/file")

    assert response.status_code == 404
    assert response.json()["detail"] == "material_not_found"


def test_rejected_upload_leaves_nothing_in_the_bucket(teacher, course, s3):
    upload(teacher, course["id"])
    response = upload(teacher, course["id"])  # same file again

    assert response.status_code == 409
    assert len(keys(s3)) == 1


def test_deleting_material_and_course_removes_objects(teacher, course, s3):
    first = upload(teacher, course["id"]).json()["id"]
    upload(teacher, course["id"], name="b.docx", data=DOCX, mime=DOCX_MIME)

    teacher.delete(f"/api/courses/{course['id']}/materials/{first}")
    assert len(keys(s3)) == 1

    teacher.delete(f"/api/courses/{course['id']}")
    assert keys(s3) == set()
