import sqlite3
from werkzeug.security import generate_password_hash
from app import DB_PATH

# GANTI USERNAME DAN PASSWORD DI SINI
username_baru = "jayadi_admin"
password_baru = "jayadilaris"

# Menghubungkan ke database
conn = sqlite3.connect(DB_PATH)

try:
    cursor = conn.execute(
        """
        UPDATE admin
        SET username = ?, password = ?
        WHERE username = 'admin'
        """,
        (
            username_baru,
            generate_password_hash(password_baru)
        )
    )

    if cursor.rowcount == 1:
        conn.commit()
        print("Username dan password berhasil diganti!")
    else:
        print("Akun admin lama tidak ditemukan.")

except sqlite3.Error as error:
    conn.rollback()
    print("Terjadi kesalahan:", error)

finally:
    conn.close()

