from datetime import date
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from . import models, schemas
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="University Information System — Full-Stack App & REST API",
    description="Full-stack web application and REST API for managing students, teachers, departments, courses, enrollments, and academic performance.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {
        "project": "CW 04.12.2026",
        "message": "Welcome to the University Information System REST API",
        "docs_url": "/docs",
    }


@app.get("/api/info", tags=["System"])
def api_info():
    return {
        "project": "CW 04.12.2026",
        "version": "2.0.0",
        "message": "University Information System Full-Stack REST API",
        "docs_url": "/docs",
    }


@app.get("/stats/", tags=["System"])
def get_dashboard_stats(db: Session = Depends(get_db)):
    students_count = db.query(models.Student).count()
    teachers_count = db.query(models.Teacher).count()
    departments_count = db.query(models.Department).count()
    courses_count = db.query(models.Course).count()
    enrollments = db.query(models.Enrollment).all()

    completed = sum(1 for e in enrollments if e.status == schemas.EnrollmentStatus.COMPLETED.value)
    in_progress = sum(1 for e in enrollments if e.status == schemas.EnrollmentStatus.IN_PROGRESS.value)
    failed = sum(1 for e in enrollments if e.status == schemas.EnrollmentStatus.FAILED.value)
    grades = [e.grade for e in enrollments if e.grade is not None]
    avg_grade = round(sum(grades) / len(grades), 2) if grades else None

    return {
        "students": students_count,
        "teachers": teachers_count,
        "departments": departments_count,
        "courses": courses_count,
        "enrollments": len(enrollments),
        "completed_enrollments": completed,
        "in_progress_enrollments": in_progress,
        "failed_enrollments": failed,
        "overall_average_grade": avg_grade,
    }


@app.post("/seed/", status_code=status.HTTP_201_CREATED, tags=["System"])
def seed_demo_data(db: Session = Depends(get_db)):
    if db.query(models.Department).count() > 0:
        return {"seeded": False, "message": "Database already contains data."}

    cs = models.Department(
        name="Computer Science",
        description="Department of Software Engineering, Algorithms, and AI",
        building="Main Tech Building",
    )
    math = models.Department(
        name="Applied Mathematics",
        description="Department of Statistics and Mathematical Modeling",
        building="Science Hall B",
    )
    db.add_all([cs, math])
    db.commit()
    db.refresh(cs)
    db.refresh(math)

    t1 = models.Teacher(
        first_name="Alan",
        last_name="Turing",
        email="alan.turing@university.edu",
        specialization="Theoretical Computer Science",
        experience=15,
        department_id=cs.id,
    )
    t2 = models.Teacher(
        first_name="Grace",
        last_name="Hopper",
        email="grace.hopper@university.edu",
        specialization="Compilers & Distributed Systems",
        experience=20,
        department_id=cs.id,
    )
    db.add_all([t1, t2])
    db.commit()
    db.refresh(t1)
    db.refresh(t2)

    c1 = models.Course(
        name="Web Development with Python",
        description="REST APIs, FastAPI, ORM, and Full-Stack Web Apps",
        credits=5,
        teacher_id=t2.id,
        department_id=cs.id,
    )
    c2 = models.Course(
        name="Algorithms and Data Structures",
        description="Complexity analysis, graphs, and dynamic programming",
        credits=6,
        teacher_id=t1.id,
        department_id=cs.id,
    )
    c3 = models.Course(
        name="Linear Algebra",
        description="Vector spaces, matrices, and eigenvalues",
        credits=4,
        teacher_id=None,
        department_id=math.id,
    )
    db.add_all([c1, c2, c3])
    db.commit()
    db.refresh(c1)
    db.refresh(c2)
    db.refresh(c3)

    s1 = models.Student(
        first_name="Ada",
        last_name="Lovelace",
        email="ada.lovelace@student.edu",
        date_of_birth=date(2004, 12, 10),
        enrollment_date=date(2026, 9, 1),
    )
    s2 = models.Student(
        first_name="Linus",
        last_name="Torvalds",
        email="linus.torvalds@student.edu",
        date_of_birth=date(2003, 12, 28),
        enrollment_date=date(2026, 9, 1),
    )
    db.add_all([s1, s2])
    db.commit()
    db.refresh(s1)
    db.refresh(s2)

    e1 = models.Enrollment(student_id=s1.id, course_id=c1.id, grade=96.5, status="Completed")
    e2 = models.Enrollment(student_id=s1.id, course_id=c2.id, grade=88.0, status="In Progress")
    e3 = models.Enrollment(student_id=s2.id, course_id=c1.id, grade=91.0, status="In Progress")
    db.add_all([e1, e2, e3])
    db.commit()

    return {"seeded": True, "message": "Demo data created successfully."}


