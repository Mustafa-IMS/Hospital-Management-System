
import os
import sqlite3
from pathlib import Path

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, g
)

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

def create_app(test_config=None):

    app = Flask(__name__)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY", "development-secret-key"
        ),
        DATABASE_PATH=os.environ.get(
            "DATABASE_PATH",
            str(BASE_DIR / "instance" / "hospital.db")
        )
    )

    if test_config:
        app.config.update(test_config)

    # ======================================
    # DATABASE CONNECTION
    # ======================================

    def get_db():

        if "db" not in g:
            db_path = app.config["DATABASE_PATH"]

            Path(db_path).parent.mkdir(
                parents=True, exist_ok=True
            )

            g.db = sqlite3.connect(db_path)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")

        return g.db

    @app.teardown_appcontext
    def close_db(error=None):

        db = g.pop("db", None)

        if db is not None:
            db.close()

    # ======================================
    # DATABASE INITIALIZATION
    # ======================================

    def init_db():

        db = get_db()

        db.executescript("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                specialization TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Scheduled',
                FOREIGN KEY (patient_id)
                    REFERENCES patients(id),
                FOREIGN KEY (doctor_id)
                    REFERENCES doctors(id)
            );
        """)

        db.commit()

    with app.app_context():
        init_db()

    # ======================================
    # HOME / DASHBOARD
    # ======================================

    @app.route("/")
    def index():

        db = get_db()

        total_patients = db.execute(
            "SELECT COUNT(*) FROM patients"
        ).fetchone()[0]

        total_doctors = db.execute(
            "SELECT COUNT(*) FROM doctors"
        ).fetchone()[0]

        total_appointments = db.execute(
            "SELECT COUNT(*) FROM appointments"
        ).fetchone()[0]

        upcoming = db.execute("""
            SELECT
                a.*,
                p.name AS patient_name,
                d.name AS doctor_name
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            JOIN doctors d ON a.doctor_id = d.id
            WHERE a.status = 'Scheduled'
            ORDER BY a.appointment_date,
                     a.appointment_time
            LIMIT 5
        """).fetchall()

        return render_template(
            "index.html",
            total_patients=total_patients,
            total_doctors=total_doctors,
            total_appointments=total_appointments,
            upcoming=upcoming
        )

    # ======================================
    # PATIENT MANAGEMENT
    # ======================================

    @app.route("/patients")
    def patients():

        db = get_db()

        all_patients = db.execute(
            "SELECT * FROM patients ORDER BY id DESC"
        ).fetchall()

        return render_template(
            "patients.html",
            patients=all_patients
        )

    @app.route("/patients/add", methods=["POST"])
    def add_patient():

        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not all([name, age, gender, phone, address]):
            flash("Please complete all patient fields.", "danger")
            return redirect(url_for("patients"))

        try:
            age = int(age)

            if age < 0 or age > 120:
                raise ValueError

        except ValueError:
            flash("Please enter a valid patient age.", "danger")
            return redirect(url_for("patients"))

        db = get_db()

        db.execute("""
            INSERT INTO patients
            (name, age, gender, phone, address)
            VALUES (?, ?, ?, ?, ?)
        """, (name, age, gender, phone, address))

        db.commit()

        flash("Patient registered successfully!", "success")

        return redirect(url_for("patients"))
 
    

    @app.route("/patients/delete/<int:patient_id>",
               methods=["POST"])
    def delete_patient(patient_id):

        db = get_db()

        try:
            db.execute(
                "DELETE FROM patients WHERE id = ?",
                (patient_id,)
            )
            db.commit()

            flash("Patient deleted successfully!", "success")

        except sqlite3.IntegrityError:
            flash(
                "Cannot delete a patient with existing appointments.",
                "danger"
            )

        return redirect(url_for("patients"))

    # ======================================
    # DOCTOR MANAGEMENT
    # ======================================

    @app.route("/doctors")
    def doctors():

        db = get_db()

        all_doctors = db.execute(
            "SELECT * FROM doctors ORDER BY id DESC"
        ).fetchall()

        return render_template(
            "doctors.html",
            doctors=all_doctors
        )

    @app.route("/doctors/add", methods=["POST"])
    def add_doctor():

        name = request.form.get("name", "").strip()
        specialization = request.form.get(
            "specialization", ""
        ).strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()

        if not all([name, specialization, phone, email]):
            flash("Please complete all doctor fields.", "danger")
            return redirect(url_for("doctors"))

        db = get_db()

        db.execute("""
            INSERT INTO doctors
            (name, specialization, phone, email)
            VALUES (?, ?, ?, ?)
        """, (name, specialization, phone, email))

        db.commit()

        flash("Doctor added successfully!", "success")

        return redirect(url_for("doctors"))

    @app.route("/doctors/delete/<int:doctor_id>",
               methods=["POST"])
    def delete_doctor(doctor_id):

        db = get_db()

        try:
            db.execute(
                "DELETE FROM doctors WHERE id = ?",
                (doctor_id,)
            )
            db.commit()

            flash("Doctor deleted successfully!", "success")

        except sqlite3.IntegrityError:
            flash(
                "Cannot delete a doctor with existing appointments.",
                "danger"
            )

        return redirect(url_for("doctors"))

    # ======================================
    # APPOINTMENT MANAGEMENT
    # ======================================

    @app.route("/appointments")
    def appointments():

        db = get_db()

        all_appointments = db.execute("""
            SELECT
                a.*,
                p.name AS patient_name,
                d.name AS doctor_name
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            JOIN doctors d ON a.doctor_id = d.id
            ORDER BY a.appointment_date DESC
        """).fetchall()

        all_patients = db.execute(
            "SELECT * FROM patients ORDER BY name"
        ).fetchall()

        all_doctors = db.execute(
            "SELECT * FROM doctors ORDER BY name"
        ).fetchall()

        return render_template(
            "appointments.html",
            appointments=all_appointments,
            patients=all_patients,
            doctors=all_doctors
        )

    @app.route("/appointments/add", methods=["POST"])
    def add_appointment():

        patient_id = request.form.get("patient_id", "")
        doctor_id = request.form.get("doctor_id", "")
        appointment_date = request.form.get(
            "appointment_date", ""
        )
        appointment_time = request.form.get(
            "appointment_time", ""
        )
        reason = request.form.get("reason", "").strip()

        if not all([
            patient_id, doctor_id, appointment_date,
            appointment_time, reason
        ]):
            flash("Please complete all appointment fields.", "danger")
            return redirect(url_for("appointments"))

        db = get_db()

        patient = db.execute(
            "SELECT id FROM patients WHERE id = ?",
            (patient_id,)
        ).fetchone()

        doctor = db.execute(
            "SELECT id FROM doctors WHERE id = ?",
            (doctor_id,)
        ).fetchone()

        if not patient or not doctor:
            flash("Selected patient or doctor does not exist.", "danger")
            return redirect(url_for("appointments"))

        db.execute("""
            INSERT INTO appointments (
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time,
                reason
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            patient_id,
            doctor_id,
            appointment_date,
            appointment_time,
            reason
        ))

        db.commit()

        flash("Appointment booked successfully!", "success")

        return redirect(url_for("appointments"))

    @app.route("/appointments/cancel/<int:appointment_id>",
               methods=["POST"])
    def cancel_appointment(appointment_id):

        db = get_db()

        db.execute("""
            UPDATE appointments
            SET status = 'Cancelled'
            WHERE id = ?
        """, (appointment_id,))

        db.commit()

        flash("Appointment cancelled.", "success")

        return redirect(url_for("appointments"))

    return app


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
