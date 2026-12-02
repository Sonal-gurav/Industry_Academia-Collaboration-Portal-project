import os
import secrets
import traceback

from datetime import date
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from db import get_db_connection


# =========================================================
# FLASK APPLICATION CONFIGURATION
# =========================================================

app = Flask(__name__)

app.secret_key = (
    os.environ.get("FLASK_SECRET_KEY")
    or secrets.token_hex(32)
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# =========================================================
# JOB ROLES AND REQUIRED SKILLS
# =========================================================

JOB_ROLES = {
    "Python Developer": {
        "technical": [
            "Python", "SQL", "Flask", "Git", "REST API"
        ],
        "professional": [
            "Communication", "Problem Solving", "Teamwork",
            "Time Management", "Critical Thinking"
        ]
    },

    "Web Developer": {
        "technical": [
            "HTML", "CSS", "JavaScript", "SQL", "Git"
        ],
        "professional": [
            "Communication", "Problem Solving", "Teamwork",
            "Time Management", "Creativity"
        ]
    },

    "Data Analyst": {
        "technical": [
            "Python", "SQL", "Excel",
            "Data Visualization", "Statistics"
        ],
        "professional": [
            "Communication", "Critical Thinking",
            "Problem Solving", "Attention to Detail",
            "Presentation"
        ]
    },

    "Java Developer": {
        "technical": [
            "Java", "OOP", "SQL", "Git", "Data Structures"
        ],
        "professional": [
            "Communication", "Problem Solving", "Teamwork",
            "Time Management", "Analytical Thinking"
        ]
    },

    "Frontend Developer": {
        "technical": [
            "HTML", "CSS", "JavaScript", "React", "Git"
        ],
        "professional": [
            "Communication", "Creativity", "Teamwork",
            "Problem Solving", "Attention to Detail"
        ]
    },

    "Full Stack Developer": {
        "technical": [
            "HTML", "CSS", "JavaScript",
            "Python", "SQL", "REST API"
        ],
        "professional": [
            "Communication", "Problem Solving", "Teamwork",
            "Time Management", "Critical Thinking"
        ]
    },

    "Machine Learning Engineer": {
        "technical": [
            "Python", "Machine Learning", "Statistics",
            "SQL", "Data Visualization"
        ],
        "professional": [
            "Problem Solving", "Critical Thinking",
            "Analytical Thinking", "Communication", "Research"
        ]
    },

    "Cybersecurity Analyst": {
        "technical": [
            "Networking", "Linux", "Cybersecurity",
            "Python", "SQL"
        ],
        "professional": [
            "Problem Solving", "Critical Thinking",
            "Attention to Detail", "Communication",
            "Analytical Thinking"
        ]
    }
}


# =========================================================
# DATABASE CLEANUP HELPER
# =========================================================

def close_database(cursor, connection):
    """Safely close the database cursor and connection."""

    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            pass

    if connection is not None:
        try:
            connection.close()
        except Exception:
            pass


# =========================================================
# CSRF PROTECTION
# =========================================================

def get_csrf_token():
    """Create a CSRF token for the current session if needed."""

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return session["csrf_token"]


def valid_csrf_token():
    """Validate the token submitted by a form."""

    submitted_token = request.form.get("csrf_token", "")
    session_token = session.get("csrf_token", "")

    if not submitted_token or not session_token:
        return False

    return secrets.compare_digest(
        submitted_token,
        session_token
    )


# =========================================================
# LOGIN PROTECTION
# =========================================================

def student_required(route_function):
    """Allow access only to logged-in student accounts."""

    @wraps(route_function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        if session.get("role") != "student":
            flash(
                "This page is available only to student accounts.",
                "warning"
            )
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return decorated_function


def industry_required(route_function):
    """Allow access only to logged-in industry accounts."""

    @wraps(route_function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        if session.get("role") != "industry":
            flash(
                "This page is available only to industry accounts.",
                "warning"
            )
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return decorated_function



def faculty_required(route_function):
    """Allow access only to logged-in faculty accounts."""

    @wraps(route_function)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        if session.get("role") != "faculty":
            flash(
                "This page is available only to faculty accounts.",
                "warning"
            )
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return decorated_function


# =========================================================
# SKILL HELPER FUNCTIONS
# =========================================================

def split_skills(value):
    """
    Split skills separated by commas or new lines.
    """

    if not value:
        return []

    if not isinstance(value, str):
        value = str(value)

    normalized_text = value.replace(
        "\r\n", "\n"
    ).replace("\r", "\n")

    skills = []

    for line in normalized_text.split("\n"):
        for skill in line.split(","):
            skill = skill.strip()

            if skill:
                skills.append(skill)

    return skills


def normalize_skill(skill):
    """Normalize a skill for case-insensitive comparison."""

    return " ".join(str(skill).casefold().split())


def calculate_skill_match(student_skills, required_skills):
    """
    Calculate the percentage of required skills
    that match the student's saved skills.
    """

    student_skill_set = {
        normalize_skill(skill)
        for skill in student_skills
        if normalize_skill(skill)
    }

    required_skill_list = split_skills(required_skills)

    if not required_skill_list:
        return 0, []

    matched_skills = []

    for skill in required_skill_list:
        if normalize_skill(skill) in student_skill_set:
            matched_skills.append(skill)

    percentage = round(
        len(matched_skills) * 100 / len(required_skill_list)
    )

    return percentage, matched_skills


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():
    get_csrf_token()

    return render_template(
        "index.html",
        csrf_token=session.get("csrf_token")
    )


# =========================================================
# REGISTRATION
# =========================================================

# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    get_csrf_token()

    if request.method == "POST":

        if not valid_csrf_token():
            flash(
                "Your form session expired. Please try again.",
                "danger"
            )
            return redirect(url_for("register"))

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        role = request.form.get(
            "role", ""
        ).strip().lower()

        if not full_name or not email or not password or not role:
            flash("Please fill in all required fields.", "danger")
            return render_template(
                "register.html",
                csrf_token=get_csrf_token()
            )

        if role not in ["student", "faculty", "industry"]:
            flash("Please select a valid account role.", "danger")
            return render_template(
                "register.html",
                csrf_token=get_csrf_token()
            )

        if len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )
            return render_template(
                "register.html",
                csrf_token=get_csrf_token()
            )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                flash(
                    "An account with this email already exists.",
                    "warning"
                )
                return render_template(
                    "register.html",
                    csrf_token=get_csrf_token()
                )

            password_hash = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users
                    (full_name, email, password, role)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    full_name,
                    email,
                    password_hash,
                    role
                )
            )

            connection.commit()

            flash(
                "Registration successful! Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except Exception as error:
            if connection is not None:
                connection.rollback()

            print("\n========== REGISTRATION ERROR ==========")
            print(repr(error))
            traceback.print_exc()
            print("========================================\n")

            flash(
                "Unable to register your account. Please try again.",
                "danger"
            )

        finally:
            close_database(cursor, connection)

    return render_template(
        "register.html",
        csrf_token=get_csrf_token()
    )

# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    get_csrf_token()

    if request.method == "POST":

        if not valid_csrf_token():
            flash(
                "Your form session expired. Please try again.",
                "danger"
            )
            return redirect(url_for("login"))

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        selected_role = request.form.get(
            "role", ""
        ).strip().lower()

        if not email or not password or not selected_role:
            flash(
                "Please enter your email, password, and role.",
                "danger"
            )

            return render_template(
                "login.html",
                csrf_token=session.get("csrf_token")
            )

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
                (email,)
            )

            user = cursor.fetchone()

            if (
                user
                and check_password_hash(user["password"], password)
                and user["role"] == selected_role
            ):
                session.clear()

                session["user_id"] = user["id"]
                session["full_name"] = user["full_name"]
                session["email"] = user["email"]
                session["role"] = user["role"]
                session["csrf_token"] = secrets.token_hex(32)

                flash(
                    "Welcome, " + user["full_name"] + "!",
                    "success"
                )

                if user["role"] == "student":
                    return redirect(
                        url_for("student_dashboard")
                    )

                if user["role"] == "industry":
                    return redirect(
                        url_for("industry_dashboard")
                    )

                if user["role"] == "faculty":
                    return redirect(
                        url_for("faculty_dashboard")
                    )

                flash(
                    "Your account is logged in, but no dashboard is configured.",
                    "info"
                )
                return redirect(url_for("home"))

            flash(
                "Invalid email, password, or selected role.",
                "danger"
            )

        except Exception as error:
            print("\n=============== LOGIN ERROR ===============")
            print(repr(error))
            traceback.print_exc()
            print("============================================\n")

            flash(
                "Unable to log in right now. Please try again.",
                "danger"
            )

        finally:
            close_database(cursor, connection)

    return render_template(
        "login.html",
        csrf_token=session.get("csrf_token")
    )