# 1. STUDENTS
@app.post("/students/", response_model=schemas.StudentResponse, status_code=status.HTTP_201_CREATED, tags=["Students"])
def create_student(student: schemas.StudentCreate, db: Session = Depends(get_db)):
    if db.query(models.Student).filter(models.Student.email == student.email).first():
        raise HTTPException(status_code=400, detail="Student with this email already exists.")
    db_student = models.Student(**student.model_dump())
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student


@app.get("/students/", response_model=List[schemas.StudentResponse], tags=["Students"])
def get_all_students(
    search: Optional[str] = Query(None, description="Search students by first name, last name, or email"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(models.Student)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (models.Student.first_name.ilike(pattern))
            | (models.Student.last_name.ilike(pattern))
            | (models.Student.email.ilike(pattern))
        )
    return query.offset(skip).limit(limit).all()


@app.get("/students/{student_id}", response_model=schemas.StudentResponse, tags=["Students"])
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    return student


@app.put("/students/{student_id}", response_model=schemas.StudentResponse, tags=["Students"])
def update_student(student_id: int, student_update: schemas.StudentUpdate, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    update_data = student_update.model_dump(exclude_unset=True)
    if "email" in update_data:
        duplicate = db.query(models.Student).filter(
            models.Student.email == update_data["email"],
            models.Student.id != student_id
        ).first()
        if duplicate:
            raise HTTPException(status_code=400, detail="Email is already in use by another student.")
    for key, value in update_data.items():
        setattr(student, key, value)
    db.commit()
    db.refresh(student)
    return student


@app.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Students"])
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    db.delete(student)
    db.commit()
    return None


@app.get("/students/{student_id}/courses", response_model=List[schemas.CourseResponse], tags=["Students"])
def get_student_courses(student_id: int, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    return [enrollment.course for enrollment in student.enrollments]


@app.get("/students/{student_id}/performance", response_model=schemas.StudentPerformanceResponse, tags=["Students"])
def get_student_performance(student_id: int, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    enrollments = student.enrollments
    course_items, graded_values = [], []
    completed_count = in_progress_count = failed_count = earned_credits = 0
    for enr in enrollments:
        course = enr.course
        if enr.status == schemas.EnrollmentStatus.COMPLETED.value:
            completed_count += 1
            earned_credits += course.credits
        elif enr.status == schemas.EnrollmentStatus.IN_PROGRESS.value:
            in_progress_count += 1
        elif enr.status == schemas.EnrollmentStatus.FAILED.value:
            failed_count += 1
        if enr.grade is not None:
            graded_values.append(enr.grade)
        course_items.append(
            schemas.CoursePerformanceItem(
                enrollment_id=enr.id,
                course_id=course.id,
                course_name=course.name,
                credits=course.credits,
                enrollment_date=enr.enrollment_date,
                grade=enr.grade,
                status=enr.status,
            )
        )
    avg_grade = round(sum(graded_values) / len(graded_values), 2) if graded_values else None
    return schemas.StudentPerformanceResponse(
        student_id=student.id,
        first_name=student.first_name,
        last_name=student.last_name,
        email=student.email,
        total_courses_enrolled=len(enrollments),
        completed_courses=completed_count,
        in_progress_courses=in_progress_count,
        failed_courses=failed_count,
        total_credits_earned=earned_credits,
        average_grade=avg_grade,
        courses=course_items,
    )


# 2. TEACHERS
@app.post("/teachers/", response_model=schemas.TeacherResponse, status_code=status.HTTP_201_CREATED, tags=["Teachers"])
def create_teacher(teacher: schemas.TeacherCreate, db: Session = Depends(get_db)):
    if db.query(models.Teacher).filter(models.Teacher.email == teacher.email).first():
        raise HTTPException(status_code=400, detail="Teacher with this email already exists.")
    if teacher.department_id is not None:
        if not db.query(models.Department).filter(models.Department.id == teacher.department_id).first():
            raise HTTPException(status_code=404, detail="Assigned department not found.")
    db_teacher = models.Teacher(**teacher.model_dump())
    db.add(db_teacher)
    db.commit()
    db.refresh(db_teacher)
    return db_teacher


@app.get("/teachers/", response_model=List[schemas.TeacherResponse], tags=["Teachers"])
def get_all_teachers(
    department_id: Optional[int] = Query(None, description="Filter teachers by department ID"),
    search: Optional[str] = Query(None, description="Search teachers by name or specialization"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(models.Teacher)
    if department_id is not None:
        query = query.filter(models.Teacher.department_id == department_id)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (models.Teacher.first_name.ilike(pattern))
            | (models.Teacher.last_name.ilike(pattern))
            | (models.Teacher.specialization.ilike(pattern))
        )
    return query.offset(skip).limit(limit).all()


@app.get("/teachers/{teacher_id}", response_model=schemas.TeacherResponse, tags=["Teachers"])
def get_teacher(teacher_id: int, db: Session = Depends(get_db)):
    teacher = db.query(models.Teacher).filter(models.Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found.")
    return teacher


@app.put("/teachers/{teacher_id}", response_model=schemas.TeacherResponse, tags=["Teachers"])
def update_teacher(teacher_id: int, teacher_update: schemas.TeacherUpdate, db: Session = Depends(get_db)):
    teacher = db.query(models.Teacher).filter(models.Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found.")
    update_data = teacher_update.model_dump(exclude_unset=True)
    if "email" in update_data:
        duplicate = db.query(models.Teacher).filter(
            models.Teacher.email == update_data["email"],
            models.Teacher.id != teacher_id
        ).first()
        if duplicate:
            raise HTTPException(status_code=400, detail="Email is already in use by another teacher.")
    if "department_id" in update_data and update_data["department_id"] is not None:
        if not db.query(models.Department).filter(models.Department.id == update_data["department_id"]).first():
            raise HTTPException(status_code=404, detail="Assigned department not found.")
    for key, value in update_data.items():
        setattr(teacher, key, value)
    db.commit()
    db.refresh(teacher)
    return teacher


@app.delete("/teachers/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Teachers"])
def delete_teacher(teacher_id: int, db: Session = Depends(get_db)):
    teacher = db.query(models.Teacher).filter(models.Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found.")
    db.delete(teacher)
    db.commit()
    return None


@app.get("/teachers/{teacher_id}/courses", response_model=List[schemas.CourseResponse], tags=["Teachers"])
def get_teacher_courses(teacher_id: int, db: Session = Depends(get_db)):
    teacher = db.query(models.Teacher).filter(models.Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found.")
    return teacher.courses


# 3. DEPARTMENTS
@app.post("/departments/", response_model=schemas.DepartmentResponse, status_code=status.HTTP_201_CREATED, tags=["Departments"])
def create_department(department: schemas.DepartmentCreate, db: Session = Depends(get_db)):
    if db.query(models.Department).filter(models.Department.name == department.name).first():
        raise HTTPException(status_code=400, detail="Department with this name already exists.")
    db_dept = models.Department(**department.model_dump())
    db.add(db_dept)
    db.commit()
    db.refresh(db_dept)
    return db_dept


@app.get("/departments/", response_model=List[schemas.DepartmentResponse], tags=["Departments"])
def get_all_departments(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Department).offset(skip).limit(limit).all()


@app.get("/departments/{department_id}", response_model=schemas.DepartmentResponse, tags=["Departments"])
def get_department(department_id: int, db: Session = Depends(get_db)):
    dept = db.query(models.Department).filter(models.Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    return dept


@app.put("/departments/{department_id}", response_model=schemas.DepartmentResponse, tags=["Departments"])
def update_department(department_id: int, dept_update: schemas.DepartmentUpdate, db: Session = Depends(get_db)):
    dept = db.query(models.Department).filter(models.Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    update_data = dept_update.model_dump(exclude_unset=True)
    if "name" in update_data:
        duplicate = db.query(models.Department).filter(
            models.Department.name == update_data["name"],
            models.Department.id != department_id
        ).first()
        if duplicate:
            raise HTTPException(status_code=400, detail="Another department with this name already exists.")
    for key, value in update_data.items():
        setattr(dept, key, value)
    db.commit()
    db.refresh(dept)
    return dept


@app.delete("/departments/{department_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Departments"])
def delete_department(department_id: int, db: Session = Depends(get_db)):
    dept = db.query(models.Department).filter(models.Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    db.delete(dept)
    db.commit()
    return None


@app.get("/departments/{department_id}/teachers", response_model=List[schemas.TeacherResponse], tags=["Departments"])
def get_department_teachers(department_id: int, db: Session = Depends(get_db)):
    dept = db.query(models.Department).filter(models.Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    return dept.teachers


# 4. COURSES
@app.post("/courses/", response_model=schemas.CourseResponse, status_code=status.HTTP_201_CREATED, tags=["Courses"])
def create_course(course: schemas.CourseCreate, db: Session = Depends(get_db)):
    if not db.query(models.Department).filter(models.Department.id == course.department_id).first():
        raise HTTPException(status_code=404, detail="Department not found.")
    if course.teacher_id is not None:
        if not db.query(models.Teacher).filter(models.Teacher.id == course.teacher_id).first():
            raise HTTPException(status_code=404, detail="Teacher not found.")
    db_course = models.Course(**course.model_dump())
    db.add(db_course)
    db.commit()
    db.refresh(db_course)
    return db_course


@app.get("/courses/", response_model=List[schemas.CourseResponse], tags=["Courses"])
def get_courses(
    department_id: Optional[int] = Query(None, description="Filter courses by department ID"),
    search: Optional[str] = Query(None, description="Search courses by name (case-insensitive substring match)"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(models.Course)
    if department_id is not None:
        query = query.filter(models.Course.department_id == department_id)
    if search:
        query = query.filter(models.Course.name.ilike(f"%{search}%"))
    return query.offset(skip).limit(limit).all()


@app.get("/courses/{course_id}", response_model=schemas.CourseResponse, tags=["Courses"])
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    return course


@app.put("/courses/{course_id}", response_model=schemas.CourseResponse, tags=["Courses"])
def update_course(course_id: int, course_update: schemas.CourseUpdate, db: Session = Depends(get_db)):
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    update_data = course_update.model_dump(exclude_unset=True)
    if "department_id" in update_data:
        if not db.query(models.Department).filter(models.Department.id == update_data["department_id"]).first():
            raise HTTPException(status_code=404, detail="Department not found.")
    if "teacher_id" in update_data and update_data["teacher_id"] is not None:
        if not db.query(models.Teacher).filter(models.Teacher.id == update_data["teacher_id"]).first():
            raise HTTPException(status_code=404, detail="Teacher not found.")
    for key, value in update_data.items():
        setattr(course, key, value)
    db.commit()
    db.refresh(course)
    return course


@app.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Courses"])
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    db.delete(course)
    db.commit()
    return None


@app.get("/courses/{course_id}/students", response_model=List[schemas.StudentResponse], tags=["Courses"])
def get_course_students(course_id: int, db: Session = Depends(get_db)):
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    return [enrollment.student for enrollment in course.enrollments]


# 5. ENROLLMENTS
@app.post("/enrollments/", response_model=schemas.EnrollmentResponse, status_code=status.HTTP_201_CREATED, tags=["Enrollments"])
def enroll_student(enrollment: schemas.EnrollmentCreate, db: Session = Depends(get_db)):
    if not db.query(models.Student).filter(models.Student.id == enrollment.student_id).first():
        raise HTTPException(status_code=404, detail="Student not found.")
    if not db.query(models.Course).filter(models.Course.id == enrollment.course_id).first():
        raise HTTPException(status_code=404, detail="Course not found.")
    existing = db.query(models.Enrollment).filter(
        models.Enrollment.student_id == enrollment.student_id,
        models.Enrollment.course_id == enrollment.course_id
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student is already enrolled in this course.")
    db_enrollment = models.Enrollment(
        student_id=enrollment.student_id,
        course_id=enrollment.course_id,
        enrollment_date=enrollment.enrollment_date,
        grade=enrollment.grade,
        status=enrollment.status.value,
    )
    db.add(db_enrollment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student is already enrolled in this course.")
    db.refresh(db_enrollment)
    return db_enrollment


@app.get("/enrollments/", response_model=List[schemas.EnrollmentResponse], tags=["Enrollments"])
def get_all_enrollments(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(models.Enrollment).offset(skip).limit(limit).all()


@app.get("/enrollments/{enrollment_id}", response_model=schemas.EnrollmentResponse, tags=["Enrollments"])
def get_enrollment(enrollment_id: int, db: Session = Depends(get_db)):
    enrollment = db.query(models.Enrollment).filter(models.Enrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment record not found.")
    return enrollment


@app.patch("/enrollments/{enrollment_id}/grade", response_model=schemas.EnrollmentResponse, tags=["Enrollments"])
def set_enrollment_grade(enrollment_id: int, grade_data: schemas.EnrollmentGradeUpdate, db: Session = Depends(get_db)):
    enrollment = db.query(models.Enrollment).filter(models.Enrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment record not found.")
    enrollment.grade = grade_data.grade
    db.commit()
    db.refresh(enrollment)
    return enrollment


@app.patch("/enrollments/{enrollment_id}/status", response_model=schemas.EnrollmentResponse, tags=["Enrollments"])
def update_enrollment_status(enrollment_id: int, status_data: schemas.EnrollmentStatusUpdate, db: Session = Depends(get_db)):
    enrollment = db.query(models.Enrollment).filter(models.Enrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment record not found.")
    enrollment.status = status_data.status.value
    db.commit()
    db.refresh(enrollment)
    return enrollment


@app.put("/enrollments/{enrollment_id}", response_model=schemas.EnrollmentResponse, tags=["Enrollments"])
def update_enrollment(enrollment_id: int, update_data: schemas.EnrollmentUpdate, db: Session = Depends(get_db)):
    enrollment = db.query(models.Enrollment).filter(models.Enrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment record not found.")
    data = update_data.model_dump(exclude_unset=True)
    if "grade" in data:
        enrollment.grade = data["grade"]
    if "status" in data and data["status"] is not None:
        enrollment.status = data["status"].value
    db.commit()
    db.refresh(enrollment)
    return enrollment


@app.delete("/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Enrollments"])
def delete_enrollment(enrollment_id: int, db: Session = Depends(get_db)):
    enrollment = db.query(models.Enrollment).filter(models.Enrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment record not found.")
    db.delete(enrollment)
    db.commit()
    return None
