"""
backend/auth_service.py — Authentication & Password Creation Service
Handles:
  1. Strong password policy validation & salted password hashing (Werkzeug PBKDF2)
  2. Indian (+91) mobile number OTP generation & verification
  3. Account creation & login via Email or +91 Phone
  4. Google Sign-In session onboarding
"""

import random
import re
from werkzeug.security import generate_password_hash, check_password_hash
from backend.database import get_db_connection

PENDING_OTPS = {}


def validate_password_strength(password: str) -> tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password):
        return False, "Password must contain both uppercase and lowercase letters."
    if not re.search(r"\d", password):
        return False, "Password must include at least one number."
    if not re.search(r"[@$!%*?&#^()_\-+=]", password):
        return False, "Password must include at least one special character (@$!%*?&)."
    return True, "Strong password"


def normalize_indian_phone(phone_raw: str) -> str:
    digits = re.sub(r"\D", "", phone_raw or "")
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise ValueError("Enter a valid 10-digit Indian mobile number starting with 6-9.")
    return f"+91{digits}"


def generate_phone_otp(phone_raw: str) -> dict:
    normalized = normalize_indian_phone(phone_raw)
    otp_code = str(random.randint(100000, 999999))
    PENDING_OTPS[normalized] = otp_code
    return {"phone": normalized, "otp": otp_code}


def register_user(mode: str, full_name: str, email: str, phone: str, otp: str, password: str, confirm_password: str) -> dict:
    clean_name = (full_name or "").strip()
    if len(clean_name) < 2:
        raise ValueError("Please enter your full name.")

    if mode == "email":
        clean_email = (email or "").strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", clean_email):
            raise ValueError("Please enter a valid email address.")
        identifier = clean_email
        provider = "Email + Password"
    elif mode == "phone":
        identifier = normalize_indian_phone(phone)
        expected_otp = PENDING_OTPS.get(identifier)
        if not expected_otp or (otp or "").strip() != expected_otp:
            raise ValueError("Invalid or expired SMS OTP. Click 'Send OTP' and enter the 6-digit code.")
        provider = "Phone (+91) + Password"
    else:
        raise ValueError("Unsupported registration method.")

    is_valid, msg = validate_password_strength(password)
    if not is_valid:
        raise ValueError(msg)

    if password != confirm_password:
        raise ValueError("Created password and confirmation password do not match.")

    pwd_hash = generate_password_hash(password)
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (full_name, identifier, auth_provider, password_hash) VALUES (?, ?, ?, ?)",
            (clean_name, identifier, provider, pwd_hash),
        )
        conn.commit()
        user_id = cursor.lastrowid
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError("An account already exists with this email or phone number. Please log in.")
        raise
    finally:
        conn.close()

    if identifier in PENDING_OTPS:
        del PENDING_OTPS[identifier]

    return {
        "id": user_id,
        "name": clean_name,
        "identifier": identifier,
        "provider": provider,
    }


def authenticate_user(mode: str, email: str, phone: str, password: str) -> dict:
    if mode == "email":
        identifier = (email or "").strip().lower()
        if not identifier:
            raise ValueError("Please enter your registered email address.")
    elif mode == "phone":
        identifier = normalize_indian_phone(phone)
    else:
        raise ValueError("Unsupported login method.")

    if not password:
        raise ValueError("Please enter your password.")

    conn = get_db_connection()
    try:
        user = conn.execute("SELECT * FROM users WHERE identifier = ?", (identifier,)).fetchone()
    finally:
        conn.close()

    if not user:
        raise ValueError("Account not found. Switch to 'Create Account' to register and create a password.")
    if not user["password_hash"] or not check_password_hash(user["password_hash"], password):
        raise ValueError("Incorrect password. Please try again.")

    return {
        "id": user["id"],
        "name": user["full_name"],
        "identifier": user["identifier"],
        "provider": user["auth_provider"],
    }


def authenticate_google_user(email: str = "candidate.india@gmail.com", full_name: str = "Demo Candidate") -> dict:
    clean_email = (email or "candidate.india@gmail.com").strip().lower()
    clean_name = (full_name or "Demo Candidate").strip()

    conn = get_db_connection()
    try:
        user = conn.execute("SELECT * FROM users WHERE identifier = ?", (clean_email,)).fetchone()
        if not user:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (full_name, identifier, auth_provider, password_hash) VALUES (?, ?, ?, ?)",
                (clean_name, clean_email, "Google OAuth", None),
            )
            conn.commit()
            user_id = cursor.lastrowid
        else:
            user_id = user["id"]
            clean_name = user["full_name"]
    finally:
        conn.close()

    return {
        "id": user_id,
        "name": clean_name,
        "identifier": clean_email,
        "provider": "Google OAuth",
    }
