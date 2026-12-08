import os
import socket
import time
from flask import Flask, request, redirect, url_for, session, render_template_string
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "afl2_secret_key")


def get_db():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "db"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", "rootpass"),
        database=os.environ.get("DB_NAME", "afl2_db"),
    )


def init_db():
    for _ in range(15):
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL
                )
                """
            )
            conn.commit()
            cursor.close()
            conn.close()
            print("Database connected & table ready!")
            return
        except Exception as e:
            print("Waiting for MySQL...", e)
            time.sleep(3)


REGISTER_HTML = """
<h2>Register</h2>
{% if error %}<p>{{ error }}</p>{% endif %}
<form method="POST">
    <input type="text" name="username" placeholder="Username" required><br>
    <input type="password" name="password" placeholder="Password" required><br>
    <input type="password" name="confirm_password" placeholder="Confirm Password" required><br>
    <button type="submit">Register</button>
</form>
<p>Sudah punya akun? <a href="/login">Login di sini</a></p>
"""

LOGIN_HTML = """
<h2>Login</h2>
{% if error %}<p>{{ error }}</p>{% endif %}
<form method="POST">
    <input type="text" name="username" placeholder="Username" required><br>
    <input type="password" name="password" placeholder="Password" required><br>
    <button type="submit">Login</button>
</form>
<p>Belum punya akun? <a href="/register">Register di sini</a></p>
"""

DASHBOARD_HTML = """
<h2>Dashboard</h2>
<p>Selamat datang, <b>{{ username }}</b>!</p>
<p><small>Dilayani oleh container: {{ hostname }}</small></p>
<a href="/logout">Logout</a>
"""


@app.route("/")
def index():
    if "username" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        if password != confirm_password:
            error = "Password dan Confirm Password tidak sama!"
        else:
            try:
                conn = get_db()
                cursor = conn.cursor()
                hashed = generate_password_hash(password)
                cursor.execute(
                    "INSERT INTO users (username, password) VALUES (%s, %s)",
                    (username, hashed),
                )
                conn.commit()
                cursor.close()
                conn.close()
                return redirect(url_for("login"))
            except mysql.connector.IntegrityError:
                error = "Username sudah terdaftar!"
    return render_template_string(REGISTER_HTML, error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            error = "Username atau password salah!"
    return render_template_string(LOGIN_HTML, error=error)


@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("login"))
    return render_template_string(
        DASHBOARD_HTML,
        username=session["username"],
        hostname=socket.gethostname(),
    )


@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("login"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)