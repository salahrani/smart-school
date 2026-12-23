CREATE TABLE IF NOT EXISTS subjects(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN('admin','teacher','student')),
 subject_id INTEGER REFERENCES subjects(id));
CREATE TABLE IF NOT EXISTS materials(id INTEGER PRIMARY KEY, title TEXT NOT NULL, subject_id INTEGER REFERENCES subjects(id),
 filename TEXT, uploaded_by INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, material_id INTEGER REFERENCES materials(id), page INTEGER, content TEXT);
CREATE TABLE IF NOT EXISTS chat_logs(id INTEGER PRIMARY KEY, student_id INTEGER, subject_id INTEGER, question TEXT,
 answer TEXT, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS pending_questions(id INTEGER PRIMARY KEY, student_id INTEGER, subject_id INTEGER,
 question TEXT, answer TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS quizzes(id INTEGER PRIMARY KEY, student_id INTEGER, subject_id INTEGER, difficulty TEXT,
 questions TEXT, score INTEGER, total INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
