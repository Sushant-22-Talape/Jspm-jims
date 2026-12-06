import sqlite3, os, uuid
from flask import Flask, render_template, request, redirect, session, g
from datetime import datetime
app = Flask(__name__)
app.secret_key = "jspm-jims-123"
DATABASE = "jspm.db"

# --- DYNAMIC DEVELOPERS NAME ---
DEVELOPERS = ["Sushant Talape", "Om Lande"]
DEVELOPERS_TEXT = "Sushant Talape & Om Lande"

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e):
    db = g.pop('db', None)
    if db: db.close()

def now(): return datetime.now().strftime("%d-%m-%Y %H:%M")

def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, prn TEXT UNIQUE, name TEXT, password TEXT, course TEXT, phone TEXT, year TEXT DEFAULT 'MBA-I')")
    db.execute("CREATE TABLE IF NOT EXISTS teachers (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, name TEXT, password TEXT, department TEXT DEFAULT 'MBA')")
    db.execute("CREATE TABLE IF NOT EXISTS admins (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS clubs (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, head_teacher TEXT, description TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, category TEXT DEFAULT 'Cultural', date TEXT, venue TEXT, description TEXT, max_seats INTEGER DEFAULT 100, club_id INTEGER, created_by TEXT, status TEXT DEFAULT 'Upcoming', club_name TEXT DEFAULT '')")
    db.execute("CREATE TABLE IF NOT EXISTS passes (id INTEGER PRIMARY KEY AUTOINCREMENT, student_prn TEXT, event_id INTEGER, pass_code TEXT UNIQUE, status TEXT DEFAULT 'CONFIRMED', entry_time TEXT, exit_time TEXT, is_volunteer INTEGER DEFAULT 0)")
    db.execute("CREATE TABLE IF NOT EXISTS entry_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, pass_id INTEGER, action TEXT, time TEXT, marked_by TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS volunteers (id INTEGER PRIMARY KEY AUTOINCREMENT, student_prn TEXT, event_id INTEGER, role TEXT DEFAULT 'Volunteer', UNIQUE(student_prn, event_id))")
    db.execute("CREATE TABLE IF NOT EXISTS sponsors (id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER, sponsor_name TEXT, amount TEXT, contact TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS feedbacks (id INTEGER PRIMARY KEY AUTOINCREMENT, student_prn TEXT, event_id INTEGER, rating INTEGER, comment TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS announcements (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, message TEXT, by_role TEXT, created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS certificates (id INTEGER PRIMARY KEY AUTOINCREMENT, student_prn TEXT, event_id INTEGER, cert_code TEXT UNIQUE, issued_at TEXT)")
    db.execute("INSERT OR IGNORE INTO students (prn, name, password, course, phone) VALUES ('JIMS001','Sushant Talape','1234','MBA','9876543210')")
    db.execute("INSERT OR IGNORE INTO students (prn, name, password, course) VALUES ('JIMS002','Test Student','1234','MCA')")
    db.execute("INSERT OR IGNORE INTO admins (username, password) VALUES ('admin','admin123')")
    db.execute("INSERT OR IGNORE INTO teachers (username, name, password, department) VALUES ('teacher1','Prof. Sharma','teach123','MBA')")
    db.execute("INSERT OR IGNORE INTO teachers (username, name, password, department) VALUES ('teacher2','Prof. Patil','teach123','MCA')")
    db.execute("INSERT OR IGNORE INTO clubs (name, head_teacher, description) VALUES ('Cultural Club','Prof. Sharma','Dance, Music, Drama')")
    db.execute("INSERT OR IGNORE INTO clubs (name, head_teacher, description) VALUES ('Tech Club','Prof. Patil','Hackathon, Coding')")
    db.execute("INSERT OR IGNORE INTO clubs (name, head_teacher, description) VALUES ('Sports Club','Prof. Sharma','Cricket, Football')")
    db.execute("INSERT OR IGNORE INTO events (title, category, date, venue, description, max_seats, club_id, club_name) VALUES ('Annual Fest 2026','Cultural','2026-12-20','Main Ground','Cultural Fest + DJ Night',200,1,'Cultural Club')")
    db.execute("INSERT OR IGNORE INTO events (title, category, date, venue, description, max_seats, club_id, club_name) VALUES ('Tech Hackathon','Technical','2026-12-22','Seminar Hall','24Hr Coding',100,2,'Tech Club')")
    db.execute("INSERT OR IGNORE INTO events (title, category, date, venue, description, max_seats, club_id, club_name) VALUES ('Sports Day','Sports','2026-12-25','Ground','Cricket Tournament',150,3,'Sports Club')")
    db.execute("INSERT OR IGNORE INTO events (title, category, date, venue, description, max_seats, club_id, club_name) VALUES ('DJ Night + Fashion Show','Cultural','2026-12-26','Main Ground','DJ Night, Fashion Show, Prize Distribution',500,1,'Cultural Club')")
    db.execute("INSERT OR IGNORE INTO events (title, category, date, venue, description, max_seats, club_id, club_name) VALUES ('MBA Mega Placement Drive','Placement','2027-01-05','Seminar Hall','Top Companies - Bring Your Resume',150,2,'Placement Cell')")
    db.execute("INSERT OR IGNORE INTO announcements (title, message, by_role, created_at) VALUES ('Welcome','Entry Pass is compulsory for Fest entry','admin',?)", (now(),))
    db.commit(); db.close()
