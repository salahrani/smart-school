import os, io, json, hmac, time, base64, hashlib, secrets, sqlite3, uuid
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pypdf import PdfReader
import rag

load_dotenv()
ROOT = Path(__file__).parent
UP = ROOT / "uploads"; UP.mkdir(exist_ok=True)
SECRET = (os.getenv("SECRET_KEY") or secrets.token_hex(32)).encode()

def db(sql, *a):
    con = sqlite3.connect(ROOT / "school.db"); con.row_factory = sqlite3.Row
    try:
        with con:
            cur = con.execute(sql, a)
            return [dict(r) for r in cur.fetchall()] if cur.description else cur.lastrowid
    finally:
        con.close()

def hpw(p, salt=None):
    salt = salt or secrets.token_hex(8)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", p.encode(), salt.encode(), 200_000).hex()

def init():
    for s in (ROOT.parent / "database/schema.sql").read_text().split(";"):
        if s.strip(): db(s)
    pw = os.getenv("DEMO_PASSWORD")
    if not db("SELECT 1 FROM users") and pw:
        sid = db("INSERT INTO subjects(name) VALUES('العلوم')")
        for u, n, r, s in [("admin", "إدارة المدرسة", "admin", None), ("teacher", "معلم العلوم", "teacher", sid), ("student", "طالب تجريبي", "student", None)]:
            db("INSERT INTO users(username,name,password,role,subject_id) VALUES(?,?,?,?,?)", u, n, hpw(pw), r, s)
init()

app = FastAPI(title="Smart School")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")], allow_methods=["*"], allow_headers=["*"])

def sign(s): return hmac.new(SECRET, s.encode(), hashlib.sha256).hexdigest()

def auth(*roles):
    def dep(authorization: str = Header("")):
        try:
            body, sig = authorization.removeprefix("Bearer ").split(".")
            assert hmac.compare_digest(sig, sign(body))
            uid, exp = json.loads(base64.urlsafe_b64decode(body))
            assert exp > time.time()
            u = db("SELECT id,name,role,subject_id FROM users WHERE id=?", uid)[0]
        except Exception:
            raise HTTPException(401, "سجّل الدخول من جديد")
        if roles and u["role"] not in roles: raise HTTPException(403, "لا تملك الصلاحية")
        return u
    return dep

@app.post("/login")
def login(d: dict):
    r = db("SELECT * FROM users WHERE username=?", str(d.get("username", "")))
    if not r or not hmac.compare_digest(hpw(str(d.get("password", "")), r[0]["password"].split("$")[0]), r[0]["password"]):
        raise HTTPException(401, "بيانات الدخول غير صحيحة")
    body = base64.urlsafe_b64encode(json.dumps([r[0]["id"], time.time() + 28800]).encode()).decode()
    return {"token": f"{body}.{sign(body)}", "name": r[0]["name"], "role": r[0]["role"]}

@app.get("/subjects")
def subjects(u=Depends(auth())): return db("SELECT * FROM subjects")

@app.post("/subjects")
def add_subject(d: dict, u=Depends(auth("admin"))):
    try: db("INSERT INTO subjects(name) VALUES(?)", d["name"].strip())
    except sqlite3.IntegrityError: raise HTTPException(400, "المادة موجودة")

@app.get("/users")
def users(u=Depends(auth("admin"))): return db("SELECT id,username,name,role,subject_id FROM users")

@app.post("/users")
def add_user(d: dict, u=Depends(auth("admin"))):
    if d.get("role") not in ("teacher", "student") or len(d.get("password", "")) < 8 or (d["role"] == "teacher" and not d.get("subject_id")):
        raise HTTPException(400, "كلمة المرور 8 أحرف على الأقل، والمعلم يحتاج مادة")
    try: db("INSERT INTO users(username,name,password,role,subject_id) VALUES(?,?,?,?,?)", d["username"], d["name"], hpw(d["password"]), d["role"], d.get("subject_id") if d["role"] == "teacher" else None)
    except sqlite3.IntegrityError: raise HTTPException(400, "اسم المستخدم مستخدم")

@app.delete("/users/{uid}")
def del_user(uid: int, u=Depends(auth("admin"))): db("DELETE FROM users WHERE id=? AND role!='admin'", uid)

@app.get("/materials")
def materials(u=Depends(auth())):
    return db("SELECT m.id,m.title,COALESCE(s.name,'عام') subject FROM materials m LEFT JOIN subjects s ON s.id=m.subject_id WHERE filename IS NOT NULL")

