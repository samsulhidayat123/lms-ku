import os
import uuid
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import Course, User, Quiz, Question, QuizResult, Notification

guru_bp = Blueprint('guru', __name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'static', 'uploads')
ALLOWED_EXTENSIONS = {'pdf', 'mp4', 'pptx', 'docx', 'png', 'jpg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def guru_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.role == 'siswa':
            return redirect(url_for('siswa.dashboard'))
        if current_user.role not in ('guru', 'admin'):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def kirim_notif_semua_siswa(message, link=None):
    """Kirim notifikasi ke semua siswa."""
    siswas = User.query.filter_by(role='siswa').all()
    for siswa in siswas:
        notif = Notification(user_id=siswa.id, message=message, link=link)
        db.session.add(notif)

@guru_bp.route('/dashboard')
@login_required
@guru_required
def dashboard():
    courses     = Course.query.filter_by(teacher_id=current_user.id).all()
    total_siswa = User.query.filter_by(role='siswa').count()
    return render_template('guru/dashboard.html', user=current_user,
                           courses=courses, total_siswa=total_siswa)

@guru_bp.route('/materi')
@login_required
@guru_required
def daftar_materi():
    courses = Course.query.filter_by(teacher_id=current_user.id).all()
    return render_template('guru/materi.html', user=current_user, courses=courses)

@guru_bp.route('/upload-materi', methods=['POST'])
@login_required
@guru_required
def upload_materi():
    title       = request.form.get('title')
    description = request.form.get('description')
    file_url    = None

    if 'file' in request.files:
        file = request.files['file']
        if file and file.filename and allowed_file(file.filename):
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            file.save(os.path.join(UPLOAD_FOLDER, filename))
            file_url = f'uploads/{filename}'

    if title:
        course = Course(title=title, description=description,
                        file_url=file_url, teacher_id=current_user.id)
        db.session.add(course)
        db.session.flush()
        # Kirim notifikasi ke semua siswa
        kirim_notif_semua_siswa(
            f'📚 Materi baru: "{title}" oleh {current_user.fullname or current_user.username}',
            link='/siswa/materi'
        )
        db.session.commit()
        flash('Materi berhasil diunggah!', 'success')
    else:
        flash('Judul materi tidak boleh kosong!', 'danger')
    return redirect(url_for('guru.daftar_materi'))

@guru_bp.route('/hapus-materi/<int:course_id>', methods=['POST'])
@login_required
@guru_required
def hapus_materi(course_id):
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id and current_user.role != 'admin':
        flash('Tidak bisa hapus materi orang lain!', 'danger')
        return redirect(url_for('guru.daftar_materi'))
    db.session.delete(course)
    db.session.commit()
    flash('Materi berhasil dihapus!', 'success')
    return redirect(url_for('guru.daftar_materi'))

@guru_bp.route('/siswa')
@login_required
@guru_required
def daftar_siswa():
    siswas = User.query.filter_by(role='siswa').all()
    return render_template('guru/siswa.html', user=current_user, siswas=siswas)

@guru_bp.route('/kuis')
@login_required
@guru_required
def daftar_kuis():
    courses = Course.query.filter_by(teacher_id=current_user.id).all()
    return render_template('guru/kuis.html', user=current_user, courses=courses)

@guru_bp.route('/kuis/buat/<int:course_id>', methods=['GET', 'POST'])
@login_required
@guru_required
def buat_kuis(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == 'POST':
        title = request.form.get('title')

        questions_data = []
        i = 1
        while request.form.get(f'soal_{i}'):
            questions_data.append({
                'text'     : request.form.get(f'soal_{i}'),
                'option_a' : request.form.get(f'opsi_{i}_a'),
                'option_b' : request.form.get(f'opsi_{i}_b'),
                'option_c' : request.form.get(f'opsi_{i}_c'),
                'option_d' : request.form.get(f'opsi_{i}_d'),
                'answer'   : request.form.get(f'jawaban_{i}'),
            })
            i += 1

        if not questions_data:
            flash('Kuis harus memiliki minimal 1 soal!', 'danger')
            return redirect(url_for('guru.buat_kuis', course_id=course_id))

        quiz  = Quiz(course_id=course_id, title=title)
        db.session.add(quiz)
        db.session.flush()

        for q_data in questions_data:
            q = Question(quiz_id=quiz.id, **q_data)
            db.session.add(q)

        # Kirim notifikasi ke semua siswa
        kirim_notif_semua_siswa(
            f'📝 Kuis baru: "{title}" dari materi {course.title}',
            link='/siswa/kuis'
        )
        db.session.commit()
        flash(f'Kuis "{title}" berhasil dibuat dengan {len(questions_data)} soal!', 'success')
        return redirect(url_for('guru.daftar_kuis'))
    return render_template('guru/buat_kuis.html', user=current_user, course=course)

@guru_bp.route('/kuis/hapus/<int:quiz_id>', methods=['POST'])
@login_required
@guru_required
def hapus_kuis(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    db.session.delete(quiz)
    db.session.commit()
    flash('Kuis berhasil dihapus!', 'success')
    return redirect(url_for('guru.daftar_kuis'))

@guru_bp.route('/nilai')
@login_required
@guru_required
def lihat_nilai():
    courses = Course.query.filter_by(teacher_id=current_user.id).all()
    hasil = []
    for course in courses:
        for quiz in course.quizzes:
            for result in quiz.results:
                hasil.append({
                    'siswa'   : result.siswa.fullname or result.siswa.username,
                    'materi'  : course.title,
                    'kuis'    : quiz.title,
                    'nilai'   : result.score,
                    'tanggal' : result.created_at.strftime('%d %b %Y'),
                })
    return render_template('guru/nilai.html', user=current_user, hasil=hasil)