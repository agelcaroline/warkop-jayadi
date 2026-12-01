import sqlite3

conn = sqlite3.connect("database.db")

try:
    hasil = conn.execute(
        "SELECT username FROM admin"
    ).fetchall()

    print("Daftar username Admin:")

    if hasil:
        for akun in hasil:
            print("-", akun[0])
    else:
        print("Belum ada akun Admin.")

except sqlite3.Error as error:
    print("Terjadi kesalahan:", error)

finally:
    conn.close()