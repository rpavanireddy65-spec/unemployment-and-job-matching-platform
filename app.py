from flask import Flask, render_template, request, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db, create_tables

app = Flask(__name__)
app.secret_key = "change-this-to-a-random-secret-key"

create_tables()


@app.route("/")
def home():
    return render_template("index.html")


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        role = request.form["role"]
        skills = request.form.get("skills", "")

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO users (name, email, password, role, skills)
                VALUES (?, ?, ?, ?, ?)
            """, (name, email, password, role, skills))

            conn.commit()
            flash("Registration successful! Please login.")

        except Exception:
            flash("Email already registered.")

        finally:
            conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# Dashboard
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    jobs = conn.execute(
        "SELECT * FROM jobs ORDER BY id DESC"
    ).fetchall()

    applications = conn.execute("""
        SELECT applications.*, jobs.title, jobs.company
        FROM applications
        JOIN jobs ON applications.job_id = jobs.id
        WHERE applications.user_id = ?
    """, (session["user_id"],)).fetchall()

    conn.close()

    matched_jobs = []

    if user["role"] == "jobseeker":
        user_skills = {
            skill.strip().lower()
            for skill in user["skills"].split(",")
            if skill.strip()
        }

        for job in jobs:
            job_skills = {
                skill.strip().lower()
                for skill in job["skills"].split(",")
                if skill.strip()
            }

            if job_skills:
                score = len(user_skills & job_skills)
                percentage = round(score / len(job_skills) * 100)

                if percentage > 0:
                    matched_jobs.append({
                        "job": job,
                        "percentage": percentage
                    })

        matched_jobs.sort(
            key=lambda item: item["percentage"],
            reverse=True
        )

    conn.close()

    return render_template(
        "dashboard.html",
        user=user,
        jobs=jobs,
        matched_jobs=matched_jobs,
        applications=applications
    )


# Post a job
@app.route("/post-job", methods=["POST"])
def post_job():
    if session.get("role") != "employer":
        flash("Only employers can post jobs.")
        return redirect(url_for("dashboard"))

    title = request.form["title"]
    company = request.form["company"]
    location = request.form["location"]
    skills = request.form["skills"]
    description = request.form["description"]

    conn = get_db()

    conn.execute("""
        INSERT INTO jobs
        (title, company, location, skills, description, employer_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        title, company, location, skills,
        description, session["user_id"]
    ))

    conn.commit()
    conn.close()

    flash("Job posted successfully!")
    return redirect(url_for("dashboard"))


# Apply for a job
@app.route("/apply/<int:job_id>", methods=["POST"])
def apply(job_id):
    if session.get("role") != "jobseeker":
        flash("Please login as a job seeker to apply.")
        return redirect(url_for("login"))

    conn = get_db()

    try:
        conn.execute("""
            INSERT INTO applications (user_id, job_id)
            VALUES (?, ?)
        """, (session["user_id"], job_id))

        conn.commit()
        flash("Application submitted successfully!")

    except Exception:
        flash("You have already applied for this job.")

    finally:
        conn.close()

    return redirect(url_for("dashboard"))


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)