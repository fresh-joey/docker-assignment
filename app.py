import os
import time

import pg8000.dbapi as pg8000
from flask import Flask, redirect, render_template_string, request, url_for
from urllib.parse import urlparse

app = Flask(__name__)
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://loveapp:loveapp@db:5432/lovecalculator"
)
DATABASE = urlparse(DATABASE_URL)

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Love Calculator</title>
  <style>
    :root{font-family:system-ui,-apple-system,sans-serif;color:#34243a;background:#fff5f7}
    *{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px}
    main{width:min(100%,560px);background:white;border-radius:24px;padding:36px;box-shadow:0 16px 50px #8f42621c}
    h1{margin:0 0 8px;color:#b52f68;font-size:2rem}p{color:#705d68;line-height:1.55}
    form{display:grid;gap:14px;margin:24px 0}label{font-weight:650}input{display:block;width:100%;margin-top:6px;padding:12px 14px;border:1px solid #e8d7df;border-radius:10px;font:inherit}
    button{border:0;border-radius:10px;background:#c83e75;color:white;font:inherit;font-weight:700;padding:13px;cursor:pointer}
    .result{background:#fff0f5;border-radius:14px;text-align:center;padding:18px;margin:20px 0}.score{font-size:2.8rem;font-weight:800;color:#bd326c}
    h2{font-size:1.1rem;margin-top:28px}ul{padding:0;list-style:none}li{padding:9px 0;border-bottom:1px solid #f2e8ec;color:#594952}
    small{color:#927f89}
  </style>
</head>
<body><main>
  <h1>💗 Love Calculator</h1><p>Enter two names for a little just-for-fun compatibility score. Your recent results are saved between restarts.</p>
  <form method="post">
    <label>Your name<input name="person1" maxlength="80" required value="{{ person1 }}" placeholder="e.g. Alex"></label>
    <label>Their name<input name="person2" maxlength="80" required value="{{ person2 }}" placeholder="e.g. Sam"></label>
    <button type="submit">Calculate compatibility</button>
  </form>
  {% if result %}<section class="result" aria-live="polite"><div class="score">{{ result.score }}%</div><strong>{{ result.person1 }} + {{ result.person2 }}</strong><p>{{ result.message }}</p></section>{% endif %}
  <h2>Recent calculations</h2>
  {% if history %}<ul>{% for item in history %}<li><strong>{{ item.person1 }} + {{ item.person2 }}</strong> — {{ item.score }}% <small>· {{ item.created_at.strftime('%b %d, %H:%M') }}</small></li>{% endfor %}</ul>{% else %}<p>No calculations yet. Try one above!</p>{% endif %}
  <small>For entertainment only ✨</small>
</main></body></html>"""


def connect_with_retry():
    for attempt in range(30):
        try:
            conn = pg8000.connect(
                host=DATABASE.hostname,
                port=DATABASE.port or 5432,
                database=DATABASE.path.lstrip("/"),
                user=DATABASE.username,
                password=DATABASE.password,
                timeout=5,
            )
            cur = conn.cursor()
            cur.execute("""CREATE TABLE IF NOT EXISTS calculations (
                    id BIGSERIAL PRIMARY KEY, person1 VARCHAR(80) NOT NULL,
                    person2 VARCHAR(80) NOT NULL, score INTEGER NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
            cur.close()
            conn.commit()
            return conn
        except pg8000.Error:
            if attempt == 29:
                raise
            time.sleep(2)


def calculate_score(first, second):
    # Stable for the same pair, while keeping the result lighthearted.
    names = "&".join(sorted((first.strip().casefold(), second.strip().casefold())))
    return 50 + sum((index + 1) * ord(char) for index, char in enumerate(names)) % 51


def result_message(score):
    if score >= 90:
        return "A sparkling match — keep being kind to each other!"
    if score >= 70:
        return "Lovely potential — good communication is the real magic."
    if score >= 50:
        return "There could be a connection. Get to know each other!"
    return "Every great story starts somewhere. Say hello!"


def recent_calculations():
    conn = connect_with_retry()
    try:
        cur = conn.cursor()
        cur.execute("SELECT person1, person2, score, created_at FROM calculations ORDER BY id DESC LIMIT 5")
        columns = [column[0] for column in cur.description]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]
        cur.close()
        return rows
    finally:
        conn.close()


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    person1 = person2 = ""
    if request.method == "POST":
        person1 = request.form.get("person1", "").strip()[:80]
        person2 = request.form.get("person2", "").strip()[:80]
        if person1 and person2:
            score = calculate_score(person1, person2)
            conn = connect_with_retry()
            try:
                cur = conn.cursor()
                cur.execute("INSERT INTO calculations (person1, person2, score) VALUES (%s, %s, %s)", (person1, person2, score))
                cur.close()
                conn.commit()
            finally:
                conn.close()
            result = {"person1": person1, "person2": person2, "score": score, "message": result_message(score)}
    return render_template_string(PAGE, result=result, history=recent_calculations(), person1=person1, person2=person2)


@app.get("/health")
def health():
    try:
        conn = connect_with_retry()
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
        finally:
            conn.close()
        return {"status": "ok"}
    except pg8000.Error:
        return {"status": "database unavailable"}, 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
