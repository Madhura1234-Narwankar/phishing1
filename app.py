from flask import Flask, request, render_template
import sqlite3
import re
import os

app = Flask(__name__)

# -----------------------------
# DATABASE PATH
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "phishing.db")

# -----------------------------
# INIT DATABASE
# -----------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT,
            label TEXT
        )
    ''')
    conn.commit()
    conn.close()

# -----------------------------
# DETECTION LOGIC
# -----------------------------
def predict_url(url):
    url = url.lower()

    patterns = [
        r'@', r'//.*//', r'http[s]?://\d',
        r'login', r'verify', r'update',
        r'free', r'bit\.ly|tinyurl', r'-'
    ]

    score = 0
    for p in patterns:
        if re.search(p, url):
            score += 1

    if score >= 2:
        return "phishing"
    else:
        return "safe"

# -----------------------------
# SAVE TO DB
# -----------------------------
def save_url(url, label):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO urls (url, label) VALUES (?, ?)", (url, label))
    conn.commit()
    conn.close()

# -----------------------------
# SAVE TO FILE
# -----------------------------
def save_to_file(url, label):
    with open("urls.txt", "a") as f:
        f.write(f"{url},{label}\n")

# -----------------------------
# HOME PAGE
# -----------------------------
@app.route('/')
def home():
    return render_template("index.html")

# -----------------------------
# CHECK URL
# -----------------------------
@app.route('/check', methods=['POST'])
def check():
    url = request.form.get('url')

    if not url:
        return render_template("index.html")

    result = predict_url(url)
    save_url(url, result)
    save_to_file(url, result)

    return render_template("index.html", result=result)

# -----------------------------
# RUN SERVER
# -----------------------------
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)