init_db()

@app.route('/')
def index():
    db=get_db()
    events=db.execute("SELECT events.*, COALESCE(clubs.name, events.club_name) as club_name FROM events LEFT JOIN clubs ON events.club_id=clubs.id ORDER BY date ASC").fetchall()
    ann=db.execute("SELECT * FROM announcements ORDER BY id DESC LIMIT 3").fetchall()
    return render_template('index.html', events=events, announcements=ann, developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)

@app.route('/student-login', methods=['POST'])
def student_login():
    db=get_db(); u=db.execute("SELECT * FROM students WHERE prn=? AND password=?", (request.form.get('prn'), request.form.get('password'))).fetchone()
    if u: session['user']=dict(u); session['role']='student'; return redirect('/dashboard')
    return "<h3>Wrong PRN! <a href='/'>Back</a></h3>"
@app.route('/teacher-login', methods=['POST'])
def teacher_login():
    db=get_db(); t=db.execute("SELECT * FROM teachers WHERE username=? AND password=?", (request.form.get('username'), request.form.get('password'))).fetchone()
    if t: session['user']=dict(t); session['role']='teacher'; return redirect('/teacher-dashboard')
    return "<h3>Wrong Teacher! <a href='/'>Back</a></h3>"
@app.route('/admin-login', methods=['POST'])
def admin_login():
    db=get_db(); a=db.execute("SELECT * FROM admins WHERE username=? AND password=?", (request.form.get('username'), request.form.get('password'))).fetchone()
    if a: session['user']=dict(a); session['role']='admin'; return redirect('/dashboard')
    return "<h3>Wrong Admin! <a href='/'>Back</a></h3>"

@app.route('/dashboard')
def dashboard():
    if 'user' not in session: return redirect('/')
    db=get_db()
    if session['role']=='admin':
        events=db.execute("SELECT * FROM events").fetchall()
        clubs=db.execute("SELECT * FROM clubs").fetchall()
        passes=db.execute("SELECT passes.*, students.name, events.title FROM passes JOIN students ON passes.student_prn=students.prn JOIN events ON passes.event_id=events.id").fetchall()
        sponsors=db.execute("SELECT sponsors.*, events.title FROM sponsors JOIN events ON sponsors.event_id=events.id").fetchall()
        all_students=db.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
        ann=db.execute("SELECT * FROM announcements ORDER BY id DESC").fetchall()
        return render_template('dashboard.html', user=session['user'], role='admin', events=events, clubs=clubs, all_passes=passes, sponsors=sponsors, all_students=all_students, announcements=ann, developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)
    events=db.execute("SELECT events.*, COALESCE(clubs.name, events.club_name) as club_name FROM events LEFT JOIN clubs ON events.club_id=clubs.id").fetchall()
    my_passes=db.execute("SELECT passes.*, events.title, events.date, events.venue FROM passes JOIN events ON passes.event_id=events.id WHERE student_prn=?", (session['user']['prn'],)).fetchall()
    my_certs=db.execute("SELECT certificates.*, events.title FROM certificates JOIN events ON certificates.event_id=events.id WHERE student_prn=?", (session['user']['prn'],)).fetchall()
    ann=db.execute("SELECT * FROM announcements ORDER BY id DESC").fetchall()
    return render_template('dashboard.html', user=session['user'], role='student', events=events, my_passes=my_passes, my_certs=my_certs, announcements=ann, developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)

