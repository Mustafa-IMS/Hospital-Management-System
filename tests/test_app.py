
import pytest

from app import create_app


@pytest.fixture()
def client(tmp_path):

    db_path = tmp_path / "test_hospital.db"

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE_PATH": str(db_path)
    })

    return app.test_client()


def test_dashboard_loads(client):

    response = client.get("/")

    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_patient_registration(client):

    response = client.post("/patients/add", data={
        "name": "Ali Khan",
        "age": "25",
        "gender": "Male",
        "phone": "03001234567",
        "address": "Peshawar"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Ali Khan" in response.data


def test_doctor_registration(client):

    response = client.post("/doctors/add", data={
        "name": "Dr. Ahmed",
        "specialization": "Cardiologist",
        "phone": "03001234567",
        "email": "ahmed@example.com"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Dr. Ahmed" in response.data


def test_appointment_booking(client):

    # First register a patient
    client.post("/patients/add", data={
        "name": "Sara Khan",
        "age": "30",
        "gender": "Female",
        "phone": "03001234567",
        "address": "Peshawar"
    })

    # Then register a doctor
    client.post("/doctors/add", data={
        "name": "Dr. Ali",
        "specialization": "Neurologist",
        "phone": "03001111111",
        "email": "ali@example.com"
    })

    # Book appointment
    response = client.post("/appointments/add", data={
        "patient_id": "1",
        "doctor_id": "1",
        "appointment_date": "2027-01-05",
        "appointment_time": "10:30",
        "reason": "General checkup"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"General checkup" in response.data


def test_invalid_patient_age(client):

    response = client.post("/patients/add", data={
        "name": "Test Patient",
        "age": "150",
        "gender": "Male",
        "phone": "03001234567",
        "address": "Peshawar"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"valid patient age" in response.data
