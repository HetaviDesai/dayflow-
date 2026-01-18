from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import date

app = Flask(__name__)

# =========================
# DATABASE CONNECTION
# =========================
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# =========================
# CREATE TABLES
# =========================
def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            date TEXT,
            status TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS leaves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            reason TEXT,
            status TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS payroll (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            month TEXT,
            salary INTEGER
        )
    """)

    db.commit()
    db.close()

init_db()

# =========================
# AUTH ROUTES
# =========================
@app.route('/')
def home():
    return redirect('/login')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (email, password, role) VALUES (?, ?, ?)",
                (email, password, role)
            )
            db.commit()
        except:
            return "User already exists"
        finally:
            db.close()

        return redirect('/login')

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        ).fetchone()
        db.close()

        if user:
            if user['role'] == 'admin':
                return redirect('/admin')
            return redirect(f'/employee/{email}')

        return "Invalid Login"

    return render_template('login.html')


@app.route('/logout')
def logout():
    return redirect('/login')

# =========================
# EMPLOYEE ROUTES
# =========================
@app.route('/employee/<email>')
def employee_dashboard(email):
    return render_template('employee_dashboard.html', email=email)


@app.route('/mark_attendance/<email>', methods=['GET', 'POST'])
def mark_attendance(email):
    if request.method == 'POST':
        db = get_db()
        db.execute(
            "INSERT INTO attendance (user_email, date, status) VALUES (?, ?, ?)",
            (email, str(date.today()), "Present")
        )
        db.commit()
        db.close()
        return redirect(f'/employee/{email}')

    return render_template('attendance_confirm.html', email=email)


@app.route('/apply_leave/<email>', methods=['GET', 'POST'])
def apply_leave(email):
    if request.method == 'POST':
        reason = request.form['reason']

        db = get_db()
        db.execute(
            "INSERT INTO leaves (user_email, reason, status) VALUES (?, ?, ?)",
            (email, reason, "Pending")
        )
        db.commit()
        db.close()

        return redirect(f'/employee/{email}')

    return render_template('apply_leave.html', email=email)


@app.route('/my_leaves/<email>')
def my_leaves(email):
    db = get_db()
    leaves = db.execute(
        "SELECT * FROM leaves WHERE user_email=?",
        (email,)
    ).fetchall()
    db.close()

    return render_template('my_leaves.html', leaves=leaves, email=email)


@app.route('/payroll/<email>')
def payroll(email):
    db = get_db()
    salary = db.execute(
        "SELECT * FROM payroll WHERE user_email=?",
        (email,)
    ).fetchall()
    db.close()

    return render_template('payroll.html', salary=salary, email=email)

# =========================
# ADMIN ROUTES
# =========================
@app.route('/admin')
def admin_dashboard():
    db = get_db()
    records = db.execute("SELECT * FROM attendance").fetchall()
    db.close()
    return render_template('admin_dashboard.html', records=records)


@app.route('/employees')
def employees():
    db = get_db()
    users = db.execute(
        "SELECT * FROM users WHERE role='employee'"
    ).fetchall()
    db.close()

    return render_template('employees.html', users=users)


@app.route('/view_leaves')
def view_leaves():
    db = get_db()
    leaves = db.execute("SELECT * FROM leaves").fetchall()
    db.close()

    return render_template('leaves.html', leaves=leaves)


@app.route('/approve_leave/<int:leave_id>')
def approve_leave(leave_id):
    db = get_db()
    db.execute(
        "UPDATE leaves SET status='Approved' WHERE id=?",
        (leave_id,)
    )
    db.commit()
    db.close()

    return redirect('/view_leaves')
@app.route('/reject_leave/<int:leave_id>')
def reject_leave(leave_id):
    with get_db() as db:
        db.execute(
            "UPDATE leaves SET status='Rejected' WHERE id=?",
            (leave_id,)
        )
        db.commit()
    return redirect('/view_leaves')

# =========================
# PAYROLL ADMIN
# =========================
@app.route('/add_payroll', methods=['GET', 'POST'])
def add_payroll():
    if request.method == 'POST':
        email = request.form['email']
        month = request.form['month']
        salary = request.form['salary']

        db = get_db()
        db.execute(
            "INSERT INTO payroll (user_email, month, salary) VALUES (?, ?, ?)",
            (email, month, salary)
        )
        db.commit()
        db.close()

        return redirect('/admin')

    return render_template('add_payroll.html')


@app.route('/delete_payroll/<int:id>')
def delete_payroll(id):
    db = get_db()
    db.execute("DELETE FROM payroll WHERE id=?", (id,))
    db.commit()
    db.close()

    return redirect('/admin')


@app.route('/edit_payroll/<int:id>', methods=['GET', 'POST'])
def edit_payroll(id):
    db = get_db()
    payroll = db.execute(
        "SELECT * FROM payroll WHERE id=?", (id,)
    ).fetchone()

    if request.method == 'POST':
        salary = request.form['salary']
        db.execute(
            "UPDATE payroll SET salary=? WHERE id=?",
            (salary, id)
        )
        db.commit()
        db.close()
        return redirect('/admin')

    db.close()
    return render_template('edit_payroll.html', payroll=payroll)
@app.route('/attendance_chart/<email>')
def attendance_chart(email):
    data = get_db().execute(
        "SELECT date, COUNT(*) FROM attendance WHERE user_email=? GROUP BY date",
        (email,)
    ).fetchall()

    dates = [row[0] for row in data]
    counts = [row[1] for row in data]

    return render_template(
        'chart.html',
        dates=dates,
        counts=counts,
        email=email
    )

# =========================
# RUN
# =========================
if __name__ == '__main__':
    app.run(debug=True)
