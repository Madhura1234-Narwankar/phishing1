from flask import Flask, request, render_template, jsonify
import sqlite3
import csv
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
            url TEXT NOT NULL,
            label TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# -----------------------------
# DETECTION LOGIC
# -----------------------------
def predict_url(url):
    url = url.lower()
    phishing_indicators = [
        r'@', r'//.*//', r'http[s]?://\d', r'login',
        r'confirm', r'update', r'free', r'bit\.ly|tinyurl', r'-'
    ]

    score = 0
    for pattern in phishing_indicators:
        if re.search(pattern, url):
            score += 1

    if score >= 2:
        return 'phishing', min(60 + score * 10, 99)

    return 'safe', 85

# -----------------------------
# DATABASE FUNCTIONS
# -----------------------------
def save_url(url, label):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO urls (url, label) VALUES (?, ?)', (url, label))
    conn.commit()
    conn.close()

def get_all_urls():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT url, label FROM urls ORDER BY id DESC')
    data = c.fetchall()
    conn.close()
    return data

def get_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM urls WHERE label="safe"')
    safe_count = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM urls WHERE label="phishing"')
    phishing_count = c.fetchone()[0]
    conn.close()
    return safe_count, phishing_count

# -----------------------------
# FILE SAVE
# -----------------------------
def save_to_file(url, label):
    with open("urls.txt", "a") as f:
        f.write(f"{url},{label}\n")

# -----------------------------
# HOME PAGE
# -----------------------------
@app.route('/')
def home():
    urls = get_all_urls()
    safe_count, phishing_count = get_stats()

    return render_template("index.html",
                           urls=urls,
                           safe_count=safe_count,
                           phishing_count=phishing_count)

# -----------------------------
# CHECK ROUTE
# -----------------------------
@app.route('/check', methods=['POST'])
def check():
    url = request.form.get('url')

    if url:
        label, confidence = predict_url(url)
        save_url(url, label)
        save_to_file(url, label)

    return home()

# -----------------------------
# API (OPTIONAL)
# -----------------------------
@app.route("/api/predict", methods=["POST"])
def api_predict():
    data = request.get_json()

    url = data.get("message")
    label, confidence = predict_url(url)

    save_url(url, label)
    save_to_file(url, label)

    return jsonify({
        "prediction": label,
        "confidence": confidence
    })

# -----------------------------
# EXPORT CSV
# -----------------------------
@app.route('/export')
def export():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT url, label FROM urls')
    data = c.fetchall()
    conn.close()

    with open("export.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["URL", "Label"])
        writer.writerows(data)

    return "Exported Successfully"

# -----------------------------
# START SERVER
# -----------------------------
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)