import os
import secrets

from flask import (
    Flask,
    render_template,
    request,
    session,
    redirect,
    url_for,
)
from db import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["SECRET_KEY"] = (
    os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def student_required():
    """Return a redirect or denial response if the user is not a student."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "student":
        return "Access denied. This page is for students only.", 403

    return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "")

    if not full_name or not email or not password or not role:
        return "Please fill in all required fields.", 400

    if len(password) < 8:
        return "Password must be at least 8 characters.", 400

    if role not in ("student", "faculty", "industry"):
        return "Invalid role selected.", 400

    hashed_password = generate_password_hash(password)
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO users (full_name, email, password, role)
            VALUES (%s, %s, %s, %s)
            """,
            (full_name, email, hashed_password, role),
        )
        connection.commit()

        return (
            "Registration successful! You can now log in. "
            "<a href='/login'>Login</a>"
        )

    except Exception as error:
        if connection:
            connection.rollback()

        if getattr(error, "errno", None) == 1062:
            return (
                "This email is already registered. "
                "Please use another email.",
                409,
            )

        app.logger.exception("Registration failed")
        return "Registration failed due to a server error.", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "")

    if not email or not password or not role:
        return "Please fill in all required fields.", 400

    if role not in ("student", "faculty", "industry"):
        return "Invalid role selected.", 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, full_name, email, password, role
            FROM users
            WHERE email = %s
            """,
            (email,),
        )
        user = cursor.fetchone()

        if (
            user
            and check_password_hash(user["password"], password)
            and user["role"] == role
        ):
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["email"] = user["email"]
            session["role"] = user["role"]
            session["csrf_token"] = secrets.token_urlsafe(32)

            if user["role"] == "student":
                return redirect(url_for("student_dashboard"))

            return (
                f"Login successful! Welcome, "
                f"{user['full_name']}! "
                "<a href='/'>Home</a> | "
                "<a href='/logout'>Logout</a>"
            )

        return (
            "Invalid email, password, or role. Please try again.",
            401,
        )

    except Exception:
        app.logger.exception("Login failed")
        return "A server error occurred. Please try again later.", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/student-dashboard")
def student_dashboard():
    access_response = student_required()
    if access_response:
        return access_response

    return render_template(
        "student_dashboard.html",
        full_name=session.get("full_name", "Student"),
    )


@app.route("/student-profile", methods=["GET", "POST"])
def student_profile():
    access_response = student_required()
    if access_response:
        return access_response

    connection = None
    cursor = None
    message = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":
            submitted_token = request.form.get("csrf_token", "")
            session_token = session.get("csrf_token", "")

            if (
                not session_token
                or not submitted_token
                or not secrets.compare_digest(
                    submitted_token, session_token
                )
            ):
                return "Invalid form submission. Please refresh and try again.", 400

            phone = request.form.get("phone", "").strip()
            institution = request.form.get("institution", "").strip()
            department = request.form.get("department", "").strip()
            skills = request.form.get("skills", "").strip()
            bio = request.form.get("bio", "").strip()

            if (
                len(phone) > 20
                or len(institution) > 150
                or len(department) > 100
                or len(skills) > 10000
                or len(bio) > 10000
            ):
                return "One or more profile fields are too long.", 400

            cursor.execute(
                """
                INSERT INTO user_profiles
                    (user_id, phone, institution, department, skills, bio)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    phone = %s,
                    institution = %s,
                    department = %s,
                    skills = %s,
                    bio = %s
                """,
                (
                    session["user_id"],
                    phone,
                    institution,
                    department,
                    skills,
                    bio,
                    phone,
                    institution,
                    department,
                    skills,
                    bio,
                ),
            )
            connection.commit()
            message = "Your profile has been saved successfully!"

        cursor.execute(
            """
            SELECT phone, institution, department, skills, bio
            FROM user_profiles
            WHERE user_id = %s
            """,
            (session["user_id"],),
        )
        profile = cursor.fetchone()

        if profile is None:
            profile = {
                "phone": "",
                "institution": "",
                "department": "",
                "skills": "",
                "bio": "",
            }

        return render_template(
            "student_profile.html",
            full_name=session.get("full_name", "Student"),
            email=session.get("email", ""),
            profile=profile,
            message=message,
            csrf_token=session["csrf_token"],
        )

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Student profile operation failed")
        return "Unable to load or save your profile. Please try again.", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
