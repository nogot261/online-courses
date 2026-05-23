from sqlalchemy.orm import Session

from app.models import Answer, Course, Enrollment, Material, Notification, Section, Task, User
from app.security import get_password_hash


def seed_demo_data(db: Session) -> None:
    """Создает демо-данные только при пустой базе."""
    if db.query(User).first():
        return

    admin = User(
        email="admin@example.com",
        full_name="Администратор системы",
        role="admin",
        hashed_password=get_password_hash("admin123"),
    )
    teacher = User(
        email="teacher@example.com",
        full_name="Иванова Мария Сергеевна",
        role="teacher",
        hashed_password=get_password_hash("teacher123"),
    )
    student = User(
        email="student@example.com",
        full_name="Петров Алексей Андреевич",
        role="student",
        hashed_password=get_password_hash("student123"),
    )
    db.add_all([admin, teacher, student])
    db.flush()

    course1 = Course(
        teacher_id=teacher.id,
        title="Основы программирования",
        description="Базовый курс по алгоритмизации и разработке простых программ.",
        status="published",
    )
    course2 = Course(
        teacher_id=teacher.id,
        title="Базы данных",
        description="Проектирование логической модели, SQL-запросы и основы нормализации.",
        status="published",
    )
    db.add_all([course1, course2])
    db.flush()

    s1 = Section(course_id=course1.id, title="Введение в Python", order_index=1)
    s2 = Section(course_id=course1.id, title="Условия и циклы", order_index=2)
    s3 = Section(course_id=course2.id, title="Логическое проектирование БД", order_index=1)
    db.add_all([s1, s2, s3])
    db.flush()

    db.add_all([
        Material(section_id=s1.id, title="Конспект: переменные и типы данных", material_type="text", content="Переменные используются для хранения данных в программе."),
        Material(section_id=s2.id, title="Видео: операторы ветвления", material_type="link", url="https://example.com/video-if"),
        Material(section_id=s3.id, title="Методические материалы по ER-моделированию", material_type="text", content="Сущности, атрибуты, первичные и внешние ключи."),
    ])

    task1 = Task(course_id=course1.id, title="Практическая работа №1", description="Написать программу, которая выводит приветствие пользователя.", due_date="2026-06-10")
    task2 = Task(course_id=course2.id, title="Практическая работа №2", description="Построить логическую модель данных для онлайн-курса.", due_date="2026-06-15")
    db.add_all([task1, task2])
    db.flush()

    db.add(Enrollment(user_id=student.id, course_id=course1.id))
    db.add(Enrollment(user_id=student.id, course_id=course2.id))
    db.add(Answer(task_id=task1.id, student_id=student.id, text="print('Здравствуйте!')"))
    db.add(Notification(user_id=student.id, text="Вы записаны на курс «Основы программирования»."))
    db.add(Notification(user_id=teacher.id, text="На курс «Основы программирования» записался новый студент."))
    db.commit()
