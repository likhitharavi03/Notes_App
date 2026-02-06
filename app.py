from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

app = Flask(__name__)
app.secret_key = "secret123"

# ---------- SERIALIZER ----------
s = URLSafeTimedSerializer(app.secret_key)

# ---------- DATABASE (SQLite) ----------
def get_db_connection():
    conn = sqlite3.connect("notesdb.sqlite")
    conn.row_factory = sqlite3.Row
    return conn

# ---------- MAIL CONFIG (DO NOT CHANGE) ----------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'likhitharavi03@gmail.com'
app.config['MAIL_PASSWORD'] = 'ucck whwd ulej lmzf'
app.config['MAIL_DEFAULT_SENDER'] = 'likhitharavi03@gmail.com'

mail = Mail(app)

# ---------- HOME ----------
@app.route('/')
def home():
    return render_template('home.html')

# ---------- LOGIN ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash("Login successful 🎉", "success")
            return redirect(url_for('viewall'))

        flash("Invalid username or password ❌", "danger")

    return render_template('login.html')

# ---------- REGISTER ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            conn = get_db_connection()
            conn.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (
                    request.form['username'],
                    request.form['email'],
                    generate_password_hash(request.form['password'])
                )
            )
            conn.commit()
            conn.close()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for('login'))
        except:
            flash("Username or email already exists", "danger")

    return render_template('register.html')

# ---------- VIEW NOTES ----------
@app.route('/notes')
def viewall():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    notes = conn.execute(
        "SELECT * FROM notes WHERE user_id = ?", (session['user_id'],)
    ).fetchall()
    conn.close()

    return render_template('viewnotes.html', notes=notes)

# ---------- ADD NOTE ----------
@app.route('/add', methods=['GET', 'POST'])
def addnote():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO notes (title, content, user_id) VALUES (?, ?, ?)",
            (request.form['title'], request.form['content'], session['user_id'])
        )
        conn.commit()
        conn.close()
        flash("Note added successfully ✅", "success")
        return redirect(url_for('viewall'))

    return render_template('addnote.html')

# ---------- VIEW SINGLE NOTE ----------
@app.route('/note/<int:note_id>')
def viewnote(note_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session['user_id'])
    ).fetchone()
    conn.close()

    if not note:
        flash("Note not found", "danger")
        return redirect(url_for('viewall'))

    return render_template('singlenote.html', note=note)

# ---------- UPDATE NOTE ----------
@app.route('/update/<int:note_id>', methods=['GET', 'POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session['user_id'])
    ).fetchone()

    if request.method == 'POST':
        conn.execute(
            "UPDATE notes SET title = ?, content = ? WHERE id = ? AND user_id = ?",
            (request.form['title'], request.form['content'], note_id, session['user_id'])
        )
        conn.commit()
        conn.close()
        flash("Note updated ✏️", "warning")
        return redirect(url_for('viewall'))

    conn.close()
    return render_template('updatenote.html', note=note)

# ---------- DELETE ----------
@app.route('/delete/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    conn = get_db_connection()
    conn.execute(
        "DELETE FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session['user_id'])
    )
    conn.commit()
    conn.close()
    flash("Note deleted 🗑️", "danger")
    return redirect(url_for('viewall'))

# ---------- SEARCH ----------
@app.route('/search')
def search_notes():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    query = request.args.get('q', '').strip()
    return redirect(url_for('search_result', q=query))

# ---------- SEARCH RESULT ----------
@app.route('/result')
def search_result():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    query = request.args.get('q', '').strip()

    conn = get_db_connection()
    notes = conn.execute(
        "SELECT * FROM notes WHERE user_id = ? AND title LIKE ?",
        (session['user_id'], f"%{query}%")
    ).fetchall()
    conn.close()

    return render_template('result.html', notes=notes, query=query)

# ---------- ABOUT ----------
@app.route('/about')
def about():
    return render_template('about.html')

# ---------- CONTACT ----------
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        msg = Message(
            subject="New Contact Message - Notes App",
            recipients=["likhitharavi03@gmail.com"],
            body=f"""
Name: {request.form['name']}
Email: {request.form['email']}

Message:
{request.form['message']}
"""
        )
        mail.send(msg)
        flash("Message sent successfully 📧", "success")
        return redirect(url_for('contact'))

    return render_template('contact.html')

# ---------- FORGOT PASSWORD ----------
@app.route('/forgot')
def forgot_password():
    return render_template('forgot_password.html')

# ---------- SEND RESET LINK ----------
@app.route('/send_reset_link', methods=['POST'])
def send_reset_link():
    email = request.form['email']

    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE email = ?", (email,)
    ).fetchone()
    conn.close()

    if not user:
        flash("Email not registered", "danger")
        return redirect(url_for('forgot_password'))

    token = s.dumps(email, salt="password-reset")
    link = url_for('reset_password', token=token, _external=True)

    msg = Message(
        subject="Password Reset - Notes App",
        recipients=[email],
        body=f"Hello {user['username']},\n\nReset your password:\n{link}\n\nValid for 5 minutes."
    )
    mail.send(msg)

    flash("Reset link sent to your email", "success")
    return redirect(url_for('login'))

# ---------- RESET PASSWORD ----------
@app.route('/reset/<token>', methods=['GET', 'POST'])
def reset_password(token):
    try:
        email = s.loads(token, salt="password-reset", max_age=300)
    except (SignatureExpired, BadSignature):
        return "Invalid or expired link"

    if request.method == 'POST':
        conn = get_db_connection()
        conn.execute(
            "UPDATE users SET password = ? WHERE email = ?",
            (generate_password_hash(request.form['password']), email)
        )
        conn.commit()
        conn.close()
        flash("Password reset successful 🔐", "success")
        return redirect(url_for('login'))

    return render_template('reset_password.html')

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully 👋", "info")
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(debug=True)
