from app import create_app, db
from flask import redirect, url_for
import os

app = create_app()

@app.route('/')
def index():
    return redirect(url_for('auth.login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("✅ Database lms.db berhasil dicek/dibuat.")

    print("🚀 LMS Project.78 running on http://127.0.0.1:5000")
    app.run(
        debug=True,
        host='0.0.0.0',
        port=5000
    )
