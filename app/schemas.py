from pydantic import BaseModel, Field


class CourseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = ""
    status: str = "draft"


class SectionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    order_index: int = 1


class MaterialCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    material_type: str = "text"
    content: str = ""
    url: str = ""


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = ""
    due_date: str = ""


class AnswerCreate(BaseModel):
    text: str = Field(min_length=1)


class GradeCreate(BaseModel):
    score: float = Field(ge=0, le=100)
    comment: str = ""
