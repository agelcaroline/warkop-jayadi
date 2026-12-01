import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "ganti-kunci-rahasia-ini")
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

DB_PATH = os.path.join(BASE_DIR, "database.db")


def koneksi():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def inisialisasi_database():
    with koneksi() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS pengaturan (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                nama_perusahaan TEXT DEFAULT '',
                informasi_perusahaan TEXT DEFAULT '',
                banner TEXT DEFAULT '',
                gambar_qris TEXT DEFAULT ''
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS admin (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS menu (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                deskripsi TEXT DEFAULT '',
                harga INTEGER NOT NULL DEFAULT 0,
                foto TEXT DEFAULT '',
                aktif INTEGER DEFAULT 1
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS pesanan (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kode TEXT UNIQUE NOT NULL,
                nama_pemesan TEXT NOT NULL,
                metode TEXT NOT NULL,
                waktu_dine_in TEXT DEFAULT '',
                alamat TEXT DEFAULT '',
                whatsapp TEXT DEFAULT '',
                catatan TEXT DEFAULT '',
                rincian TEXT NOT NULL,
                total INTEGER NOT NULL,
                status_pembayaran TEXT DEFAULT 'Menunggu pembayaran',
                status_pesanan TEXT DEFAULT 'Menunggu pembayaran',
                dibuat_pada TEXT NOT NULL,
                batas_pembayaran TEXT NOT NULL
            )
        """)
        db.execute("INSERT OR IGNORE INTO pengaturan (id) VALUES (1)")
        admin = db.execute("SELECT id FROM admin WHERE username = 'admin'").fetchone()
        if not admin:
            db.execute(
                "INSERT INTO admin (username, password) VALUES (?, ?)",
                ("admin", generate_password_hash("admin123"))
            )


def admin_wajib_login(func):
    @wraps(func)
    def pembungkus(*args, **kwargs):
        if not session.get("admin_login"):
            return redirect(url_for("login_admin"))
        return func(*args, **kwargs)
    return pembungkus


def file_diizinkan(nama_file):
    return "." in nama_file and nama_file.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def simpan_upload(file):
    if file and file.filename and file_diizinkan(file.filename):
        nama = secure_filename(file.filename)
        nama_unik = datetime.now().strftime("%Y%m%d%H%M%S%f") + "_" + nama
        file.save(os.path.join(UPLOAD_DIR, nama_unik))
        return nama_unik
    return None


def rupiah(nilai):
    return "Rp " + f"{int(nilai):,}".replace(",", ".")


app.jinja_env.filters["rupiah"] = rupiah


@app.context_processor
def data_global():
    with koneksi() as db:
        pengaturan = db.execute("SELECT * FROM pengaturan WHERE id=1").fetchone()
    return {"pengaturan": pengaturan}


@app.route("/")
def beranda():
    with koneksi() as db:
        daftar_menu = db.execute("SELECT * FROM menu WHERE aktif=1 ORDER BY nama").fetchall()
    return render_template("beranda.html", daftar_menu=daftar_menu)


@app.route("/pesan", methods=["GET", "POST"])
def buat_pesanan():
    if request.method == "POST":
        metode = request.form.get("metode", "")
        nama = request.form.get("nama_pemesan", "").strip()
        waktu = request.form.get("waktu_dine_in", "").strip()
        alamat = request.form.get("alamat", "").strip()
        whatsapp = request.form.get("whatsapp", "").strip()
        catatan = request.form.get("catatan", "").strip()

        if metode not in ["Pick Up di Outlet", "Dine In", "Delivery"]:
            flash("Silakan pilih metode pemesanan.", "error")
            return redirect(url_for("buat_pesanan"))
        if not nama:
            flash("Nama pemesan wajib diisi.", "error")
            return redirect(url_for("buat_pesanan"))
        if metode == "Dine In" and not waktu:
            flash("Silakan isi waktu untuk Dine In.", "error")
            return redirect(url_for("buat_pesanan"))
        if metode == "Delivery" and (not alamat or not whatsapp):
            flash("Alamat dan nomor WhatsApp wajib diisi untuk Delivery.", "error")
            return redirect(url_for("buat_pesanan"))

        ids = request.form.getlist("menu_id")
        qtys = request.form.getlist("qty")
        rincian = []
        total = 0
        with koneksi() as db:
            for menu_id, qty_raw in zip(ids, qtys):
                try:
                    qty = int(qty_raw)
                    menu_id = int(menu_id)
                except (ValueError, TypeError):
                    continue
                if qty <= 0:
                    continue
                item = db.execute("SELECT * FROM menu WHERE id=? AND aktif=1", (menu_id,)).fetchone()
                if item:
                    subtotal = item["harga"] * qty
                    total += subtotal
                    rincian.append({
                        "menu_id": item["id"], "nama": item["nama"],
                        "harga": item["harga"], "qty": qty, "subtotal": subtotal
                    })

            if not rincian:
                flash("Pilih minimal satu menu dan isi quantity lebih dari 0.", "error")
                return redirect(url_for("buat_pesanan"))

            kode = "ORD" + datetime.now().strftime("%y%m%d%H%M%S")
            sekarang = datetime.now()
            batas = sekarang + timedelta(minutes=5)
            db.execute("""
                INSERT INTO pesanan
                (kode, nama_pemesan, metode, waktu_dine_in, alamat, whatsapp, catatan,
                 rincian, total, dibuat_pada, batas_pembayaran)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (kode, nama, metode, waktu, alamat, whatsapp, catatan,
                  __import__("json").dumps(rincian, ensure_ascii=False), total,
                  sekarang.isoformat(timespec="seconds"), batas.isoformat(timespec="seconds")))
        session["kode_pesanan"] = kode
        return redirect(url_for("pembayaran", kode=kode))

    with koneksi() as db:
        daftar_menu = db.execute("SELECT * FROM menu WHERE aktif=1 ORDER BY nama").fetchall()
    return render_template("pesan.html", daftar_menu=daftar_menu)


@app.route("/pembayaran/<kode>")
def pembayaran(kode):
    with koneksi() as db:
        pesanan = db.execute("SELECT * FROM pesanan WHERE kode=?", (kode,)).fetchone()
    if not pesanan:
        abort(404)
    import json
    rincian = json.loads(pesanan["rincian"])
    return render_template("pembayaran.html", pesanan=pesanan, rincian=rincian)


@app.route("/konfirmasi-pembayaran/<kode>", methods=["POST"])
def konfirmasi_pembayaran(kode):
    with koneksi() as db:
        pesanan = db.execute("SELECT * FROM pesanan WHERE kode=?", (kode,)).fetchone()
        if not pesanan:
            abort(404)
        if pesanan["status_pembayaran"] == "Menunggu pembayaran":
            db.execute("""
                UPDATE pesanan SET status_pembayaran='Menunggu verifikasi',
                status_pesanan='Menunggu verifikasi' WHERE kode=?
            """, (kode,))
    flash("Konfirmasi pembayaran terkirim. Pesanan menunggu verifikasi admin.", "success")
    return redirect(url_for("status_pesanan", kode=kode))


@app.route("/status/<kode>")
def status_pesanan(kode):
    with koneksi() as db:
        pesanan = db.execute("SELECT * FROM pesanan WHERE kode=?", (kode,)).fetchone()
    if not pesanan:
        abort(404)
    return render_template("status.html", pesanan=pesanan)


@app.route("/admin/login", methods=["GET", "POST"])
def login_admin():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        with koneksi() as db:
            admin = db.execute("SELECT * FROM admin WHERE username=?", (username,)).fetchone()
        if admin and check_password_hash(admin["password"], password):
            session["admin_login"] = True
            session["admin_username"] = username
            return redirect(url_for("dashboard_admin"))
        flash("Username atau password salah.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def logout_admin():
    session.clear()
    return redirect(url_for("beranda"))


@app.route("/admin")
@admin_wajib_login
def dashboard_admin():
    with koneksi() as db:
        pesanan = db.execute("SELECT * FROM pesanan ORDER BY id DESC").fetchall()
        jumlah_menu = db.execute("SELECT COUNT(*) AS jumlah FROM menu").fetchone()["jumlah"]
    return render_template("admin_dashboard.html", pesanan=pesanan, jumlah_menu=jumlah_menu)


@app.route("/admin/pengaturan", methods=["GET", "POST"])
@admin_wajib_login
def pengaturan_admin():
    if request.method == "POST":
        nama = request.form.get("nama_perusahaan", "").strip()
        info = request.form.get("informasi_perusahaan", "").strip()
        banner = simpan_upload(request.files.get("banner"))
        qris = simpan_upload(request.files.get("gambar_qris"))
        with koneksi() as db:
            if banner and qris:
                db.execute("UPDATE pengaturan SET nama_perusahaan=?, informasi_perusahaan=?, banner=?, gambar_qris=? WHERE id=1", (nama, info, banner, qris))
            elif banner:
                db.execute("UPDATE pengaturan SET nama_perusahaan=?, informasi_perusahaan=?, banner=? WHERE id=1", (nama, info, banner))
            elif qris:
                db.execute("UPDATE pengaturan SET nama_perusahaan=?, informasi_perusahaan=?, gambar_qris=? WHERE id=1", (nama, info, qris))
            else:
                db.execute("UPDATE pengaturan SET nama_perusahaan=?, informasi_perusahaan=? WHERE id=1", (nama, info))
        flash("Pengaturan berhasil disimpan.", "success")
        return redirect(url_for("pengaturan_admin"))
    return render_template("admin_pengaturan.html")


@app.route("/admin/menu", methods=["GET", "POST"])
@admin_wajib_login
def menu_admin():
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        deskripsi = request.form.get("deskripsi", "").strip()
        try:
            harga = int(request.form.get("harga", "0"))
        except ValueError:
            harga = 0
        foto = simpan_upload(request.files.get("foto"))
        if not nama or harga < 0:
            flash("Nama menu dan harga yang valid wajib diisi.", "error")
        else:
            with koneksi() as db:
                db.execute("INSERT INTO menu (nama, deskripsi, harga, foto) VALUES (?, ?, ?, ?)", (nama, deskripsi, harga, foto or ""))
            flash("Menu berhasil ditambahkan.", "success")
        return redirect(url_for("menu_admin"))
    with koneksi() as db:
        daftar_menu = db.execute("SELECT * FROM menu ORDER BY id DESC").fetchall()
    return render_template("admin_menu.html", daftar_menu=daftar_menu)


@app.route("/admin/menu/<int:menu_id>/hapus", methods=["POST"])
@admin_wajib_login
def hapus_menu(menu_id):
    with koneksi() as db:
        db.execute("DELETE FROM menu WHERE id=?", (menu_id,))
    flash("Menu berhasil dihapus.", "success")
    return redirect(url_for("menu_admin"))


@app.route("/admin/pesanan/<int:pesanan_id>/<aksi>", methods=["POST"])
@admin_wajib_login
def ubah_status_pesanan(pesanan_id, aksi):
    pilihan = {
        "verifikasi": ("Lunas", "Diproses"),
        "selesai": ("Lunas", "Selesai"),
        "tolak": ("Pembayaran ditolak", "Dibatalkan")
    }
    if aksi not in pilihan:
        abort(400)
    with koneksi() as db:
        db.execute("UPDATE pesanan SET status_pembayaran=?, status_pesanan=? WHERE id=?",
                   (*pilihan[aksi], pesanan_id))
    flash("Status pesanan berhasil diperbarui.", "success")
    return redirect(url_for("dashboard_admin"))


if __name__ == "__main__":
    inisialisasi_database()
    app.run(host="0.0.0.0", port=5000, debug=True)

