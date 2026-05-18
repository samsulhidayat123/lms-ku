from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from app import db
from app.models import Course, Quiz, Question, QuizResult

siswa_bp = Blueprint('siswa', __name__)

def siswa_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.role == 'guru':
            return redirect(url_for('guru.dashboard'))
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        if current_user.role not in ('siswa',):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@siswa_bp.route('/dashboard')
@login_required
@siswa_required
def dashboard():
    total_materi  = Course.query.count()
    total_kuis    = Quiz.query.count()
    total_selesai = QuizResult.query.filter_by(siswa_id=current_user.id).count()
    courses       = Course.query.order_by(Course.created_at.desc()).limit(4).all()
    return render_template('siswa/dashboard.html', user=current_user,
                           total_materi=total_materi, total_kuis=total_kuis,
                           total_selesai=total_selesai, courses=courses)

@siswa_bp.route('/materi')
@login_required
@siswa_required
def daftar_materi():
    search  = request.args.get('search', '')
    query   = Course.query
    if search:
        query = query.filter(Course.title.ilike(f'%{search}%') | Course.description.ilike(f'%{search}%'))
    courses = query.order_by(Course.created_at.desc()).all()
    return render_template('siswa/materi.html', user=current_user, courses=courses, search=search)

@siswa_bp.route('/kuis')
@login_required
@siswa_required
def daftar_kuis():
    quizzes       = Quiz.query.all()
    sudah_kerjakan = {r.quiz_id for r in QuizResult.query.filter_by(siswa_id=current_user.id).all()}
    return render_template('siswa/kuis.html', user=current_user,
                           quizzes=quizzes, sudah_kerjakan=sudah_kerjakan)

@siswa_bp.route('/kuis/<int:quiz_id>', methods=['GET', 'POST'])
@login_required
@siswa_required
def kerjakan_kuis(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if len(quiz.questions) == 0:
        flash('Kuis belum memiliki soal.', 'warning')
        return redirect(url_for('siswa.daftar_kuis'))
    already = QuizResult.query.filter_by(quiz_id=quiz_id, siswa_id=current_user.id).first()
    if already:
        flash('Kamu sudah mengerjakan kuis ini!', 'danger')
        return redirect(url_for('siswa.daftar_kuis'))
    if request.method == 'POST':
        total   = len(quiz.questions)
        correct = 0
        for q in quiz.questions:
            jawaban = request.form.get(f'jawaban_{q.id}')
            if jawaban == q.answer:
                correct += 1
        score  = round((correct / total) * 100, 1) if total > 0 else 0
        result = QuizResult(quiz_id=quiz_id, siswa_id=current_user.id, score=score)
        db.session.add(result)
        db.session.commit()
        flash(f'Kuis selesai! Kamu menjawab {correct}/{total} benar. Nilai: {score}', 'success')
        return redirect(url_for('siswa.hasil_kuis'))
    return render_template('siswa/kerjakan_kuis.html', user=current_user, quiz=quiz)

@siswa_bp.route('/hasil')
@login_required
@siswa_required
def hasil_kuis():
    results = QuizResult.query.filter_by(siswa_id=current_user.id)\
                              .order_by(QuizResult.created_at.desc()).all()
    return render_template('siswa/hasil.html', user=current_user, results=results)