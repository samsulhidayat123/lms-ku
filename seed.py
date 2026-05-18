from app import create_app, db, bcrypt
from app.models import User

app = create_app()
with app.app_context():
    db.create_all()

    users = [
        {'username': 'admin_sekolah', 'email': 'admin@sekolah.id', 'password': 'admin123', 'role': 'admin', 'fullname': 'Administrator Utama'},
        {'username': 'guru_budi',     'email': 'budi@sekolah.id',  'password': 'guru123',  'role': 'guru',  'fullname': 'Budi Santoso'},
        {'username': 'siswa_ani',     'email': 'ani@sekolah.id',   'password': 'siswa123', 'role': 'siswa', 'fullname': 'Ani Rahayu'},
    ]

    for u in users:
        exist = User.query.filter_by(username=u['username']).first()
        if not exist:
            hashed_pw = bcrypt.generate_password_hash(u['password']).decode('utf-8')
            user = User(username=u['username'], email=u['email'], password=hashed_pw,
                        role=u['role'], fullname=u['fullname'])
            db.session.add(user)
            print(f"✅ Akun '{u['username']}' dibuat. Pass: {u['password']}")
        else:
            print(f"⚠️  Akun '{u['username']}' sudah ada.")

    db.session.commit()
    print("\n📋 Daftar akun:")
    print("  admin  → admin_sekolah / admin123")
    print("  guru   → guru_budi     / guru123")
    print("  siswa  → siswa_ani     / siswa123")
