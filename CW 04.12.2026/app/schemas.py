from datetime import date
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class EnrollmentStatus(str, Enum):
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    FAILED = "Failed"


# --- Department Schemas ---
class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150, examples=["Computer Science"])
    description: Optional[str] = Field(None, max_length=500, examples=["Department of Software Engineering and AI"])
    building: str = Field(..., min_length=1, max_length=100, examples=["Building A"])


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=500)
    building: Optional[str] = Field(None, min_length=1, max_length=100)


class DepartmentResponse(DepartmentBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# --- Teacher Schemas ---
class TeacherBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100, examples=["Alan"])
    last_name: str = Field(..., min_length=1, max_length=100, examples=["Turing"])
    email: EmailStr = Field(..., examples=["alan.turing@university.edu"])
    specialization: str = Field(..., min_length=2, max_length=150, examples=["Algorithms & Cryptography"])
    experience: int = Field(..., ge=0, le=70, examples=[12])
    department_id: Optional[int] = Field(None, examples=[1])


class TeacherCreate(TeacherBase):
    pass


class TeacherUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    specialization: Optional[str] = Field(None, min_length=2, max_length=150)
    experience: Optional[int] = Field(None, ge=0, le=70)
    department_id: Optional[int] = None


class TeacherResponse(TeacherBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# --- Student Schemas ---
class StudentBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100, examples=["Ada"])
    last_name: str = Field(..., min_length=1, max_length=100, examples=["Lovelace"])
    email: EmailStr = Field(..., examples=["ada.lovelace@university.edu"])
    date_of_birth: date = Field(..., examples=["2004-05-14"])
    enrollment_date: Optional[date] = Field(default_factory=date.today, examples=["2026-09-01"])


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    date_of_birth: Optional[date] = None
    enrollment_date: Optional[date] = None


class StudentResponse(StudentBase):
    id: int
    enrollment_date: date
    model_config = ConfigDict(from_attributes=True)


# --- Course Schemas ---
class CourseBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, examples=["Web Development with Python"])
    description: Optional[str] = Field(None, max_length=1000, examples=["Building REST APIs with FastAPI and SQLAlchemy"])
    credits: int = Field(..., ge=1, le=30, examples=[5])
    teacher_id: Optional[int] = Field(None, examples=[1])
    department_id: int = Field(..., examples=[1])


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    credits: Optional[int] = Field(None, ge=1, le=30)
    teacher_id: Optional[int] = None
    department_id: Optional[int] = None


class CourseResponse(CourseBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# --- Enrollment Schemas ---
class EnrollmentCreate(BaseModel):
    student_id: int = Field(..., examples=[1])
    course_id: int = Field(..., examples=[1])
    enrollment_date: Optional[date] = Field(default_factory=date.today)
    grade: Optional[float] = Field(None, ge=0.0, le=100.0, examples=[95.5])
    status: EnrollmentStatus = Field(default=EnrollmentStatus.IN_PROGRESS)


class EnrollmentGradeUpdate(BaseModel):
    grade: float = Field(..., ge=0.0, le=100.0, examples=[92.0])


class EnrollmentStatusUpdate(BaseModel):
    status: EnrollmentStatus = Field(..., examples=[EnrollmentStatus.COMPLETED])


class EnrollmentUpdate(BaseModel):
    grade: Optional[float] = Field(None, ge=0.0, le=100.0)
    status: Optional[EnrollmentStatus] = None


class EnrollmentResponse(BaseModel):
    id: int
    student_id: int
    course_id: int
    enrollment_date: date
    grade: Optional[float] = None
    status: str
    model_config = ConfigDict(from_attributes=True)


# --- Student Performance / Academic Record Schemas ---
class CoursePerformanceItem(BaseModel):
    enrollment_id: int
    course_id: int
    course_name: str
    credits: int
    enrollment_date: date
    grade: Optional[float]
    status: str


class StudentPerformanceResponse(BaseModel):
    student_id: int
    first_name: str
    last_name: str
    email: EmailStr
    total_courses_enrolled: int
    completed_courses: int
    in_progress_courses: int
    failed_courses: int
    total_credits_earned: int
    average_grade: Optional[float]
    courses: List[CoursePerformanceItem]
