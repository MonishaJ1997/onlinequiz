from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config["SECRET_KEY"] = "quiz_secret123"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///quiz.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ===================
# MODELS
# ===================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

# ===================
# ROUTES
# ===================

@app.route("/")
def home():
    return render_template("home.html")

# ---------- Register ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        user = User(username=username, password=password)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

# ---------- Login ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["username"] = user.username
            flash("Welcome back, " + user.username, "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password", "danger")
    return render_template("login.html")

# ---------- Logout ----------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

# ---------- Dashboard ----------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    results = Result.query.filter_by(user_id=session["user_id"]).order_by(Result.date.desc()).all()
    return render_template("dashboard.html", results=results)

# ---------- Quiz ----------
@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Example quiz with static questions
    questions = [
        {"id": 1, "q": "What is 2 + 2?", "options": ["3", "4", "5"], "answer": "4"},
        {"id": 2, "q": "What is the capital of France?", "options": ["Berlin", "Madrid", "Paris"], "answer": "Paris"},
        {"id": 3, "q": "Which is the largest planet?", "options": ["Earth", "Mars", "Jupiter"], "answer": "Jupiter"},
    ]

    if request.method == "POST":
        score = 0
        for q in questions:
            chosen = request.form.get(str(q["id"]))
            if chosen == q["answer"]:
                score += 1

        # Save result in DB
        result = Result(user_id=session["user_id"], score=score)
        db.session.add(result)
        db.session.commit()

        flash(f"You completed the quiz! Your score: {score}", "success")
        return redirect(url_for("results"))

    return render_template("quiz.html", questions=questions)

# ---------- Results ----------
@app.route("/results")
def results():
    if "user_id" not in session:
        return redirect(url_for("login"))

    last_result = Result.query.filter_by(user_id=session["user_id"]).order_by(Result.date.desc()).first()
    return render_template("results.html", result=last_result)

# ===================
# MAIN
# ===================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