@app.route('/confirm-event/<int:event_id>')
def confirm_event(event_id):
    if session.get('role')!='student': return redirect('/')
    db=get_db(); prn=session['user']['prn']
    if not db.execute("SELECT * FROM passes WHERE student_prn=? AND event_id=?", (prn, event_id)).fetchone():
        code="JIMS-"+str(uuid.uuid4())[:8].upper()
        db.execute("INSERT INTO passes (student_prn, event_id, pass_code) VALUES (?,?,?)", (prn, event_id, code)); db.commit()
    return redirect('/dashboard')
@app.route('/join-volunteer/<int:event_id>')
def join_volunteer(event_id):
    if session.get('role')!='student': return redirect('/')
    db=get_db(); prn=session['user']['prn']
    db.execute("INSERT OR IGNORE INTO volunteers (student_prn, event_id, role) VALUES (?,?,?)", (prn, event_id, 'Volunteer'))
    if not db.execute("SELECT * FROM passes WHERE student_prn=? AND event_id=?", (prn, event_id)).fetchone():
        db.execute("INSERT INTO passes (student_prn, event_id, pass_code, is_volunteer) VALUES (?,?,?,1)", (prn, event_id, "VOL-"+str(uuid.uuid4())[:6].upper()))
    db.commit(); return redirect('/dashboard')
@app.route('/give-feedback/<int:event_id>', methods=['POST'])
def give_feedback(event_id):
    if session.get('role')!='student': return redirect('/')
    db=get_db(); db.execute("INSERT INTO feedbacks (student_prn, event_id, rating, comment) VALUES (?,?,?,?)", (session['user']['prn'], event_id, request.form.get('rating'), request.form.get('comment'))); db.commit(); return redirect('/dashboard')

@app.route('/teacher-dashboard')
def teacher_dashboard():
    if session.get('role')!='teacher': return redirect('/')
    db=get_db()
    passes=db.execute("SELECT passes.*, students.name, students.course, events.title FROM passes JOIN students ON passes.student_prn=students.prn JOIN events ON passes.event_id=events.id ORDER BY passes.id DESC").fetchall()
    volunteers=db.execute("SELECT volunteers.*, students.name, events.title FROM volunteers JOIN students ON volunteers.student_prn=students.prn JOIN events ON volunteers.event_id=events.id").fetchall()
    feedbacks=db.execute("SELECT feedbacks.*, students.name, events.title FROM feedbacks JOIN students ON feedbacks.student_prn=students.prn JOIN events ON feedbacks.event_id=events.id").fetchall()
    events=db.execute("SELECT * FROM events").fetchall()
    return render_template('teacher_dashboard.html', user=session['user'], passes=passes, volunteers=volunteers, feedbacks=feedbacks, events=events, developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)

@app.route('/mark-entry/<int:pass_id>')
def mark_entry(pass_id):
    if session.get('role') not in ['teacher','admin']: return redirect('/')
    db=get_db(); db.execute("UPDATE passes SET status='ENTERED', entry_time=? WHERE id=?", (now(), pass_id)); db.execute("INSERT INTO entry_logs (pass_id, action, time, marked_by) VALUES (?,?,?,?)", (pass_id, 'ENTRY', now(), session['user'].get('username') or session['user'].get('name'))); db.commit()
    return redirect('/teacher-dashboard' if session['role']=='teacher' else '/dashboard')
@app.route('/mark-exit/<int:pass_id>')
def mark_exit(pass_id):
    if session.get('role') not in ['teacher','admin']: return redirect('/')
    db=get_db(); db.execute("UPDATE passes SET status='EXITED', exit_time=? WHERE id=?", (now(), pass_id)); db.execute("INSERT INTO entry_logs (pass_id, action, time, marked_by) VALUES (?,?,?,?)", (pass_id, 'EXIT', now(), session['user'].get('username') or session['user'].get('name')))
    p=db.execute("SELECT * FROM passes WHERE id=?", (pass_id,)).fetchone()
    if p and not db.execute("SELECT * FROM certificates WHERE student_prn=? AND event_id=?", (p['student_prn'], p['event_id'])).fetchone():
        db.execute("INSERT INTO certificates (student_prn, event_id, cert_code, issued_at) VALUES (?,?,?,?)", (p['student_prn'], p['event_id'], "CERT-"+str(uuid.uuid4())[:8].upper(), now()))
    db.commit()
    return redirect('/teacher-dashboard' if session['role']=='teacher' else '/dashboard')