# =========================================================
# FACULTY DASHBOARD
# =========================================================

@app.route("/faculty-dashboard")
@faculty_required
def faculty_dashboard():
    """Show students and a simple view of their academic progress."""

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                u.id AS student_id,
                u.full_name,
                u.email,
                COALESCE(up.institution, '') AS institution,
                COALESCE(up.department, '') AS department,
                COALESCE(ss.technical_skills, '') AS technical_skills,
                COALESCE(ss.professional_skills, '') AS professional_skills,
                (
                    SELECT CONCAT(sa.score, '/', sa.total_questions)
                    FROM skill_assessments sa
                    WHERE sa.user_id = u.id
                    ORDER BY sa.assessed_at DESC
                    LIMIT 1
                ) AS latest_assessment,
                (
                    SELECT COUNT(*)
                    FROM internship_applications ia
                    WHERE ia.student_id = u.id
                ) AS internship_applications,
                (
                    SELECT COUNT(*)
                    FROM placement_applications pa
                    WHERE pa.student_id = u.id
                ) AS placement_applications
            FROM users u
            LEFT JOIN user_profiles up ON up.user_id = u.id
            LEFT JOIN student_skills ss ON ss.user_id = u.id
            WHERE u.role = 'student'
            ORDER BY u.full_name
            """
        )

        students = cursor.fetchall()

        return render_template(
            "faculty_dashboard.html",
            full_name=session.get("full_name", "Faculty"),
            students=students,
            total_students=len(students),
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        print("\n========== FACULTY DASHBOARD ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("=============================================\n")
        return (
            "Unable to load the faculty dashboard. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@app.route("/student-dashboard")
@student_required
def student_dashboard():
    return render_template(
        "student_dashboard.html",
        full_name=session.get("full_name"),
        csrf_token=get_csrf_token()
    )


# =========================================================
# STUDENT PROFILE
# =========================================================

@app.route("/student-profile", methods=["GET", "POST"])
@student_required
def student_profile():

    user_id = session["user_id"]
    message = None

    profile = {
        "phone": "",
        "institution": "",
        "department": "",
        "skills": "",
        "bio": ""
    }

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            if not valid_csrf_token():
                message = (
                    "Your form session expired. Please refresh "
                    "the page and try again."
                )

            else:
                phone = request.form.get(
                    "phone", ""
                ).strip()

                institution = request.form.get(
                    "institution", ""
                ).strip()

                department = request.form.get(
                    "department", ""
                ).strip()

                skills = request.form.get(
                    "skills", ""
                ).strip()

                bio = request.form.get(
                    "bio", ""
                ).strip()

                cursor.execute(
                    """
                    INSERT INTO user_profiles
                        (
                            user_id,
                            phone,
                            institution,
                            department,
                            skills,
                            bio
                        )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        phone = VALUES(phone),
                        institution = VALUES(institution),
                        department = VALUES(department),
                        skills = VALUES(skills),
                        bio = VALUES(bio)
                    """,
                    (
                        user_id,
                        phone,
                        institution,
                        department,
                        skills,
                        bio
                    )
                )

                connection.commit()

                message = "Profile saved successfully!"

        cursor.execute(
            """
            SELECT phone, institution, department, skills, bio
            FROM user_profiles
            WHERE user_id = %s
            """,
            (user_id,)
        )

        saved_profile = cursor.fetchone()

        if saved_profile:
            profile.update(saved_profile)

        return render_template(
            "student_profile.html",
            full_name=session.get("full_name", ""),
            email=session.get("email", ""),
            profile=profile,
            message=message,
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        print("\n========== STUDENT PROFILE ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("============================================\n")

        return (
            "Unable to load or save your profile. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# MY SKILLS
# =========================================================

@app.route("/my-skills", methods=["GET", "POST"])
@student_required
def my_skills():

    user_id = session["user_id"]
    message = None

    technical_skills = ""
    professional_skills = ""

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            if not valid_csrf_token():
                message = (
                    "Your form session expired. Please refresh "
                    "the page and try again."
                )

            else:
                technical_skills = request.form.get(
                    "technical_skills", ""
                ).strip()

                professional_skills = request.form.get(
                    "professional_skills", ""
                ).strip()

                cursor.execute(
                    """
                    INSERT INTO student_skills
                        (
                            user_id,
                            technical_skills,
                            professional_skills
                        )
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        technical_skills = VALUES(technical_skills),
                        professional_skills = VALUES(professional_skills)
                    """,
                    (
                        user_id,
                        technical_skills,
                        professional_skills
                    )
                )

                connection.commit()

                message = "Your skills have been saved successfully!"

        cursor.execute(
            """
            SELECT technical_skills, professional_skills
            FROM student_skills
            WHERE user_id = %s
            """,
            (user_id,)
        )

        saved_skills = cursor.fetchone()

        if saved_skills:
            technical_skills = (
                saved_skills.get("technical_skills") or ""
            )

            professional_skills = (
                saved_skills.get("professional_skills") or ""
            )

        return render_template(
            "my_skills.html",
            technical_skills=technical_skills,
            professional_skills=professional_skills,
            message=message,
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        print("\n============= MY SKILLS ERROR =============")
        print(repr(error))
        traceback.print_exc()
        print("============================================\n")

        return (
            "Unable to load or save your skills. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# SKILL ASSESSMENT
# =========================================================

@app.route("/skill-assessment", methods=["GET", "POST"])
@student_required
def skill_assessment():

    message = None
    score = None
    total_questions = 5

    if request.method == "POST":

        if not valid_csrf_token():
            return (
                "Invalid or expired form token. "
                "Please return to the assessment and try again.",
                400
            )

        correct_answers = {
            "q1": "def",
            "q2": "a",
            "q3": "css",
            "q4": "select",
            "q5": "communication"
        }

        score = 0

        for question, correct_answer in correct_answers.items():
            submitted_answer = request.form.get(
                question, ""
            ).strip().casefold()

            if submitted_answer == correct_answer:
                score += 1

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO skill_assessments
                    (user_id, score, total_questions)
                VALUES (%s, %s, %s)
                """,
                (
                    session["user_id"],
                    score,
                    total_questions
                )
            )

            connection.commit()

            message = (
                f"Assessment completed! Your score is "
                f"{score} out of {total_questions}."
            )

        except Exception as error:
            if connection is not None:
                try:
                    connection.rollback()
                except Exception:
                    pass

            print("\n========== SKILL ASSESSMENT ERROR ==========")
            print(repr(error))
            traceback.print_exc()
            print("============================================\n")

            message = (
                "Your answers were checked, but the result could "
                "not be saved. Please check the server terminal."
            )

        finally:
            close_database(cursor, connection)

    return render_template(
        "skill_assessment.html",
        score=score,
        total_questions=total_questions,
        message=message,
        csrf_token=get_csrf_token()
    )


