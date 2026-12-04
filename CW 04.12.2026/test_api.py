import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_full_university_workflow():
    # Departments CRUD
    dept = client.post("/departments/", json={
        "name": "Engineering",
        "description": "Faculty of Engineering",
        "building": "Block C"
    }).json()
    assert dept["id"] == 1
    assert len(client.get("/departments/").json()) == 1

    upd_dept = client.put(f"/departments/{dept['id']}", json={"building": "Block D"}).json()
    assert upd_dept["building"] == "Block D"

    # Teachers CRUD
    teacher = client.post("/teachers/", json={
        "first_name": "Nikola",
        "last_name": "Tesla",
        "email": "nikola.tesla@university.edu",
        "specialization": "Electrical Engineering",
        "experience": 18,
        "department_id": dept["id"]
    }).json()
    assert len(client.get(f"/departments/{dept['id']}/teachers").json()) == 1

    # Courses CRUD, Filter & Search
    course = client.post("/courses/", json={
        "name": "Electromagnetism",
        "description": "Maxwell equations and field theory",
        "credits": 6,
        "teacher_id": teacher["id"],
        "department_id": dept["id"]
    }).json()
    assert len(client.get(f"/courses/?department_id={dept['id']}").json()) == 1
    assert len(client.get("/courses/?search=magnet").json()) == 1
    assert len(client.get(f"/teachers/{teacher['id']}/courses").json()) == 1

    # Students CRUD
    student = client.post("/students/", json={
        "first_name": "Marie",
        "last_name": "Curie",
        "email": "marie.curie@student.edu",
        "date_of_birth": "2002-11-07",
        "enrollment_date": "2026-09-01"
    }).json()
    assert client.get(f"/students/{student['id']}").status_code == 200

    # Enrollments & Duplicate Prevention
    enr = client.post("/enrollments/", json={
        "student_id": student["id"],
        "course_id": course["id"]
    }).json()
    assert enr["status"] == "In Progress"

    dup_resp = client.post("/enrollments/", json={
        "student_id": student["id"],
        "course_id": course["id"]
    })
    assert dup_resp.status_code == 409

    # Grades, Status & Performance
    client.patch(f"/enrollments/{enr['id']}/grade", json={"grade": 99.0})
    client.patch(f"/enrollments/{enr['id']}/status", json={"status": "Completed"})

    perf = client.get(f"/students/{student['id']}/performance").json()
    assert perf["completed_courses"] == 1
    assert perf["total_credits_earned"] == 6
    assert perf["average_grade"] == 99.0

    # Deletions
    assert client.delete(f"/enrollments/{enr['id']}").status_code == 204
    assert client.delete(f"/courses/{course['id']}").status_code == 204
    assert client.delete(f"/teachers/{teacher['id']}").status_code == 204
    assert client.delete(f"/departments/{dept['id']}").status_code == 204
    assert client.delete(f"/students/{student['id']}").status_code == 204
