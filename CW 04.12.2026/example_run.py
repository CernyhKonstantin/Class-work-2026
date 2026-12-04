"""
Example Run Script for CW 04.12.2026 - University Information System REST API
Demonstrates all CRUD operations, filtering, searching, duplicate prevention,
grading, status transitions, and student academic performance tracking.
"""

import json
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

# Reset database for a clean demonstration run
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

client = TestClient(app)


def print_step(title: str, response=None):
    print("=" * 75)
    print(f"STEP: {title}")
    if response is not None:
        print(f"HTTP Status: {response.status_code}")
        if response.status_code != 204 and response.text:
            print(json.dumps(response.json(), indent=2))
    print("=" * 75 + "\n")


def run_demo():
    # 1. Create Departments
    r = client.post("/departments/", json={
        "name": "Computer Science",
        "description": "Department of Software Engineering, Algorithms, and AI",
        "building": "Main Tech Building"
    })
    assert r.status_code == 201
    dept_cs = r.json()
    print_step("1. Create Department (Computer Science)", r)

    r = client.post("/departments/", json={
        "name": "Applied Mathematics",
        "description": "Department of Statistics and Mathematical Modeling",
        "building": "Science Hall B"
    })
    assert r.status_code == 201
    dept_math = r.json()
    print_step("2. Create Department (Applied Mathematics)", r)

    # 2. Create Teachers (linked to Departments)
    r = client.post("/teachers/", json={
        "first_name": "Alan",
        "last_name": "Turing",
        "email": "alan.turing@university.edu",
        "specialization": "Theoretical Computer Science",
        "experience": 15,
        "department_id": dept_cs["id"]
    })
    assert r.status_code == 201
    teacher_turing = r.json()
    print_step("3. Create Teacher (Alan Turing -> CS Dept)", r)

    r = client.post("/teachers/", json={
        "first_name": "Grace",
        "last_name": "Hopper",
        "email": "grace.hopper@university.edu",
        "specialization": "Compilers & Distributed Systems",
        "experience": 20,
        "department_id": dept_cs["id"]
    })
    assert r.status_code == 201
    teacher_hopper = r.json()
    print_step("4. Create Teacher (Grace Hopper -> CS Dept)", r)

    # View Teachers of a Department
    r = client.get(f"/departments/{dept_cs['id']}/teachers")
    assert r.status_code == 200
    assert len(r.json()) == 2
    print_step("5. View All Teachers in Computer Science Department", r)

    # 3. Create Courses
    r = client.post("/courses/", json={
        "name": "Web Development with Python",
        "description": "REST APIs, FastAPI, ORM, and Databases",
        "credits": 5,
        "teacher_id": teacher_hopper["id"],
        "department_id": dept_cs["id"]
    })
    assert r.status_code == 201
    course_web = r.json()
    print_step("6. Create Course (Web Development with Python)", r)

    r = client.post("/courses/", json={
        "name": "Algorithms and Data Structures",
        "description": "Complexity analysis, graphs, and dynamic programming",
        "credits": 6,
        "teacher_id": teacher_turing["id"],
        "department_id": dept_cs["id"]
    })
    assert r.status_code == 201
    course_algo = r.json()
    print_step("7. Create Course (Algorithms and Data Structures)", r)

    r = client.post("/courses/", json={
        "name": "Linear Algebra",
        "description": "Vector spaces, matrices, and eigenvalues",
        "credits": 4,
        "teacher_id": None,
        "department_id": dept_math["id"]
    })
    assert r.status_code == 201
    course_math = r.json()
    print_step("8. Create Course (Linear Algebra -> Math Dept)", r)

    # Filter Courses by Department & Search by Name
    r = client.get(f"/courses/?department_id={dept_cs['id']}")
    assert r.status_code == 200 and len(r.json()) == 2
    print_step("9. Filter Courses by Computer Science Department", r)

    r = client.get("/courses/?search=Python")
    assert r.status_code == 200 and len(r.json()) == 1
    print_step("10. Search Courses by Name ('Python')", r)

    # View Courses taught by a Teacher
    r = client.get(f"/teachers/{teacher_hopper['id']}/courses")
    assert r.status_code == 200 and len(r.json()) == 1
    print_step("11. View Courses Taught by Grace Hopper", r)

    # 4. Create Students
    r = client.post("/students/", json={
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada.lovelace@student.edu",
        "date_of_birth": "2004-12-10",
        "enrollment_date": "2026-09-01"
    })
    assert r.status_code == 201
    student_ada = r.json()
    print_step("12. Create Student (Ada Lovelace)", r)

    r = client.post("/students/", json={
        "first_name": "Linus",
        "last_name": "Torvalds",
        "email": "linus.torvalds@student.edu",
        "date_of_birth": "2003-12-28",
        "enrollment_date": "2026-09-01"
    })
    assert r.status_code == 201
    student_linus = r.json()
    print_step("13. Create Student (Linus Torvalds)", r)

    # 5. Enroll Students in Courses
    r = client.post("/enrollments/", json={
        "student_id": student_ada["id"],
        "course_id": course_web["id"]
    })
    assert r.status_code == 201
    enr_1 = r.json()
    print_step("14. Enroll Ada Lovelace in Web Development with Python", r)

    r = client.post("/enrollments/", json={
        "student_id": student_ada["id"],
        "course_id": course_algo["id"]
    })
    assert r.status_code == 201
    enr_2 = r.json()
    print_step("15. Enroll Ada Lovelace in Algorithms and Data Structures", r)

    r = client.post("/enrollments/", json={
        "student_id": student_linus["id"],
        "course_id": course_web["id"]
    })
    assert r.status_code == 201
    enr_3 = r.json()
    print_step("16. Enroll Linus Torvalds in Web Development with Python", r)

    # Attempt Duplicate Enrollment (Must Fail with 409 Conflict)
    r = client.post("/enrollments/", json={
        "student_id": student_ada["id"],
        "course_id": course_web["id"]
    })
    assert r.status_code == 409
    print_step("17. Attempt Duplicate Enrollment (Expected 409 Conflict)", r)

    # View Students enrolled in a Course
    r = client.get(f"/courses/{course_web['id']}/students")
    assert r.status_code == 200 and len(r.json()) == 2
    print_step("18. View Students Enrolled in Web Development with Python", r)

    # View Courses of a Student
    r = client.get(f"/students/{student_ada['id']}/courses")
    assert r.status_code == 200 and len(r.json()) == 2
    print_step("19. View Courses Enrolled by Ada Lovelace", r)

    # 6. Set Grades & Change Enrollment Status
    r = client.patch(f"/enrollments/{enr_1['id']}/grade", json={"grade": 96.5})
    assert r.status_code == 200
    print_step("20. Set Grade (96.5) for Ada in Web Development", r)

    r = client.patch(f"/enrollments/{enr_1['id']}/status", json={"status": "Completed"})
    assert r.status_code == 200
    print_step("21. Update Status to 'Completed' for Ada in Web Development", r)

    r = client.patch(f"/enrollments/{enr_2['id']}/grade", json={"grade": 88.0})
    assert r.status_code == 200
    print_step("22. Set Grade (88.0) for Ada in Algorithms (Status stays 'In Progress')", r)

    # 7. View Student Academic Performance
    r = client.get(f"/students/{student_ada['id']}/performance")
    assert r.status_code == 200
    print_step("23. View Ada Lovelace's Academic Performance Summary", r)

    # 8. Update & Delete Operations Verification
    r = client.put(f"/students/{student_linus['id']}", json={"last_name": "Benedict Torvalds"})
    assert r.status_code == 200
    print_step("24. Update Linus Torvalds's Information", r)

    r = client.delete(f"/enrollments/{enr_3['id']}")
    assert r.status_code == 204
    print_step("25. Delete Linus's Enrollment Record", r)

    print("ALL END-TO-END CHECKS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_demo()