@app.post("/materials")
def upload(file: UploadFile, title: str = Form(...), u=Depends(auth("admin", "teacher"))):
    data = file.file.read(15_000_001)
    if len(data) > 15_000_000 or not data.startswith(b"%PDF"): raise HTTPException(400, "ملف PDF فقط بحد 15MB")
    try: pages = [rag.unicodedata.normalize("NFKC", p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages]
    except Exception: raise HTTPException(400, "تعذرت قراءة الملف")
    if not any(p.strip() for p in pages): raise HTTPException(400, "لا يوجد نص (ملف ممسوح ضوئياً يحتاج OCR)")
    name = uuid.uuid4().hex + ".pdf"; (UP / name).write_bytes(data)
    mid = db("INSERT INTO materials(title,subject_id,filename,uploaded_by) VALUES(?,?,?,?)", title, u["subject_id"], name, u["id"])
    for n, text in enumerate(pages, 1):
        for i in range(0, len(text), 1000):
            db("INSERT INTO chunks(material_id,page,content) VALUES(?,?,?)", mid, n, text[i:i + 1200])

@app.get("/materials/{mid}/file")
def download(mid: int, u=Depends(auth())):
    r = db("SELECT * FROM materials WHERE id=? AND filename IS NOT NULL", mid)
    if not r: raise HTTPException(404)
    return FileResponse(UP / r[0]["filename"], media_type="application/pdf")

def chunks_for(sid):
    return db("SELECT c.content,c.page,m.title FROM chunks c JOIN materials m ON m.id=c.material_id WHERE m.subject_id=? OR m.subject_id IS NULL", sid)

@app.post("/chat")
def chat(d: dict, u=Depends(auth("student"))):
    q, sid = str(d.get("question", "")).strip()[:500], d.get("subject_id")
    if not q or not db("SELECT 1 FROM subjects WHERE id=?", sid): raise HTTPException(400, "اختر المادة واكتب سؤالك")
    status, text = rag.answer(q, chunks_for(sid))
    if status == "offtopic": text = "عذراً، أنا مخصص للأسئلة الدراسية فقط ولا أستطيع الإجابة عن هذا السؤال."
    if status == "pending":
        text = "لم أجد الإجابة في ملفات المدرسة، فأرسلت سؤالك إلى معلم المادة وسجلته في قائمة الانتظار."
        db("INSERT INTO pending_questions(student_id,subject_id,question) VALUES(?,?,?)", u["id"], sid, q)
    db("INSERT INTO chat_logs(student_id,subject_id,question,answer,status) VALUES(?,?,?,?,?)", u["id"], sid, q, text, status)
    return {"answer": text}

@app.get("/my-answers")
def mine(u=Depends(auth("student"))): return db("SELECT question,answer FROM pending_questions WHERE student_id=? ORDER BY id DESC", u["id"])

@app.get("/teacher")
def teacher(u=Depends(auth("teacher"))):
    s = u["subject_id"]
    return {"pending": db("SELECT p.id,p.question,u.name FROM pending_questions p JOIN users u ON u.id=p.student_id WHERE p.subject_id=? AND p.answer IS NULL", s),
        "logs": db("SELECT l.id,u.name,l.question,l.answer FROM chat_logs l JOIN users u ON u.id=l.student_id WHERE l.subject_id=? ORDER BY l.id DESC LIMIT 100", s),
        "students": db("SELECT u.name,COUNT(*) questions,(SELECT ROUND(AVG(100.0*score/total)) FROM quizzes WHERE student_id=u.id AND subject_id=? AND score IS NOT NULL) quiz FROM chat_logs l JOIN users u ON u.id=l.student_id WHERE l.subject_id=? GROUP BY u.id", s, s)}

@app.post("/pending/{pid}")
def reply(pid: int, d: dict, u=Depends(auth("teacher"))):
    r = db("SELECT * FROM pending_questions WHERE id=? AND subject_id=? AND answer IS NULL", pid, u["subject_id"])
    a = str(d.get("answer", "")).strip()
    if not r or not a: raise HTTPException(400, "إجابة غير صالحة")
    db("UPDATE pending_questions SET answer=? WHERE id=?", a, pid)
    mid = db("INSERT INTO materials(title,subject_id,uploaded_by) VALUES('إجابة المعلم',?,?)", u["subject_id"], u["id"])
    db("INSERT INTO chunks(material_id,page,content) VALUES(?,1,?)", mid, r[0]["question"] + "\n" + a)

@app.post("/quiz")
def quiz(d: dict, u=Depends(auth("student"))):
    ch = chunks_for(d.get("subject_id"))
    n = min(max(int(d.get("count") or 5), 1), 20)
    qs = rag.make_quiz(ch, n, d.get("difficulty", "متوسط")) if ch else []
    if not qs: raise HTTPException(400, "لا يوجد محتوى كافٍ لهذه المادة")
    qid = db("INSERT INTO quizzes(student_id,subject_id,difficulty,questions,total) VALUES(?,?,?,?,?)", u["id"], d["subject_id"], d.get("difficulty"), json.dumps(qs, ensure_ascii=False), len(qs))
    return {"id": qid, "questions": [{"q": x["q"], "options": x["options"]} for x in qs]}

@app.post("/quiz/{qid}")
def grade(qid: int, d: dict, u=Depends(auth("student"))):
    r = db("SELECT * FROM quizzes WHERE id=? AND student_id=? AND score IS NULL", qid, u["id"])
    if not r: raise HTTPException(400, "تم التصحيح سابقاً")
    score = sum(a == q["correct"] for a, q in zip(d.get("answers", []), json.loads(r[0]["questions"])))
    db("UPDATE quizzes SET score=? WHERE id=?", score, qid)
    return {"score": score, "total": r[0]["total"]}

@app.get("/stats")
def stats(u=Depends(auth("admin"))):
    return {"students": db("SELECT COUNT(*) n FROM users WHERE role='student'")[0]["n"],
        "questions": db("SELECT COUNT(*) n FROM chat_logs")[0]["n"],
        "top": db("SELECT s.name,COUNT(*) n FROM chat_logs l JOIN subjects s ON s.id=l.subject_id GROUP BY s.id ORDER BY n DESC LIMIT 5")}
