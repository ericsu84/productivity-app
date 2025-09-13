from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'ini-kunci-rahasia-sementara-untuk-development'  # Jangan gunakan ini untuk production!

# Konfigurasi Database (Menggunakan SQLite)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Model Database: Tabel Users
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'admin', 'manager', 'headstore', 'fl'

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Model Database: Tabel Attendance (Absensi)
class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    time_in = db.Column(db.Time)
    time_out = db.Column(db.Time)
    break_in = db.Column(db.Time)
    break_out = db.Column(db.Time)

    user = db.relationship('User', backref=db.backref('attendances', lazy=True))

# Buat semua tabel database
with app.app_context():
    db.create_all()

# ==================== ROUTES (HALAMAN) ====================

# Halaman Login
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash('Login berhasil!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Login gagal. Cek username dan password Anda.', 'danger')
    return render_template('login.html')

# Halaman Dashboard
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['username'], role=session['role'])

# Halaman Absensi
@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    if 'user_id' not in session:
        flash('Silakan login terlebih dahulu.', 'warning')
        return redirect(url_for('login'))

    today = datetime.utcnow().date()
    today_attendance = Attendance.query.filter_by(user_id=session['user_id'], date=today).first()

    if request.method == 'POST':
        action = request.form.get('action')

        if not today_attendance:
            today_attendance = Attendance(user_id=session['user_id'], date=today)
            db.session.add(today_attendance)

        now = datetime.utcnow()
        current_time = now.time()

        if action == 'time_in' and not today_attendance.time_in:
            today_attendance.time_in = current_time
            flash('Absen Masuk berhasil dicatat!', 'success')
        elif action == 'time_out' and not today_attendance.time_out:
            today_attendance.time_out = current_time
            flash('Absen Pulang berhasil dicatat!', 'success')
        elif action == 'break_in' and not today_attendance.break_in:
            today_attendance.break_in = current_time
            flash('Istirahat dimulai!', 'success')
        elif action == 'break_out' and not today_attendance.break_out:
            today_attendance.break_out = current_time
            flash('Istirahat selesai!', 'success')
        else:
            flash('Aksi tidak valid atau sudah dilakukan sebelumnya.', 'warning')

        db.session.commit()
        return redirect(url_for('attendance'))

    return render_template('attendance.html', attendance=today_attendance, now=datetime.utcnow())

# Logout
@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('login'))

# ==================== JALANKAN APLIKASI ====================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)