from datetime import date, datetime
import uuid

from pydantic import BaseModel, Field


class AcademicYearCreate(BaseModel):
    name: str = Field(min_length=4, max_length=32)
    start_date: date | None = None
    end_date: date | None = None
    is_active: bool = True


class AcademicYearRead(AcademicYearCreate):
    id: uuid.UUID
    created_at: datetime


class AcademicProgramCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None
    is_active: bool = True


class AcademicProgramRead(AcademicProgramCreate):
    id: uuid.UUID
    created_at: datetime


class AcademicClassCreate(BaseModel):
    academic_year_id: uuid.UUID
    academic_program_id: uuid.UUID
    study_year: str = Field(min_length=1, max_length=64)
    class_name: str = Field(min_length=1, max_length=120)
    section: str | None = Field(default=None, max_length=64)
    group_name: str | None = Field(default=None, max_length=64)


class AcademicClassRead(AcademicClassCreate):
    id: uuid.UUID
    created_at: datetime


class AcademicPeriodCreate(BaseModel):
    academic_year_id: uuid.UUID
    academic_program_id: uuid.UUID
    study_year: str = Field(min_length=1, max_length=64)
    code: str = Field(min_length=1, max_length=32)
    label: str = Field(min_length=1, max_length=120)
    sequence_number: int = Field(default=1, ge=1)
    is_active: bool = True


class AcademicPeriodRead(AcademicPeriodCreate):
    id: uuid.UUID


class ExaminationSessionCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=1, max_length=32)
    description: str | None = None
    is_active: bool = True


class ExaminationSessionRead(ExaminationSessionCreate):
    id: uuid.UUID


class CourseCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    code: str | None = Field(default=None, max_length=64)
    description: str | None = None
    is_active: bool = True


class CourseRead(CourseCreate):
    id: uuid.UUID


class ClassCourseCreate(BaseModel):
    academic_class_id: uuid.UUID
    academic_period_id: uuid.UUID
    course_id: uuid.UUID
    coefficient: float = Field(default=1.0, gt=0)
    credit_value: float = Field(default=0.0, ge=0)
    display_order: int = Field(default=0, ge=0)


class ClassCourseRead(ClassCourseCreate):
    id: uuid.UUID


class EnrollmentCreate(BaseModel):
    student_id: uuid.UUID
    academic_class_id: uuid.UUID
    enrollment_status: str = Field(default="active", max_length=32)


class EnrollmentRead(EnrollmentCreate):
    id: uuid.UUID
    enrolled_at: datetime
