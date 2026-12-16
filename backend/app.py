"""
backend/app.py — Flask Application Factory & REST API Endpoints
Connects the frontend UI to the modular Python backend services:
  - backend/database.py
  - backend/auth_service.py
  - backend/cv_parser.py
  - backend/job_matcher.py
  - backend/interview_engine.py
"""

import os
from flask import Flask, jsonify, render_template, request, session
from backend.database import init_db
from backend.auth_service import (
    authenticate_google_user,
    authenticate_user,
    generate_phone_otp,
    register_user,
)
from backend.cv_parser import SAMPLE_CVS, extract_text_from_upload
from backend.job_matcher import assess_cv_and_match_jobs
from backend.interview_engine import evaluate_answer, generate_interview_questions

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    app.secret_key = os.environ.get("CARERPULSE_SECRET_KEY", "CVScout-dev-secret-2026")

    init_db()

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.get("/api/health")
    def api_health():
        return jsonify({
            "ok": True,
            "hasGeminiKey": bool(os.getenv("GEMINI_API_KEY", "").strip()),
            "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        })

    @app.get("/api/auth/session")
    def api_get_session():
        return jsonify({"user": session.get("user")})

    @app.post("/api/auth/send-otp")
    def api_send_otp():
        data = request.get_json(silent=True) or {}
        try:
            result = generate_phone_otp(data.get("phone", ""))
            return jsonify({"ok": True, **result})
        except ValueError as err:
            return jsonify({"ok": False, "error": str(err)}), 400

    @app.post("/api/auth/register")
    def api_register():
        data = request.get_json(silent=True) or {}
        try:
            user = register_user(
                mode=data.get("mode", "email"),
                full_name=data.get("name", ""),
                email=data.get("email", ""),
                phone=data.get("phone", ""),
                otp=data.get("otp", ""),
                password=data.get("password", ""),
                confirm_password=data.get("confirmPassword", ""),
            )
            session["user"] = user
            return jsonify({"ok": True, "user": user})
        except ValueError as err:
            return jsonify({"ok": False, "error": str(err)}), 400

    @app.post("/api/auth/login")
    def api_login():
        data = request.get_json(silent=True) or {}
        try:
            user = authenticate_user(
                mode=data.get("mode", "email"),
                email=data.get("email", ""),
                phone=data.get("phone", ""),
                password=data.get("password", ""),
            )
            session["user"] = user
            return jsonify({"ok": True, "user": user})
        except ValueError as err:
            return jsonify({"ok": False, "error": str(err)}), 401

    @app.post("/api/auth/google")
    def api_google_login():
        data = request.get_json(silent=True) or {}
        user = authenticate_google_user(
            email=data.get("email", "candidate.india@gmail.com"),
            full_name=data.get("name", "Demo Candidate"),
        )
        session["user"] = user
        return jsonify({"ok": True, "user": user})

    @app.post("/api/auth/logout")
    def api_logout():
        session.pop("user", None)
        return jsonify({"ok": True})

    @app.get("/api/cv/sample/<sample_key>")
    def api_sample_cv(sample_key: str):
        text = SAMPLE_CVS.get(sample_key)
        if not text:
            return jsonify({"ok": False, "error": "Sample CV not found."}), 404
        return jsonify({"ok": True, "text": text})

    @app.post("/api/cv/upload")
    def api_upload_cv():
        if "file" not in request.files:
            return jsonify({"ok": False, "error": "No file attached."}), 400
        uploaded = request.files["file"]
        try:
            text = extract_text_from_upload(uploaded.filename, uploaded.read())
            return jsonify({"ok": True, "filename": uploaded.filename, "text": text})
        except ValueError as err:
            return jsonify({"ok": False, "error": str(err)}), 400

    @app.post("/api/cv/assess")
    def api_assess_cv():
        data = request.get_json(silent=True) or {}
        try:
            report = assess_cv_and_match_jobs(
                cv_text=data.get("cvText", ""),
                preferred_city=data.get("preferredCity", "All India"),
                exp_filter=data.get("experienceFilter", "auto"),
            )
            return jsonify({"ok": True, "assessment": report})
        except ValueError as err:
            return jsonify({"ok": False, "error": str(err)}), 400

    @app.post("/api/interview/generate")
    def api_generate_interview():
        data = request.get_json(silent=True) or {}
        try:
            question_set = generate_interview_questions(
                target_role=data.get("targetRole", ""),
                company_tier=data.get("companyTier", "Standard"),
                difficulty=data.get("difficulty", "Intermediate"),
                detected_skills=data.get("detectedSkills") or [],
            )
            return jsonify({"ok": True, "interviewSet": question_set})
        except Exception as err:
            return jsonify({"ok": False, "error": str(err)}), 500

    @app.post("/api/interview/evaluate")
    def api_evaluate_answer():
        data = request.get_json(silent=True) or {}
        question = data.get("question")
        if not question:
            return jsonify({"ok": False, "error": "Missing question payload."}), 400
        try:
            result = evaluate_answer(question, data.get("userResponse", ""))
            return jsonify({"ok": True, "evaluation": result})
        except Exception as err:
            return jsonify({"ok": False, "error": str(err)}), 500

    return app
