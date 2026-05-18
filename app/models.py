from . import db, login_manager
from flask_login import UserMixin
from datetime import datetime, timezone

class User(db.Model, UserMixin):
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email    = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role     = db.Column(db.String(20), nullable=False)
    fullname = db.Column(db.String(100))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Course(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    file_url    = db.Column(db.String(300))   # ← link file/upload
    teacher_id  = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    teacher     = db.relationship('User', backref=db.backref('courses', lazy=True))
    quizzes     = db.relationship('Quiz', backref='course', lazy=True, cascade='all, delete-orphan')

class Quiz(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    course_id  = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    title      = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    questions  = db.relationship('Question', backref='quiz', lazy=True, cascade='all, delete-orphan')

class Question(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    quiz_id    = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    text       = db.Column(db.Text, nullable=False)
    option_a   = db.Column(db.String(200), nullable=False)
    option_b   = db.Column(db.String(200), nullable=False)
    option_c   = db.Column(db.String(200), nullable=False)
    option_d   = db.Column(db.String(200), nullable=False)
    answer     = db.Column(db.String(1), nullable=False)  # 'a','b','c','d'

class QuizResult(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    quiz_id    = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    siswa_id   = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    score      = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    quiz       = db.relationship('Quiz', backref=db.backref('results', lazy=True))
    siswa      = db.relationship('User', backref=db.backref('results', lazy=True))

class Notification(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message    = db.Column(db.String(300), nullable=False)
    link       = db.Column(db.String(200))
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user       = db.relationship('User', backref=db.backref('notifications', lazy=True))