# =========================================================
# SKILL GAP ANALYSIS
# =========================================================

@app.route("/skill-gap-analysis", methods=["GET", "POST"])
@student_required
def skill_gap_analysis():

    selected_role = ""

    technical_matches = []
    technical_gaps = []

    professional_matches = []
    professional_gaps = []

    match_percentage = None
    total_required = 0
    total_matched = 0
    message = None

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT technical_skills, professional_skills
            FROM student_skills
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        saved_skills = cursor.fetchone() or {}

        student_technical = split_skills(
            saved_skills.get("technical_skills", "")
        )

        student_professional = split_skills(
            saved_skills.get("professional_skills", "")
        )

        cursor.execute(
            """
            SELECT skills
            FROM user_profiles
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        profile = cursor.fetchone() or {}

        profile_skills = split_skills(
            profile.get("skills", "")
        )

        all_student_technical = {
            normalize_skill(skill)
            for skill in student_technical + profile_skills
        }

        all_student_professional = {
            normalize_skill(skill)
            for skill in student_professional + profile_skills
        }

        if request.method == "POST":

            if not valid_csrf_token():
                return (
                    "Invalid or expired form token. "
                    "Please refresh the page and try again.",
                    400
                )

            selected_role = request.form.get(
                "job_role", ""
            ).strip()

            if selected_role not in JOB_ROLES:
                message = "Please select a valid job role."

            else:
                requirements = JOB_ROLES[selected_role]

                technical_required = requirements["technical"]
                professional_required = requirements["professional"]

                technical_matches = [
                    skill
                    for skill in technical_required
                    if normalize_skill(skill) in all_student_technical
                ]

                technical_gaps = [
                    skill
                    for skill in technical_required
                    if normalize_skill(skill) not in all_student_technical
                ]

                professional_matches = [
                    skill
                    for skill in professional_required
                    if normalize_skill(skill) in all_student_professional
                ]

                professional_gaps = [
                    skill
                    for skill in professional_required
                    if normalize_skill(skill) not in all_student_professional
                ]

                total_required = (
                    len(technical_required)
                    + len(professional_required)
                )

                total_matched = (
                    len(technical_matches)
                    + len(professional_matches)
                )

                match_percentage = (
                    round(total_matched * 100 / total_required)
                    if total_required > 0
                    else 0
                )

        return render_template(
            "skill_gap_analysis.html",
            job_roles=JOB_ROLES,
            selected_role=selected_role,
            technical_matches=technical_matches,
            technical_gaps=technical_gaps,
            professional_matches=professional_matches,
            professional_gaps=professional_gaps,
            match_percentage=match_percentage,
            total_required=total_required,
            total_matched=total_matched,
            message=message,
            csrf_token=get_csrf_token()
        )

    except Exception as error:

        print("\n========== SKILL GAP ANALYSIS ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("==============================================\n")

        return (
            "Skill Gap Analysis failed. "
            "Check the VS Code terminal for the detailed error message.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# STUDENT INTERNSHIP LISTING
# =========================================================

@app.route("/internships")
@student_required
def internships():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get the student's saved skills.

        cursor.execute(
            """
            SELECT technical_skills, professional_skills
            FROM student_skills
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        saved_skills = cursor.fetchone() or {}

        student_skills = (
            split_skills(saved_skills.get("technical_skills", ""))
            + split_skills(saved_skills.get("professional_skills", ""))
        )

        # Also include skills from the student profile.

        cursor.execute(
            """
            SELECT skills
            FROM user_profiles
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        profile = cursor.fetchone() or {}

        student_skills += split_skills(
            profile.get("skills", "")
        )

        # Get open internships that have not passed their deadline.

        cursor.execute(
            """
            SELECT
                i.internship_id,
                i.title,
                i.company_name,
                i.description,
                i.required_skills,
                i.eligibility,
                i.location,
                i.internship_type,
                i.duration,
                i.stipend,
                i.application_deadline,
                CASE
                    WHEN ia.application_id IS NULL THEN 0
                    ELSE 1
                END AS already_applied
            FROM internships i
            LEFT JOIN internship_applications ia
                ON i.internship_id = ia.internship_id
                AND ia.student_id = %s
            WHERE i.status = 'Open'
                AND (
                    i.application_deadline IS NULL
                    OR i.application_deadline >= CURDATE()
                )
            ORDER BY i.created_at DESC
            """,
            (session["user_id"],)
        )

        internship_list = cursor.fetchall()

        # Calculate skill match for each internship.

        for internship in internship_list:

            percentage, matched_skills = calculate_skill_match(
                student_skills,
                internship.get("required_skills", "")
            )

            internship["match_percentage"] = percentage
            internship["matched_skills"] = matched_skills

        # Display internships with the highest match first.

        internship_list.sort(
            key=lambda item: item["match_percentage"],
            reverse=True
        )

        return render_template(
            "internships.html",
            internships=internship_list,
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        print("\n========== INTERNSHIP LIST ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("===========================================\n")

        return (
            "Unable to load internships. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# STUDENT INTERNSHIP DETAILS
# =========================================================

@app.route("/internship/<int:internship_id>")
@student_required
def internship_details(internship_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                internship_id,
                title,
                company_name,
                description,
                required_skills,
                eligibility,
                location,
                internship_type,
                duration,
                stipend,
                application_deadline,
                status,
                created_at
            FROM internships
            WHERE internship_id = %s
            """,
            (internship_id,)
        )

        internship = cursor.fetchone()

        if not internship:
            flash("Internship not found.", "warning")
            return redirect(url_for("internships"))

        cursor.execute(
            """
            SELECT application_id, status, applied_at
            FROM internship_applications
            WHERE internship_id = %s
                AND student_id = %s
            """,
            (
                internship_id,
                session["user_id"]
            )
        )

        application = cursor.fetchone()

        return render_template(
            "internship_details.html",
            internship=internship,
            application=application,
            csrf_token=get_csrf_token()
        )

    except Exception as error:

        print("\n========== INTERNSHIP DETAILS ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("==============================================\n")

        return (
            "Unable to load internship details. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# STUDENT APPLY FOR INTERNSHIP
# =========================================================

@app.route(
    "/internship/<int:internship_id>/apply",
    methods=["POST"]
)
@student_required
def apply_internship(internship_id):

    if not valid_csrf_token():
        flash(
            "Your form session expired. Please try again.",
            "danger"
        )
        return redirect(
            url_for(
                "internship_details",
                internship_id=internship_id
            )
        )

    cover_letter = request.form.get(
        "cover_letter", ""
    ).strip()

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT internship_id, status, application_deadline
            FROM internships
            WHERE internship_id = %s
            """,
            (internship_id,)
        )

        internship = cursor.fetchone()

        if not internship:
            flash("Internship not found.", "warning")
            return redirect(url_for("internships"))

        if internship["status"] != "Open":
            flash(
                "This internship is no longer accepting applications.",
                "warning"
            )
            return redirect(
                url_for(
                    "internship_details",
                    internship_id=internship_id
                )
            )

        deadline = internship.get("application_deadline")

        if deadline and deadline < date.today():
            flash(
                "The application deadline for this internship has passed.",
                "warning"
            )
            return redirect(
                url_for(
                    "internship_details",
                    internship_id=internship_id
                )
            )

        cursor.execute(
            """
            SELECT application_id
            FROM internship_applications
            WHERE internship_id = %s
                AND student_id = %s
            """,
            (
                internship_id,
                session["user_id"]
            )
        )

        existing_application = cursor.fetchone()

        if existing_application:
            flash(
                "You have already applied for this internship.",
                "info"
            )
            return redirect(
                url_for(
                    "internship_details",
                    internship_id=internship_id
                )
            )

        cursor.execute(
            """
            INSERT INTO internship_applications
                (internship_id, student_id, cover_letter)
            VALUES (%s, %s, %s)
            """,
            (
                internship_id,
                session["user_id"],
                cover_letter
            )
        )

        connection.commit()

        flash(
            "Your internship application has been submitted successfully!",
            "success"
        )

        return redirect(
            url_for(
                "internship_details",
                internship_id=internship_id
            )
        )

    except Exception as error:

        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        # Handle duplicate applications safely.

        if getattr(error, "errno", None) == 1062:
            flash(
                "You have already applied for this internship.",
                "info"
            )
            return redirect(
                url_for(
                    "internship_details",
                    internship_id=internship_id
                )
            )

        print("\n========== APPLY INTERNSHIP ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("============================================\n")

        flash(
            "Unable to submit your application. Please try again.",
            "danger"
        )

        return redirect(
            url_for(
                "internship_details",
                internship_id=internship_id
            )
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# INDUSTRY DASHBOARD
# =========================================================

@app.route("/industry-dashboard")
@industry_required
def industry_dashboard():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        industry_user_id = session["user_id"]

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_internships,
                COALESCE(
                    SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END),
                    0
                ) AS open_internships
            FROM internships
            WHERE industry_user_id = %s
            """,
            (industry_user_id,)
        )

        statistics = cursor.fetchone() or {
            "total_internships": 0,
            "open_internships": 0
        }

        cursor.execute(
            """
            SELECT
                i.internship_id,
                i.title,
                i.company_name,
                i.location,
                i.internship_type,
                i.duration,
                i.stipend,
                i.application_deadline,
                i.status,
                i.created_at,
                COUNT(ia.application_id) AS application_count
            FROM internships i
            LEFT JOIN internship_applications ia
                ON i.internship_id = ia.internship_id
            WHERE i.industry_user_id = %s
            GROUP BY
                i.internship_id,
                i.title,
                i.company_name,
                i.location,
                i.internship_type,
                i.duration,
                i.stipend,
                i.application_deadline,
                i.status,
                i.created_at
            ORDER BY i.created_at DESC
            """,
            (industry_user_id,)
        )

        internship_list = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_placements,
                COALESCE(
                    SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END),
                    0
                ) AS open_placements
            FROM placements
            WHERE industry_user_id = %s
            """,
            (industry_user_id,)
        )

        placement_statistics = cursor.fetchone() or {
            "total_placements": 0,
            "open_placements": 0
        }

        cursor.execute(
            """
            SELECT
                p.placement_id,
                p.job_title,
                p.company_name,
                p.location,
                p.employment_type,
                p.salary,
                p.application_deadline,
                p.status,
                p.created_at,
                COUNT(pa.application_id) AS application_count
            FROM placements p
            LEFT JOIN placement_applications pa
                ON p.placement_id = pa.placement_id
            WHERE p.industry_user_id = %s
            GROUP BY
                p.placement_id,
                p.job_title,
                p.company_name,
                p.location,
                p.employment_type,
                p.salary,
                p.application_deadline,
                p.status,
                p.created_at
            ORDER BY p.created_at DESC
            """,
            (industry_user_id,)
        )

        placement_list = cursor.fetchall()

        total_applications = sum(
            item.get("application_count", 0)
            for item in internship_list
        )

        return render_template(
            "industry_dashboard.html",
            full_name=session.get("full_name"),
            statistics=statistics,
            total_internships=statistics.get("total_internships", 0),
            open_internships=statistics.get("open_internships", 0),
            total_applications=total_applications,
            total_placements=placement_statistics.get("total_placements", 0),
            open_placements=placement_statistics.get("open_placements", 0),
            placements=placement_list,
            internships=internship_list,
            csrf_token=get_csrf_token()
        )

    except Exception as error:

        print("\n========== INDUSTRY DASHBOARD ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("===============================================\n")

        return (
            "Unable to load the industry dashboard. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# INDUSTRY POST NEW INTERNSHIP
# =========================================================

@app.route(
    "/industry/internship/new",
    methods=["GET", "POST"]
)
@industry_required
def post_internship():

    if request.method == "POST":

        if not valid_csrf_token():
            flash(
                "Your form session expired. Please try again.",
                "danger"
            )
            return redirect(url_for("post_internship"))

        title = request.form.get("title", "").strip()
        company_name = request.form.get(
            "company_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        required_skills = request.form.get(
            "required_skills", ""
        ).strip()

        eligibility = request.form.get(
            "eligibility", ""
        ).strip()

        location = request.form.get(
            "location", ""
        ).strip()

        internship_type = request.form.get(
            "internship_type", "On-site"
        ).strip()

        duration = request.form.get(
            "duration", ""
        ).strip()

        stipend = request.form.get(
            "stipend", ""
        ).strip()

        deadline_text = request.form.get(
            "application_deadline", ""
        ).strip()

        allowed_types = ["Remote", "On-site", "Hybrid"]

        if not title or not company_name or not description:
            flash(
                "Title, company name, and description are required.",
                "danger"
            )
            return render_template(
                "post_internship.html",
                csrf_token=get_csrf_token()
            )

        if internship_type not in allowed_types:
            flash(
                "Please select a valid internship type.",
                "danger"
            )
            return render_template(
                "post_internship.html",
                csrf_token=get_csrf_token()
            )

        deadline = None

        if deadline_text:
            try:
                deadline = date.fromisoformat(deadline_text)
            except ValueError:
                flash(
                    "Please enter a valid application deadline.",
                    "danger"
                )
                return render_template(
                    "post_internship.html",
                    csrf_token=get_csrf_token()
                )
            if deadline < date.today():
                flash(
                    "Application deadline cannot be in the past.",
                    "danger"
                )

                return render_template(
                    "post_internship.html",
                    csrf_token=get_csrf_token()
                )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO internships
                    (
                        industry_user_id,
                        title,
                        company_name,
                        description,
                        required_skills,
                        eligibility,
                        location,
                        internship_type,
                        duration,
                        stipend,
                        application_deadline
                    )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                """,
                (
                    session["user_id"],
                    title,
                    company_name,
                    description,
                    required_skills,
                    eligibility,
                    location,
                    internship_type,
                    duration,
                    stipend,
                    deadline
                )
            )

            connection.commit()

            flash(
                "Internship posted successfully!",
                "success"
            )

            return redirect(url_for("industry_dashboard"))

        except Exception as error:

            if connection is not None:
                try:
                    connection.rollback()
                except Exception:
                    pass

            print("\n========== POST INTERNSHIP ERROR ==========")
            print(repr(error))
            traceback.print_exc()
            print("============================================\n")

            flash(
                "Unable to post the internship. Please try again.",
                "danger"
            )

        finally:
            close_database(cursor, connection)

    return render_template(
        "post_internship.html",
        csrf_token=get_csrf_token()
    )


