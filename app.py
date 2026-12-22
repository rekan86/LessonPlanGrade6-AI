import base64, json, os, uuid
import pymysql
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, send_file
import ai, docfill

load_dotenv()
app = Flask(__name__)

def db(sql, args=(), one=False):
    con = pymysql.connect(host=os.getenv("DB_HOST", "localhost"), user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""), database="lesson_ai", charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor, autocommit=True)
    with con, con.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone() if one else cur.fetchall()

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/generate")
def generate():
    d = request.get_json()
    try:
        last = db("SELECT data FROM plans ORDER BY id DESC LIMIT 1", one=True)
        if last:
            example = json.dumps(json.loads(last["data"])["days"][0], ensure_ascii=False)
        else:
            t = docfill.Document("template.docx").tables[1]
            example = "\n".join(t.cell(1, c).text for c in range(1, 6))
        os.makedirs("uploads", exist_ok=True)
        for lesson in d["lessons"]:
            for img in lesson.get("images", []):
                with open(f"uploads/{lesson['day']}_{uuid.uuid4().hex}.jpg", "wb") as out:
                    out.write(base64.b64decode(img))
        days, used, errors = ai.generate(d["topic"], d["lessons"], example)
        return jsonify(days=days, used=used, errors=errors)
    except Exception as e:
        return jsonify(error=str(e)), 400

@app.post("/download")
def download():
    d = request.get_json()
    info, days = d["info"], d["days"]
    db("INSERT INTO plans (week, topic, data) VALUES (%s,%s,%s)",
       (info["week"], info["topic"], json.dumps(d, ensure_ascii=False)))
    return send_file(docfill.build(info, days), as_attachment=True, download_name="Lesson_Plan.docx")

@app.get("/plans")
def plans():
    return jsonify(db("SELECT id, week, topic FROM plans ORDER BY id DESC LIMIT 30"))

@app.get("/plans/<int:pid>")
def plan(pid):
    return jsonify(json.loads(db("SELECT data FROM plans WHERE id=%s", (pid,), one=True)["data"]))

if __name__ == "__main__":
    app.run(port=5000)