@app.route('/create-event', methods=['POST'])
def create_event():
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("INSERT INTO events (title, category, date, venue, description, max_seats, club_id, club_name, created_by) VALUES (?,?,?,?,?,?,?,?,?)", (request.form.get('title'), request.form.get('category'), request.form.get('date'), request.form.get('venue'), request.form.get('description'), request.form.get('max_seats'), request.form.get('club_id'), request.form.get('club_name') or request.form.get('category'), 'admin')); db.commit(); return redirect('/dashboard')
@app.route('/admin/add-event', methods=['POST'])
def add_event_alias(): return create_event()
@app.route('/add-announcement', methods=['POST'])
def add_announcement():
    if session.get('role') not in ['admin','teacher']: return redirect('/')
    db=get_db(); db.execute("INSERT INTO announcements (title, message, by_role, created_at) VALUES (?,?,?,?)", (request.form.get('title'), request.form.get('message'), session['role'], now())); db.commit(); return redirect('/teacher-dashboard' if session['role']=='teacher' else '/dashboard')
@app.route('/add-sponsor', methods=['POST'])
def add_sponsor():
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("INSERT INTO sponsors (event_id, sponsor_name, amount, contact) VALUES (?,?,?,?)", (request.form.get('event_id'), request.form.get('sponsor_name'), request.form.get('amount'), request.form.get('contact'))); db.commit(); return redirect('/dashboard')
@app.route('/register')
def register_page(): return render_template('register.html', developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)
@app.route('/register', methods=['POST'])
def register():
    db = get_db()
    name = request.form.get('name'); phone = request.form.get('phone'); course = request.form.get('course'); year = request.form.get('year'); password = request.form.get('password')
    count = db.execute("SELECT COUNT(*) as c FROM students").fetchone()['c']; prn = f"JIMS{str(count+1).zfill(3)}"
    try:
        db.execute("INSERT INTO students (prn, name, password, course, phone, year) VALUES (?,?,?,?,?,?)", (prn, name, password, course, phone, year)); db.commit()
        return f"""<div style="font-family:sans-serif;max-width:400px;margin:40px auto;text-align:center;border:2px solid green;padding:20px;border-radius:12px"><h2 style="color:green">✅ Registration Successful!</h2><p>Welcome, <b>{name}</b></p><div style="background:#f0f0f0;padding:15px;border-radius:10px;font-size:18px"><b>Your Student ID (PRN): {prn}</b><br><b>Your Password: {password}</b><br><small>Remember this ID, you will login with this</small></div><br><a href="/" style="background:#001432;color:white;padding:12px 20px;text-decoration:none;border-radius:8px">Login Now →</a><p style="font-size:12px;margin-top:12px">Developed by: {DEVELOPERS_TEXT}</p></div>"""
    except Exception as e:
        return f"<h3>This name/phone already exists! <a href='/register'>Try Again</a></h3> Error: {e}"

# --- ADMIN ONLY - ERASE DATA ---
@app.route('/admin/delete-event/<int:event_id>')
def delete_event(event_id):
    if session.get('role')!='admin': return redirect('/')
    db=get_db()
    db.execute("DELETE FROM passes WHERE event_id=?", (event_id,)); db.execute("DELETE FROM volunteers WHERE event_id=?", (event_id,)); db.execute("DELETE FROM feedbacks WHERE event_id=?", (event_id,)); db.execute("DELETE FROM certificates WHERE event_id=?", (event_id,)); db.execute("DELETE FROM sponsors WHERE event_id=?", (event_id,)); db.execute("DELETE FROM events WHERE id=?", (event_id,)); db.commit(); return redirect('/dashboard')
@app.route('/admin/delete-pass/<int:pass_id>')
def delete_pass(pass_id):
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("DELETE FROM passes WHERE id=?", (pass_id,)); db.commit(); return redirect('/dashboard')
@app.route('/admin/delete-student/<int:student_id>')
def delete_student(student_id):
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); s=db.execute("SELECT prn FROM students WHERE id=?", (student_id,)).fetchone()
    if s:
        db.execute("DELETE FROM passes WHERE student_prn=?", (s['prn'],)); db.execute("DELETE FROM volunteers WHERE student_prn=?", (s['prn'],)); db.execute("DELETE FROM certificates WHERE student_prn=?", (s['prn'],)); db.execute("DELETE FROM feedbacks WHERE student_prn=?", (s['prn'],)); db.execute("DELETE FROM students WHERE id=?", (student_id,)); db.commit()
    return redirect('/dashboard')
