from flask import Flask, request, render_template_string, jsonify
import sqlite3
import csv
import re
import os

app = Flask(__name__)

# -----------------------------
# DATABASE PATH (SAFE)
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "phishing.db")

# -----------------------------
# INIT DATABASE (AUTO SAFE)
# -----------------------------
def init_db():
    try:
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
    except Exception as e:
        print("DB ERROR:", e)

# -----------------------------
# DETECTION LOGIC
# -----------------------------
def predict_url(url):
    try:
        url = url.lower()
        phishing_indicators = [
            r'@', r'//.*//', r'http[s]?://\d', r'login', r'confirm',
            r'update', r'free', r'bit\.ly|tinyurl', r'-'
        ]
        score = 0
        for pattern in phishing_indicators:
            if re.search(pattern, url):
                score += 1

        if score >= 2:
            return 'phishing', min(60 + score * 10, 99)

        return 'safe', 85

    except:
        return 'safe', 50  # fallback

# -----------------------------
# DATABASE FUNCTIONS (SAFE)
# -----------------------------
def save_url(url, label):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO urls (url, label) VALUES (?, ?)', (url, label))
        conn.commit()
        conn.close()
    except:
        pass

def get_all_urls():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT url, label FROM urls ORDER BY id DESC')
        data = c.fetchall()
        conn.close()
        return data
    except:
        return []

def get_stats():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM urls WHERE label="safe"')
        safe_count = c.fetchone()[0]
        c.execute('SELECT COUNT(*) FROM urls WHERE label="phishing"')
        phishing_count = c.fetchone()[0]
        conn.close()
        return safe_count, phishing_count
    except:
        return 0, 0

# -----------------------------
# FILE SAVE
# -----------------------------
def save_to_file(url, label):
    try:
        with open("urls.txt", "a") as f:
            f.write(f"{url},{label}\n")
    except:
        pass

# -----------------------------
# API (TKINTER)
# -----------------------------
@app.route("/api/predict", methods=["POST"])
def api_predict():
    data = request.get_json()

    if not data or "message" not in data:
        return jsonify({"error": "Invalid input"}), 400

    url = data.get("message")

    label, confidence = predict_url(url)
    save_url(url, label)
    save_to_file(url, label)

    return jsonify({
        "prediction": label,
        "confidence": confidence
    })

# -----------------------------
# HOME PAGE (100% FIXED)
# -----------------------------
@app.route('/')
def home():
    urls = get_all_urls()
    safe_count, phishing_count = get_stats()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Phishing Detector</title>
    </head>
    <body style="font-family:Arial;text-align:center;">
        <h1>Phishing Detection Dashboard</h1>

        <form method="POST" action="/check">
            <input name="url" placeholder="Enter URL" required>
            <button type="submit">Check</button>
        </form>

        <h3>Safe: {{safe_count}} | Phishing: {{phishing_count}}</h3>

        <h3>History</h3>
        <ul>
        {% for url,label in urls %}
            <li>{{url}} → <b>{{label}}</b></li>
        {% endfor %}
        </ul>
    </body>
    </html>
    """, urls=urls, safe_count=safe_count, phishing_count=phishing_count)

# -----------------------------
# CHECK ROUTE
# -----------------------------
@app.route('/check', methods=['POST'])
def check():
    try:
        url = request.form.get('url')

        if not url:
            return home()

        label, confidence = predict_url(url)
        save_url(url, label)
        save_to_file(url, label)

        return home()

    except:
        return home()

# -----------------------------
# EXPORT CSV
# -----------------------------
@app.route('/export')
def export():
    try:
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

    except:
        return "Error in Export"

# -----------------------------
# START SERVER (IMPORTANT)
# -----------------------------
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)