from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db, bcrypt
from app.models import User, Course, QuizResult, Notification
from sqlalchemy import func
import json

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.role != 'admin':
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_guru    = User.query.filter_by(role='guru').count()
    total_siswa   = User.query.filter_by(role='siswa').count()
    total_materi  = Course.query.count()
    total_user    = User.query.count()
    recent_users  = User.query.order_by(User.id.desc()).limit(5).all()
    recent_materi = Course.query.order_by(Course.created_at.desc()).limit(5).all()

    # Data grafik: jumlah materi per guru
    materi_per_guru = db.session.query(
        User.fullname, func.count(Course.id)
    ).join(Course, Course.teacher_id == User.id)\
     .group_by(User.id).all()
    grafik_labels = json.dumps([r[0] or 'Guru' for r in materi_per_guru])
    grafik_data   = json.dumps([r[1] for r in materi_per_guru])

    # Leaderboard: rata-rata nilai per siswa
    leaderboard = db.session.query(
        User.fullname, User.username, func.avg(QuizResult.score), func.count(QuizResult.id)
    ).join(QuizResult, QuizResult.siswa_id == User.id)\
     .group_by(User.id)\
     .order_by(func.avg(QuizResult.score).desc())\
     .limit(10).all()

    return render_template('admin/dashboard.html',
        user=current_user,
        total_guru=total_guru,
        total_siswa=total_siswa,
        total_materi=total_materi,
        total_user=total_user,
        recent_users=recent_users,
        recent_materi=recent_materi,
        grafik_labels=grafik_labels,
        grafik_data=grafik_data,
        leaderboard=leaderboard,
    )

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    role   = request.args.get('role', '')
    search = request.args.get('search', '')
    query  = User.query
    if role:
        query = query.filter_by(role=role)
    if search:
        query = query.filter(User.username.ilike(f'%{search}%') | User.fullname.ilike(f'%{search}%'))
    all_users = query.order_by(User.id.desc()).all()
    return render_template('admin/users.html', user=current_user, all_users=all_users, role=role, search=search)

@admin_bp.route('/users/tambah', methods=['GET', 'POST'])
@login_required
@admin_required
def tambah_user():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip()
        fullname = request.form.get('fullname', '').strip()
        role     = request.form.get('role')
        password = request.form.get('password')
        if User.query.filter_by(username=username).first():
            flash('Username sudah dipakai!', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email sudah terdaftar!', 'danger')
        else:
            hashed = bcrypt.generate_password_hash(password).decode('utf-8')
            new_user = User(username=username, email=email, fullname=fullname, role=role, password=hashed)
            db.session.add(new_user)
            db.session.commit()
            flash(f'Akun {username} berhasil dibuat!', 'success')
            return redirect(url_for('admin.users'))
    return render_template('admin/tambah_user.html', user=current_user)

@admin_bp.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    target = User.query.get_or_404(user_id)
    if request.method == 'POST':
        target.fullname = request.form.get('fullname', '').strip()
        target.email    = request.form.get('email', '').strip()
        target.role     = request.form.get('role')
        new_pass = request.form.get('password')
        if new_pass:
            target.password = bcrypt.generate_password_hash(new_pass).decode('utf-8')
        db.session.commit()
        flash(f'Akun {target.username} berhasil diupdate!', 'success')
        return redirect(url_for('admin.users'))
    return render_template('admin/edit_user.html', user=current_user, target=target)

@admin_bp.route('/users/hapus/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def hapus_user(user_id):
    target = User.query.get_or_404(user_id)
    if target.id == current_user.id:
        flash('Tidak bisa hapus akun sendiri!', 'danger')
        return redirect(url_for('admin.users'))
    db.session.delete(target)
    db.session.commit()
    flash(f'Akun {target.username} berhasil dihapus!', 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/materi')
@login_required
@admin_required
def materi():
    all_materi = Course.query.order_by(Course.created_at.desc()).all()
    return render_template('admin/materi.html', user=current_user, all_materi=all_materi)

@admin_bp.route('/materi/hapus/<int:course_id>', methods=['POST'])
@login_required
@admin_required
def hapus_materi(course_id):
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    flash(f'Materi "{course.title}" berhasil dihapus!', 'success')
    return redirect(url_for('admin.materi'))

@admin_bp.route('/leaderboard')
@login_required
@admin_required
def leaderboard():
    data = db.session.query(
        User.fullname, User.username,
        func.avg(QuizResult.score).label('avg_score'),
        func.count(QuizResult.id).label('total_kuis')
    ).join(QuizResult, QuizResult.siswa_id == User.id)\
     .group_by(User.id)\
     .order_by(func.avg(QuizResult.score).desc()).all()
    return render_template('admin/leaderboard.html', user=current_user, data=data)