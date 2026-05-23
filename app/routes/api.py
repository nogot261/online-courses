from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Answer, Course, Enrollment, Grade, Material, Notification, Section, Task
from app.schemas import AnswerCreate, CourseCreate, GradeCreate, MaterialCreate, SectionCreate, TaskCreate
from app.security import require_role, require_user

router = APIRouter(prefix="/api", tags=["api"])


def course_to_dict(course: Course) -> dict:
    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "status": course.status,
        "teacher_id": course.teacher_id,
        "teacher": course.teacher.full_name if course.teacher else None,
    }


@router.get("/courses")
def list_courses(db: Session = Depends(get_db)) -> list[dict]:
    courses = db.query(Course).options(joinedload(Course.teacher)).order_by(Course.id).all()
    return [course_to_dict(course) for course in courses]


@router.get("/courses/{course_id}")
def get_course(course_id: int, db: Session = Depends(get_db)) -> dict:
    course = db.query(Course).options(joinedload(Course.teacher)).filter(Course.id == course_id).first()
    if course is None:
        raise HTTPException(status_code=404, detail="Курс не найден")
    data = course_to_dict(course)
    data["sections"] = [
        {
            "id": section.id,
            "title": section.title,
            "order_index": section.order_index,
            "materials": [
                {"id": material.id, "title": material.title, "type": material.material_type, "url": material.url}
                for material in section.materials
            ],
        }
        for section in sorted(course.sections, key=lambda item: item.order_index)
    ]
    data["tasks"] = [{"id": task.id, "title": task.title, "due_date": task.due_date} for task in course.tasks]
    return data


@router.post("/courses", status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    require_role(user, {"teacher", "admin"})
    course = Course(
        teacher_id=user.id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course_to_dict(course)


@router.post("/courses/{course_id}/enroll", status_code=status.HTTP_201_CREATED)
def enroll(course_id: int, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Курс не найден")
    existing = db.query(Enrollment).filter_by(user_id=user.id, course_id=course_id).first()
    if existing:
        return {"status": "already_enrolled", "course_id": course_id}
    db.add(Enrollment(user_id=user.id, course_id=course_id))
    db.add(Notification(user_id=user.id, text=f"Вы записаны на курс «{course.title}»."))
    db.commit()
    return {"status": "enrolled", "course_id": course_id}


@router.post("/courses/{course_id}/sections", status_code=status.HTTP_201_CREATED)
def create_section(course_id: int, payload: SectionCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    require_role(user, {"teacher", "admin"})
    if db.get(Course, course_id) is None:
        raise HTTPException(status_code=404, detail="Курс не найден")
    section = Section(course_id=course_id, title=payload.title, order_index=payload.order_index)
    db.add(section)
    db.commit()
    db.refresh(section)
    return {"id": section.id, "course_id": section.course_id, "title": section.title, "order_index": section.order_index}


@router.post("/sections/{section_id}/materials", status_code=status.HTTP_201_CREATED)
def create_material(section_id: int, payload: MaterialCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    require_role(user, {"teacher", "admin"})
    if db.get(Section, section_id) is None:
        raise HTTPException(status_code=404, detail="Раздел не найден")
    material = Material(
        section_id=section_id,
        title=payload.title,
        material_type=payload.material_type,
        content=payload.content,
        url=payload.url,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return {"id": material.id, "section_id": material.section_id, "title": material.title}


@router.post("/courses/{course_id}/tasks", status_code=status.HTTP_201_CREATED)
def create_task(course_id: int, payload: TaskCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    require_role(user, {"teacher", "admin"})
    if db.get(Course, course_id) is None:
        raise HTTPException(status_code=404, detail="Курс не найден")
    task = Task(course_id=course_id, title=payload.title, description=payload.description, due_date=payload.due_date)
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"id": task.id, "course_id": task.course_id, "title": task.title, "due_date": task.due_date}


@router.post("/tasks/{task_id}/answers", status_code=status.HTTP_201_CREATED)
def submit_answer(task_id: int, payload: AnswerCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    if db.get(Task, task_id) is None:
        raise HTTPException(status_code=404, detail="Задание не найдено")
    answer = Answer(task_id=task_id, student_id=user.id, text=payload.text)
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return {"id": answer.id, "task_id": answer.task_id, "student_id": answer.student_id, "text": answer.text}


@router.post("/answers/{answer_id}/grades", status_code=status.HTTP_201_CREATED)
def grade_answer(answer_id: int, payload: GradeCreate, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    require_role(user, {"teacher", "admin"})
    if db.get(Answer, answer_id) is None:
        raise HTTPException(status_code=404, detail="Ответ не найден")
    existing = db.query(Grade).filter_by(answer_id=answer_id).first()
    if existing:
        existing.score = payload.score
        existing.comment = payload.comment
        grade = existing
    else:
        grade = Grade(answer_id=answer_id, score=payload.score, comment=payload.comment)
        db.add(grade)
    db.commit()
    db.refresh(grade)
    return {"id": grade.id, "answer_id": grade.answer_id, "score": grade.score, "comment": grade.comment}


@router.get("/notifications")
def list_notifications(request: Request, db: Session = Depends(get_db)) -> list[dict]:
    user = require_user(request, db)
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return [{"id": row.id, "text": row.text, "status": row.status, "created_at": row.created_at.isoformat()} for row in rows]


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, request: Request, db: Session = Depends(get_db)) -> dict:
    user = require_user(request, db)
    notification = db.get(Notification, notification_id)
    if notification is None or notification.user_id != user.id:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")
    notification.status = "read"
    db.commit()
    return {"status": "read", "id": notification.id}