# =========================================================
# INDUSTRY VIEW INTERNSHIP APPLICATIONS
# =========================================================

@app.route(
    "/industry/internship/<int:internship_id>/applications"
)
@industry_required
def view_internship_applications(internship_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                internship_id,
                title,
                company_name,
                status
            FROM internships
            WHERE internship_id = %s
                AND industry_user_id = %s
            """,
            (
                internship_id,
                session["user_id"]
            )
        )

        internship = cursor.fetchone()

        if not internship:
            flash(
                "Internship not found or you do not have permission to view it.",
                "warning"
            )
            return redirect(url_for("industry_dashboard"))

        cursor.execute(
            """
            SELECT
                ia.application_id,
                ia.cover_letter,
                ia.status,
                ia.applied_at,
                u.full_name,
                u.email,
                up.institution,
                up.department
            FROM internship_applications ia
            INNER JOIN users u
                ON ia.student_id = u.id
            LEFT JOIN user_profiles up
                ON ia.student_id = up.user_id
            WHERE ia.internship_id = %s
            ORDER BY ia.applied_at DESC
            """,
            (internship_id,)
        )

        applications = cursor.fetchall()

        return render_template(
            "internship_applications.html",
            internship=internship,
            applications=applications,
            csrf_token=get_csrf_token()
        )

    except Exception as error:

        print("\n========== VIEW APPLICATIONS ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("==============================================\n")

        return (
            "Unable to load internship applications. "
            "Check the VS Code terminal for details.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# INDUSTRY UPDATE APPLICATION STATUS
# =========================================================

@app.route(
    "/industry/application/<int:application_id>/update",
    methods=["POST"]
)
@industry_required
def update_application_status(application_id):

    if not valid_csrf_token():
        flash(
            "Your form session expired. Please try again.",
            "danger"
        )
        return redirect(url_for("industry_dashboard"))

    new_status = request.form.get(
        "status", ""
    ).strip()

    allowed_statuses = [
        "Pending",
        "Shortlisted",
        "Rejected",
        "Accepted"
    ]

    if new_status not in allowed_statuses:
        flash(
            "Please select a valid application status.",
            "danger"
        )
        return redirect(url_for("industry_dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE internship_applications ia
            INNER JOIN internships i
                ON ia.internship_id = i.internship_id
            SET ia.status = %s
            WHERE ia.application_id = %s
                AND i.industry_user_id = %s
            """,
            (
                new_status,
                application_id,
                session["user_id"]
            )
        )

        connection.commit()

        if cursor.rowcount == 0:
            flash(
                "Application not found or you do not have permission to update it.",
                "warning"
            )
        else:
            flash(
                "Application status updated successfully.",
                "success"
            )

        return redirect(
            request.referrer
            if request.referrer
            else url_for("industry_dashboard")
        )

    except Exception as error:

        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        print("\n========== UPDATE APPLICATION ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("===============================================\n")

        flash(
            "Unable to update the application status.",
            "danger"
        )

        return redirect(url_for("industry_dashboard"))

    finally:
        close_database(cursor, connection)
        # =========================================================
# STUDENT PLACEMENT LISTING
# =========================================================

@app.route("/placements")
@student_required
def placements():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT technical_skills, professional_skills
            FROM student_skills
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )
        saved_skills = cursor.fetchone() or {}

        student_skills = (
            split_skills(saved_skills.get("technical_skills", ""))
            + split_skills(saved_skills.get("professional_skills", ""))
        )

        cursor.execute(
            """
            SELECT skills
            FROM user_profiles
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )
        profile = cursor.fetchone() or {}
        student_skills += split_skills(profile.get("skills", ""))

        cursor.execute(
            """
            SELECT
                p.placement_id,
                p.job_title,
                p.company_name,
                p.job_description,
                p.required_skills,
                p.eligibility,
                p.location,
                p.employment_type,
                p.salary,
                p.application_deadline,
                p.created_at,
                CASE
                    WHEN pa.application_id IS NULL THEN 0
                    ELSE 1
                END AS already_applied
            FROM placements p
            LEFT JOIN placement_applications pa
                ON p.placement_id = pa.placement_id
                AND pa.student_id = %s
            WHERE p.status = 'Open'
                AND (
                    p.application_deadline IS NULL
                    OR p.application_deadline >= CURDATE()
                )
            ORDER BY p.created_at DESC
            """,
            (session["user_id"],)
        )
        placement_list = cursor.fetchall()

        for placement in placement_list:
            percentage, matched_skills = calculate_skill_match(
                student_skills,
                placement.get("required_skills", "")
            )
            placement["match_percentage"] = percentage
            placement["matched_skills"] = matched_skills

        placement_list.sort(
            key=lambda item: item["match_percentage"],
            reverse=True
        )

        return render_template(
            "placements.html",
            placements=placement_list,
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        print("\n========== PLACEMENT LIST ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("===========================================\n")
        return (
            "Unable to load placements. Check the VS Code terminal.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# STUDENT PLACEMENT DETAILS
# =========================================================

@app.route("/placement/<int:placement_id>")
@student_required
def placement_details(placement_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                placement_id,
                job_title,
                company_name,
                job_description,
                required_skills,
                eligibility,
                location,
                employment_type,
                salary,
                application_deadline,
                status,
                created_at
            FROM placements
            WHERE placement_id = %s
            """,
            (placement_id,)
        )
        placement = cursor.fetchone()

        if not placement:
            flash("Placement opportunity not found.", "warning")
            return redirect(url_for("placements"))

        cursor.execute(
            """
            SELECT application_id, status, applied_at
            FROM placement_applications
            WHERE placement_id = %s AND student_id = %s
            """,
            (placement_id, session["user_id"])
        )
        application = cursor.fetchone()

        return render_template(
            "placement_details.html",
            placement=placement,
            application=application,
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        print("\n========== PLACEMENT DETAILS ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("==============================================\n")
        return (
            "Unable to load placement details. Check the server terminal.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# STUDENT APPLY FOR PLACEMENT
# =========================================================

@app.route(
    "/placement/<int:placement_id>/apply",
    methods=["POST"]
)
@student_required
def apply_placement(placement_id):

    if not valid_csrf_token():
        flash("Your form session expired. Please try again.", "danger")
        return redirect(url_for(
            "placement_details",
            placement_id=placement_id
        ))

    cover_letter = request.form.get("cover_letter", "").strip()
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT placement_id, status, application_deadline
            FROM placements
            WHERE placement_id = %s
            """,
            (placement_id,)
        )
        placement = cursor.fetchone()

        if not placement:
            flash("Placement opportunity not found.", "warning")
            return redirect(url_for("placements"))

        if placement["status"] != "Open":
            flash("This placement is no longer accepting applications.", "warning")
            return redirect(url_for(
                "placement_details",
                placement_id=placement_id
            ))

        deadline = placement.get("application_deadline")
        if deadline and deadline < date.today():
            flash("The application deadline for this placement has passed.", "warning")
            return redirect(url_for(
                "placement_details",
                placement_id=placement_id
            ))

        cursor.execute(
            """
            INSERT INTO placement_applications
                (placement_id, student_id, cover_letter)
            VALUES (%s, %s, %s)
            """,
            (placement_id, session["user_id"], cover_letter)
        )
        connection.commit()

        flash("Your placement application has been submitted successfully!", "success")
        return redirect(url_for(
            "placement_details",
            placement_id=placement_id
        ))

    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        if getattr(error, "errno", None) == 1062:
            flash("You have already applied for this placement.", "info")
        else:
            print("\n========== APPLY PLACEMENT ERROR ==========")
            print(repr(error))
            traceback.print_exc()
            print("===========================================\n")
            flash("Unable to submit your placement application.", "danger")

        return redirect(url_for(
            "placement_details",
            placement_id=placement_id
        ))

    finally:
        close_database(cursor, connection)


# =========================================================
# INDUSTRY POST NEW PLACEMENT
# =========================================================

@app.route(
    "/industry/placement/new",
    methods=["GET", "POST"]
)
@industry_required
def post_placement():

    if request.method == "POST":
        if not valid_csrf_token():
            flash("Your form session expired. Please try again.", "danger")
            return redirect(url_for("post_placement"))

        job_title = request.form.get("job_title", "").strip()
        company_name = request.form.get("company_name", "").strip()
        job_description = request.form.get("job_description", "").strip()
        required_skills = request.form.get("required_skills", "").strip()
        eligibility = request.form.get("eligibility", "").strip()
        location = request.form.get("location", "").strip()
        employment_type = request.form.get(
            "employment_type", "Full-time"
        ).strip()
        salary = request.form.get("salary", "").strip()
        deadline_text = request.form.get("application_deadline", "").strip()

        allowed_types = ["Full-time", "Part-time", "Contract"]

        if not job_title or not company_name or not job_description:
            flash("Job title, company name, and job description are required.", "danger")
            return render_template(
                "post_placement.html",
                csrf_token=get_csrf_token()
            )

        if employment_type not in allowed_types:
            flash("Please select a valid employment type.", "danger")
            return render_template(
                "post_placement.html",
                csrf_token=get_csrf_token()
            )

        deadline = None
        if deadline_text:
            try:
                deadline = date.fromisoformat(deadline_text)
            except ValueError:
                flash("Please enter a valid application deadline.", "danger")
                return render_template(
                    "post_placement.html",
                    csrf_token=get_csrf_token()
                )

            if deadline < date.today():
                flash("Application deadline cannot be in the past.", "danger")
                return render_template(
                    "post_placement.html",
                    csrf_token=get_csrf_token()
                )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO placements
                    (
                        industry_user_id,
                        job_title,
                        company_name,
                        job_description,
                        required_skills,
                        eligibility,
                        location,
                        employment_type,
                        salary,
                        application_deadline
                    )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    session["user_id"],
                    job_title,
                    company_name,
                    job_description,
                    required_skills,
                    eligibility,
                    location,
                    employment_type,
                    salary,
                    deadline
                )
            )
            connection.commit()
            flash("Placement opportunity posted successfully!", "success")
            return redirect(url_for("industry_dashboard"))

        except Exception as error:
            if connection is not None:
                try:
                    connection.rollback()
                except Exception:
                    pass
            print("\n========== POST PLACEMENT ERROR ==========")
            print(repr(error))
            traceback.print_exc()
            print("===========================================\n")
            flash("Unable to post the placement opportunity.", "danger")

        finally:
            close_database(cursor, connection)

    return render_template(
        "post_placement.html",
        csrf_token=get_csrf_token()
    )


# =========================================================
# INDUSTRY VIEW PLACEMENT APPLICATIONS
# =========================================================

@app.route(
    "/industry/placement/<int:placement_id>/applications"
)
@industry_required
def view_placement_applications(placement_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT placement_id, job_title, company_name, status
            FROM placements
            WHERE placement_id = %s AND industry_user_id = %s
            """,
            (placement_id, session["user_id"])
        )
        placement = cursor.fetchone()

        if not placement:
            flash(
                "Placement not found or you do not have permission to view it.",
                "warning"
            )
            return redirect(url_for("industry_dashboard"))

        cursor.execute(
            """
            SELECT
                pa.application_id,
                pa.cover_letter,
                pa.status,
                pa.applied_at,
                u.full_name,
                u.email,
                up.institution,
                up.department
            FROM placement_applications pa
            INNER JOIN users u ON pa.student_id = u.id
            LEFT JOIN user_profiles up ON pa.student_id = up.user_id
            WHERE pa.placement_id = %s
            ORDER BY pa.applied_at DESC
            """,
            (placement_id,)
        )
        applications = cursor.fetchall()

        return render_template(
            "placement_applications.html",
            placement=placement,
            applications=applications,
            csrf_token=get_csrf_token()
        )

    except Exception as error:
        print("\n========== VIEW PLACEMENT APPLICATIONS ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("========================================================\n")
        return (
            "Unable to load placement applications. Check the server terminal.",
            500
        )

    finally:
        close_database(cursor, connection)


# =========================================================
# INDUSTRY UPDATE PLACEMENT APPLICATION STATUS
# =========================================================

@app.route(
    "/industry/placement-application/<int:application_id>/update",
    methods=["POST"]
)
@industry_required
def update_placement_application_status(application_id):

    if not valid_csrf_token():
        flash("Your form session expired. Please try again.", "danger")
        return redirect(url_for("industry_dashboard"))

    new_status = request.form.get("status", "").strip()
    allowed_statuses = ["Pending", "Shortlisted", "Rejected", "Accepted"]

    if new_status not in allowed_statuses:
        flash("Please select a valid application status.", "danger")
        return redirect(url_for("industry_dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE placement_applications pa
            INNER JOIN placements p
                ON pa.placement_id = p.placement_id
            SET pa.status = %s
            WHERE pa.application_id = %s
                AND p.industry_user_id = %s
            """,
            (new_status, application_id, session["user_id"])
        )
        connection.commit()

        if cursor.rowcount == 0:
            flash(
                "Placement application not found or you do not have permission to update it.",
                "warning"
            )
        else:
            flash("Placement application status updated successfully.", "success")

        return redirect(
            request.referrer
            if request.referrer
            else url_for("industry_dashboard")
        )

    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass
        print("\n========== UPDATE PLACEMENT APPLICATION ERROR ==========")
        print(repr(error))
        traceback.print_exc()
        print("========================================================\n")
        flash("Unable to update the placement application status.", "danger")
        return redirect(url_for("industry_dashboard"))

    finally:
        close_database(cursor, connection)


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("home"))


# =========================================================
# RUN THE APPLICATION
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)
