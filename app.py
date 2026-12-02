import sqlite3, os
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
    db.execute("INSERT OR IGNORE INTO students (prn, name, password, course) VALUES ('JIMS001','Sushant Talape','1234','MBA')")
    db.execute("INSERT OR IGNORE INTO students (prn, name, password, course) VALUES ('JIMS002','Test Student','1234','MCA')")
    db.execute("INSERT OR IGNORE INTO admins (username, password) VALUES ('admin','admin123')")
    db.commit(); db.close()
@app.route('/')
def index(): return render_template('index.html')
@app.route('/student-login', methods=['POST'])
def student_login():
    db = get_db()
    user = db.execute("SELECT * FROM students WHERE prn=? AND password=?", (request.form.get('prn'), request.form.get('password'))).fetchone()
    if user:
        session['user']=dict(user); session['role']='student'; return redirect('/dashboard')
    return "<h3>Wrong PRN! <a href='/'>Back</a></h3>"
@app.route('/admin-login', methods=['POST'])
def admin_login():
    db = get_db()
    admin = db.execute("SELECT * FROM admins WHERE username=? AND password=?", (request.form.get('username'), request.form.get('password'))).fetchone()
    if admin:
        session['user']=dict(admin); session['role']='admin'; return redirect('/dashboard')
    return "<h3>Wrong Admin! <a href='/'>Back</a></h3>"
@app.route('/dashboard')
def dashboard():
    if 'user' not in session: return redirect('/')
    db=get_db(); students=[]
    if session['role']=='admin': students=db.execute("SELECT * FROM students").fetchall()
    return render_template('dashboard.html', user=session['user'], role=session['role'], students=students)
@app.route('/logout')
def logout(): session.clear(); return redirect('/')
if __name__ == '__main__':
    if not os.path.exists(DATABASE): init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
