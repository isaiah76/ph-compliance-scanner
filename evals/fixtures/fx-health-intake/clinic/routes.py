from datetime import date

from flask import Blueprint, redirect, render_template, request, url_for

from .models import IntakeForm, Patient, db

bp = Blueprint("clinic", __name__)


@bp.get("/")
def home():
    return render_template("intake.html")


@bp.get("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.post("/intake")
def submit_intake():
    form = request.form
    patient = Patient(
        full_name=form["full_name"],
        birth_date=date.fromisoformat(form["birth_date"]),
        mobile_number=form.get("mobile_number"),
        email=form.get("email"),
    )
    db.session.add(patient)
    db.session.flush()
    db.session.add(IntakeForm(
        patient_id=patient.id,
        symptoms=form.get("symptoms"),
        medical_history=form.get("medical_history"),
        allergies=form.get("allergies"),
        medications=form.get("medications"),
        blood_type=form.get("blood_type"),
    ))
    db.session.commit()
    return redirect(url_for("clinic.thanks"))


@bp.get("/thanks")
def thanks():
    return render_template("thanks.html")