@app.route('/admin/delete-announcement/<int:ann_id>')
def delete_announcement(ann_id):
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("DELETE FROM announcements WHERE id=?", (ann_id,)); db.commit(); return redirect('/dashboard')
@app.route('/admin/clear-all-passes')
def clear_all_passes():
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("DELETE FROM passes"); db.execute("DELETE FROM entry_logs"); db.commit(); return redirect('/dashboard')
@app.route('/admin/reset-all-data')
def reset_all_data():
    if session.get('role')!='admin': return redirect('/')
    db=get_db(); db.execute("DELETE FROM passes"); db.execute("DELETE FROM volunteers"); db.execute("DELETE FROM feedbacks"); db.execute("DELETE FROM certificates"); db.execute("DELETE FROM entry_logs"); db.execute("DELETE FROM sponsors"); db.execute("DELETE FROM events"); db.execute("DELETE FROM announcements"); db.commit(); return redirect('/dashboard')
# --- QR SCAN ENTRY / EXIT ---
@app.route('/qr/<pass_code>')
def qr_page(pass_code):
    db=get_db()
    p=db.execute("SELECT passes.*, students.name, students.prn, events.title, events.date, events.venue FROM passes JOIN students ON passes.student_prn=students.prn JOIN events ON passes.event_id=events.id WHERE pass_code=?", (pass_code,)).fetchone()
    if not p: return "<h3>Invalid Pass!</h3>"
    return render_template('qr.html', p=p, developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)

@app.route('/scan')
def scan_page():
    if session.get('role') not in ['teacher','admin']: return redirect('/')
    return render_template('scan.html', user=session['user'])

@app.route('/scan-action/<pass_code>/<action>')
def scan_action(pass_code, action):
    if session.get('role') not in ['teacher','admin']: return redirect('/')
    db=get_db()
    p=db.execute("SELECT * FROM passes WHERE pass_code=?", (pass_code,)).fetchone()
    if not p: return "<h3>❌ Invalid QR! <a href='/scan'>Scan Again</a></h3>"
    if action=='entry':
        db.execute("UPDATE passes SET status='ENTERED', entry_time=? WHERE pass_code=?", (now(), pass_code))
        db.execute("INSERT INTO entry_logs (pass_id, action, time, marked_by) VALUES (?,?,?,?)", (p['id'], 'ENTRY', now(), session['user'].get('username') or session['user'].get('name')))
        db.commit()
        return f"<div style='font-family:sans-serif;text-align:center;padding:40px'><h2 style='color:green'>✅ ENTRY DONE</h2><p>Pass: {pass_code}</p><p>{p['student_prn']}</p><a href='/scan' style='background:#001432;color:#fff;padding:12px 20px;text-decoration:none;border-radius:8px'>Next Scan →</a></div>"
    if action=='exit':
        db.execute("UPDATE passes SET status='EXITED', exit_time=? WHERE pass_code=?", (now(), pass_code))
        db.execute("INSERT INTO entry_logs (pass_id, action, time, marked_by) VALUES (?,?,?,?)", (p['id'], 'EXIT', now(), session['user'].get('username') or session['user'].get('name')))
        if not db.execute("SELECT * FROM certificates WHERE student_prn=? AND event_id=?", (p['student_prn'], p['event_id'])).fetchone():
            db.execute("INSERT INTO certificates (student_prn, event_id, cert_code, issued_at) VALUES (?,?,?,?)", (p['student_prn'], p['event_id'], "CERT-"+str(uuid.uuid4())[:8].upper(), now()))
        db.commit()
        return f"<div style='font-family:sans-serif;text-align:center;padding:40px'><h2 style='color:blue'>✅ EXIT DONE + Certificate Issued</h2><p>Pass: {pass_code}</p><a href='/scan' style='background:#001432;color:#fff;padding:12px 20px;text-decoration:none;border-radius:8px'>Next Scan →</a></div>"
    return redirect('/scan')

# --- CERTIFICATE DOWNLOAD - EXIT KE BAAD AUTO UNLOCK ---
@app.route('/certificate/<int:event_id>')
def certificate(event_id):
    if session.get('role') != 'student':
        return redirect('/')
    db = get_db()
    prn = session['user']['prn']
    cert = db.execute("SELECT * FROM certificates WHERE student_prn=? AND event_id=?", (prn, event_id)).fetchone()
    if not cert:
        return "<h3 style='font-family:sans-serif;text-align:center;margin-top:50px'>⏳ Certificate Not Ready Yet.<br>Please get your Exit marked by Teacher, then certificate will be available.<br><br><a href='/dashboard'>Back to Dashboard</a></h3>"
    student = db.execute("SELECT * FROM students WHERE prn=?", (prn,)).fetchone()
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    return render_template('certificate.html', student=student, event=event, cert=cert, developers=DEVELOPERS, developers_text=DEVELOPERS_TEXT)

@app.route('/logout')
def logout(): session.clear(); return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)