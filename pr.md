# Daftar Perbaikan dan Solusi (Code Review Notes)

Berikut adalah daftar masalah, optimasi, dan *bug* potensial yang ditemukan pada basis kode, beserta panduan untuk menyelesaikannya:

## 1. Refactor Pengecekan Akses Role (Authorization)
**Masalah:** Fungsi `guru_required()` dan `siswa_required()` dipanggil secara repetitif secara manual di baris pertama setiap fungsi route (contoh: `err = guru_required(); if err: return err`). Ini bukan praktik *Best Practice* di ekosistem Flask.
**Solusi:** Ubah pengecekan role menjadi sebuah *decorator* kustom (misal: `@role_required('guru')`) yang membungkus fungsi route tersebut. Anda bisa membuatnya menggunakan modul `functools.wraps`.

## 2. Bug Hak Akses Admin pada Penghapusan Materi
**Masalah:** Pada route `hapus_materi` di `app/guru/routes.py`, fungsi ini mengizinkan `admin` masuk (via `guru_required`), namun terdapat baris `if course.teacher_id != current_user.id:`. Hal ini menyebabkan Admin *tidak bisa* menghapus materi buatan guru lain karena ID mereka berbeda.
**Solusi:** Perbarui validasinya agar memberikan pengecualian terhadap role admin: 
`if course.teacher_id != current_user.id and current_user.role != 'admin':`

## 3. Risiko *File Overwrite* pada Upload Materi
**Masalah:** Pada fungsi `upload_materi` di `app/guru/routes.py`, aplikasi langsung menggunakan `secure_filename(file.filename)`. Jika ada dua guru (atau satu guru) mengunggah file dengan nama persis sama (misalnya `tugas.pdf`), file lama di direktori `uploads/` akan tertimpa (*overwrite*).
**Solusi:** Tambahkan ID unik seperti `UUID` atau penanda waktu (*timestamp*) pada nama file sebelum disimpan. Contoh:
`filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"`

## 4. Kerentanan Pembuatan Kuis Kosong Tanpa Soal
**Masalah:** Pada fungsi `buat_kuis` di `app/guru/routes.py`, sistem akan langsung melakukan *flush* data Kuis ke *database*, lalu melakukan *looping* soal. Jika guru mengirimkan form *tanpa* mengisi satupun soal, kuis kosong tetap akan tersimpan di database.
**Solusi:** Lakukan validasi minimal satu soal terpenuhi. Simpan soal-soal tersebut dalam _list/array_ terlebih dahulu. Lakukan `db.session.add` dan `commit` jika dan hanya jika terdapat >= 1 pertanyaan.

## 5. Isu Depresiasi pada Python 3.12+ (`datetime.utcnow`)
**Masalah:** Pada model di `app/models.py`, pembuatan *timestamp* menggunakan `default=datetime.utcnow`. Method ini sudah dinyatakan *deprecated* sejak Python 3.12.
**Solusi:** Gunakan objek *aware datetime*. 
Ubah import menjadi: `from datetime import datetime, timezone`
Ubah default pada model menjadi: `default=lambda: datetime.now(timezone.utc)`

## 6. Route Perlindungan Siswa Tidak Menangani Role Admin dengan Baik
**Masalah:** Pada fungsi `siswa_required()` di `app/siswa/routes.py`, jika yang mengakses adalah `guru`, ia diarahkan ke dashboard guru. Tetapi jika yang masuk adalah `admin`, ia diarahkan ke `auth.login` alih-alih ke `admin.dashboard`.
**Solusi:** Tambahkan blok `if current_user.role == 'admin': return redirect(url_for('admin.dashboard'))` pada fungsi `siswa_required()`.

## 7. Perlindungan Form Kuis dari Nilai Tak Terduga (ZeroDivisionError)
**Masalah:** Pada `kerjakan_kuis` di `app/siswa/routes.py`, terdapat perhitungan persentase: `score = round((correct / total) * 100, 1) if total > 0 else 0`. Pengecekan `total > 0` sudah sangat baik untuk menghindari *ZeroDivisionError*, namun jika `total` == 0, notifikasi akan rancu (menunjukkan benar 0/0). 
**Solusi:** Karena kuis 0 soal merupakan *bug* awal (lihat poin 4), blokir siswa untuk mengerjakan kuis jika jumlah `quiz.questions` == 0 dan beri notifikasi "Kuis belum memiliki soal".