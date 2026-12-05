import sqlite3, os, uuid
from flask import Flask, render_template, request, redirect, session, g
app = Flask(__name__)
app.secret_key = "jspm-jims-123"
DATABASE = "jspm.db"

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e):
    db = g.pop('db', None)
    if db: db.close()

def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, prn TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, course TEXT DEFAULT 'MBA')")
    db.execute("CREATE TABLE IF NOT EXISTS admins (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS teachers (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, name TEXT, password TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, date TEXT, venue TEXT, description TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS passes (id INTEGER PRIMARY KEY AUTOINCREMENT, student_prn TEXT, event_id INTEGER, pass_code TEXT UNIQUE, status TEXT DEFAULT 'CONFIRMED', entry_time TEXT, exit_time TEXT)")
    db.execute("INSERT OR IGNORE INTO students (prn, name, password, course) VALUES ('JIMS001','Sushant Talape','1234','MBA')")
    db.execute("INSERT OR IGNORE INTO students (prn, name, password, course) VALUES ('JIMS002','Test Student','1234','MCA')")
    db.execute("INSERT OR IGNORE INTO admins (username, password) VALUES ('admin','admin123')")
    db.execute("INSERT OR IGNORE INTO teachers (username, name, password) VALUES ('teacher1','Prof. Sharma','teach123')")
    db.execute("INSERT OR IGNORE INTO events (title, date, venue, description) VALUES ('Annual Fest 2026','2026-12-20','Main Ground','Cultural Fest + DJ Night')")
    db.execute("INSERT OR IGNORE INTO events (title, date, venue, description) VALUES ('Tech Seminar','2026-12-22','Seminar Hall','AI & Placement Talk')")
    db.commit(); db.close()

init_db()

@app.route('/')
def index():
    db=get_db(); events=db.execute("SELECT * FROM events").fetchall()
    return render_template('index.html', events=events)

@app.route('/student-login', methods=['POST'])
def student_login():
    db=get_db(); user=db.execute("SELECT * FROM students WHERE prn=? AND password=?", (request.form.get('prn'), request.form.get('password'))).fetchone()
    if user:
        session['user']=dict(user); session['role']='student'; return redirect('/dashboard')
    return "<h3>Wrong PRN! <a href='/'>Back</a></h3>"

@app.route('/teacher-login', methods=['POST'])
def teacher_login():
    db=get_db(); t=db.execute("SELECT * FROM teachers WHERE username=? AND password=?", (request.form.get('username'), request.form.get('password'))).fetchone()
    if t:
        session['user']=dict(t); session['role']='teacher'; return redirect('/teacher-dashboard')
    return "<h3>Wrong Teacher Login! <a href='/'>Back</a></h3>"

@app.route('/admin-login', methods=['POST'])
def admin_login():
    db=get_db(); admin=db.execute("SELECT * FROM admins WHERE username=? AND password=?", (request.form.get('username'), request.form.get('password'))).fetchone()
    if admin:
        session['user']=dict(admin); session['role']='admin'; return redirect('/dashboard')
    return "<h3>Wrong Admin! <a href='/'>Back</a></h3>"

@app.route('/dashboard')
def dashboard():
    if 'user' not in session: return redirect('/')
    db=get_db(); events=db.execute("SELECT * FROM events").fetchall()
    my_passes=[]
    if session['role']=='student':
        my_passes=db.execute("SELECT passes.*, events.title, events.date, events.venue FROM passes JOIN events ON passes.event_id=events.id WHERE student_prn=?", (session['user']['prn'],)).fetchall()
    students=[]
    if session['role']=='admin':
        students=db.execute("SELECT * FROM students").fetchall()
        all_passes=db.execute("SELECT passes.*, students.name, events.title FROM passes JOIN students ON passes.student_prn=students.prn JOIN events ON passes.event_id=events.id").fetchall()
        return render_template('dashboard.html', user=session['user'], role=session['role'], students=students, events=events, all_passes=all_passes)
    return render_template('dashboard.html', user=session['user'], role=session['role'], events=events, my_passes=my_passes)

@app.route('/confirm-event/<int:event_id>')
def confirm_event(event_id):
    if 'user' not in session or session['role']!='student': return redirect('/')
    db=get_db(); prn=session['user']['prn']
    exist=db.execute("SELECT * FROM passes WHERE student_prn=? AND event_id=?", (prn, event_id)).fetchone()
    if not exist:
        code="JIMS-"+str(uuid.uuid4())[:8].upper()
        db.execute("INSERT INTO passes (student_prn, event_id, pass_code) VALUES (?,?,?)", (prn, event_id, code)); db.commit()
    return redirect('/dashboard')

@app.route('/teacher-dashboard')
def teacher_dashboard():
    if 'user' not in session or session['role']!='teacher': return redirect('/')
    db=get_db(); events=db.execute("SELECT * FROM events").fetchall()
    passes=db.execute("SELECT passes.*, students.name, students.course, events.title FROM passes JOIN students ON passes.student_prn=students.prn JOIN events ON passes.event_id=events.id ORDER BY passes.id DESC").fetchall()
    return render_template('teacher_dashboard.html', user=session['user'], events=events, passes=passes)

@app.route('/mark-entry/<int:pass_id>')
def mark_entry(pass_id):
    if session.get('role') not in ['teacher','admin']: return redirect('/')
    db=get_db(); db.execute("UPDATE passes SET status='ENTERED', entry_time=datetime_now() WHERE id=?", (pass_id,)); db.commit(); return redirect('/teacher-dashboard' if session['role']=='teacher' else '/dashboard')

@app.route('/mark-exit/<int:pass_id>')
def mark_exit(pass_id):
    if session.get('role') not in ['teacher','admin']: return redirect('/')
    db=get_db(); db.execute("UPDATE passes SET status='EXITED', exit_time=datetime_now() WHERE id=?", (pass_id,)); db.commit(); return redirect('/teacher-dashboard' if session['role']=='teacher' else '/dashboard')

def datetime_now():
    from datetime import datetime; return datetime.now().strftime("%d-%m %H:%M")

@app.route('/create-event', methods=['POST'])
def create_event():
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("INSERT INTO events (title, date, venue, description) VALUES (?,?,?,?)", (request.form.get('title'), request.form.get('date'), request.form.get('venue'), request.form.get('description'))); db.commit(); return redirect('/dashboard')

@app.route('/logout')
def logout(): session.clear(); return redirect('/')