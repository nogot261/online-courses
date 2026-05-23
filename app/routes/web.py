from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Answer, Course, Enrollment, Grade, Material, Notification, Section, Task, User
from app.security import current_user_from_request, verify_password

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory="app/templates")


def render(request: Request, name: str, context: dict, db: Session) -> HTMLResponse:
    context = {**context, "request": request, "user": current_user_from_request(request, db)}
    return templates.TemplateResponse(name, context)


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


@router.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    user = current_user_from_request(request, db)
    if not user:
        return redirect("/login")
    enrollments = (
        db.query(Enrollment)
        .options(joinedload(Enrollment.course))
        .filter(Enrollment.user_id == user.id)
        .order_by(Enrollment.id.desc())
        .all()
    )
    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(5)
        .all()
    )
    return render(request, "dashboard.html", {"enrollments": enrollments, "notifications": notifications}, db)


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request, db: Session = Depends(get_db)):
    return render(request, "login.html", {"error": None}, db)


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if user is None or not verify_password(password, user.hashed_password):
        return render(request, "login.html", {"error": "Неверный email или пароль"}, db)
    request.session["user_id"] = user.id
    return redirect("/")


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return redirect("/login")


@router.get("/courses", response_class=HTMLResponse)
def courses(request: Request, db: Session = Depends(get_db)):
    user = current_user_from_request(request, db)
    if not user:
        return redirect("/login")
    items = db.query(Course).options(joinedload(Course.teacher)).order_by(Course.id.desc()).all()
    enrolled_ids = {row.course_id for row in db.query(Enrollment).filter(Enrollment.user_id == user.id).all()}
    return render(request, "courses.html", {"courses": items, "enrolled_ids": enrolled_ids}, db)


@router.post("/courses/create")
def create_course_web(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    status: str = Form("published"),
    db: Session = Depends(get_db),
):
    user = current_user_from_request(request, db)
    if not user or user.role not in {"teacher", "admin"}:
        return redirect("/login")
    db.add(Course(teacher_id=user.id, title=title, description=description, status=status))
    db.commit()
    return redirect("/courses")


@router.post("/courses/{course_id}/enroll")
def enroll_web(course_id: int, request: Request, db: Session = Depends(get_db)):
    user = current_user_from_request(request, db)
    if not user:
        return redirect("/login")
    course = db.get(Course, course_id)
    existing = db.query(Enrollment).filter_by(user_id=user.id, course_id=course_id).first()
    if course and not existing:
        db.add(Enrollment(user_id=user.id, course_id=course_id))
        db.add(Notification(user_id=user.id, text=f"Вы записаны на курс «{course.title}»."))
        db.commit()
    return redirect(f"/courses/{course_id}")


@router.get("/courses/{course_id}", response_class=HTMLResponse)
def course_detail(course_id: int, request: Request, db: Session = Depends(get_db)):
    user = current_user_from_request(request, db)
    if not user:
        return redirect("/login")
    course = db.query(Course).options(joinedload(Course.teacher)).filter(Course.id == course_id).first()
    if not course:
        return render(request, "not_found.html", {"message": "Курс не найден"}, db)
    sections = db.query(Section).filter(Section.course_id == course_id).order_by(Section.order_index).all()
    tasks = db.query(Task).filter(Task.course_id == course_id).order_by(Task.id).all()
    is_enrolled = db.query(Enrollment).filter_by(user_id=user.id, course_id=course_id).first() is not None
    return render(request, "course_detail.html", {"course": course, "sections": sections, "tasks": tasks, "is_enrolled": is_enrolled}, db)


@router.post("/courses/{course_id}/sections/create")
def create_section_web(
    course_id: int,
    request: Request,
    title: str = Form(...),
    order_index: int = Form(1),
    db: Session = Depends(get_db),
):
    user = current_user_from_request(request, db)
    if user and user.role in {"teacher", "admin"}:
        db.add(Section(course_id=course_id, title=title, order_index=order_index))
        db.commit()
    return redirect(f"/courses/{course_id}")


@router.post("/sections/{section_id}/materials/create")
def create_material_web(
    section_id: int,
    request: Request,
    title: str = Form(...),
    material_type: str = Form("text"),
    content: str = Form(""),
    url: str = Form(""),
    db: Session = Depends(get_db),
):
    user = current_user_from_request(request, db)
    section = db.get(Section, section_id)
    if user and section and user.role in {"teacher", "admin"}:
        db.add(Material(section_id=section_id, title=title, material_type=material_type, content=content, url=url))
        db.commit()
        return redirect(f"/courses/{section.course_id}")
    return redirect("/courses")


@router.post("/courses/{course_id}/tasks/create")
def create_task_web(
    course_id: int,
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    due_date: str = Form(""),
    db: Session = Depends(get_db),
):
    user = current_user_from_request(request, db)
    if user and user.role in {"teacher", "admin"}:
        db.add(Task(course_id=course_id, title=title, description=description, due_date=due_date))
        db.commit()
    return redirect(f"/courses/{course_id}")


@router.get("/tasks/{task_id}", response_class=HTMLResponse)
def task_detail(task_id: int, request: Request, db: Session = Depends(get_db)):
    user = current_user_from_request(request, db)
    if not user:
        return redirect("/login")
    task = db.get(Task, task_id)
    if not task:
        return render(request, "not_found.html", {"message": "Задание не найдено"}, db)
    answers = db.query(Answer).options(joinedload(Answer.student), joinedload(Answer.grade)).filter(Answer.task_id == task_id).order_by(Answer.submitted_at.desc()).all()
    return render(request, "task_detail.html", {"task": task, "answers": answers}, db)


@router.post("/tasks/{task_id}/answers/create")
def submit_answer_web(task_id: int, request: Request, text: str = Form(...), db: Session = Depends(get_db)):
    user = current_user_from_request(request, db)
    if user:
        db.add(Answer(task_id=task_id, student_id=user.id, text=text))
        db.commit()
    return redirect(f"/tasks/{task_id}")


@router.post("/answers/{answer_id}/grade")
def grade_answer_web(
    answer_id: int,
    request: Request,
    score: float = Form(...),
    comment: str = Form(""),
    db: Session = Depends(get_db),
):
    user = current_user_from_request(request, db)
    answer = db.get(Answer, answer_id)
    if user and user.role in {"teacher", "admin"} and answer:
        grade = db.query(Grade).filter_by(answer_id=answer_id).first()
        if grade:
            grade.score = score
            grade.comment = comment
        else:
            db.add(Grade(answer_id=answer_id, score=score, comment=comment))
        db.commit()
        return redirect(f"/tasks/{answer.task_id}")
    return redirect("/courses")
