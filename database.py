
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE = "edujarkom.db"


def koneksi_database():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def buat_tabel():
    conn = koneksi_database()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS siswa (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS progres_belajar (
                siswa_id INTEGER NOT NULL,
                materi INTEGER NOT NULL,
                percobaan INTEGER NOT NULL DEFAULT 0,
                nilai_terakhir INTEGER,
                prediksi_terakhir TEXT,
                tuntas INTEGER NOT NULL DEFAULT 0,
                putaran_belajar INTEGER NOT NULL DEFAULT 1,
                status_belajar_ulang INTEGER NOT NULL DEFAULT 0,
                status_remedial INTEGER NOT NULL DEFAULT 0,
                putaran_remedial INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (siswa_id, materi)
            )
        """)

        kolom = [
            baris["name"]
            for baris in conn.execute(
                "PRAGMA table_info(progres_belajar)"
            ).fetchall()
        ]

        tambahan = {
            "putaran_belajar":
                "INTEGER NOT NULL DEFAULT 1",
            "status_belajar_ulang":
                "INTEGER NOT NULL DEFAULT 0",
            "status_remedial":
                "INTEGER NOT NULL DEFAULT 0",
            "putaran_remedial":
                "INTEGER NOT NULL DEFAULT 0"
        }

        for nama_kolom, tipe in tambahan.items():
            if nama_kolom not in kolom:
                conn.execute(
                    f"ALTER TABLE progres_belajar "
                    f"ADD COLUMN {nama_kolom} {tipe}"
                )

        conn.commit()

    finally:
        conn.close()


def daftar_siswa(nama, username, password):
    conn = koneksi_database()

    try:
        password_hash = generate_password_hash(password)

        conn.execute("""
            INSERT INTO siswa (nama, username, password)
            VALUES (?, ?, ?)
        """, (nama, username, password_hash))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def cari_siswa(username):
    conn = koneksi_database()

    try:
        return conn.execute("""
            SELECT * FROM siswa WHERE username = ?
        """, (username,)).fetchone()

    finally:
        conn.close()


def cek_password(password_hash, password):
    return check_password_hash(password_hash, password)


def ambil_progres(siswa_id, materi):
    conn = koneksi_database()

    try:
        return conn.execute("""
            SELECT * FROM progres_belajar
            WHERE siswa_id = ? AND materi = ?
        """, (siswa_id, materi)).fetchone()

    finally:
        conn.close()


def catat_percobaan(siswa_id, materi, nilai, prediksi):
    conn = koneksi_database()

    try:
        conn.execute("BEGIN IMMEDIATE")

        progres = conn.execute("""
            SELECT * FROM progres_belajar
            WHERE siswa_id = ? AND materi = ?
        """, (siswa_id, materi)).fetchone()

        if progres:
            if (
                progres["tuntas"] == 1
                or progres["status_belajar_ulang"] == 1
                or progres["percobaan"] >= 3
            ):
                conn.rollback()
                return False, progres

            putaran_belajar = progres["putaran_belajar"]
            status_remedial = progres["status_remedial"]
            putaran_remedial = progres["putaran_remedial"]
            percobaan = progres["percobaan"] + 1

        else:
            putaran_belajar = 1
            status_remedial = 0
            putaran_remedial = 0
            percobaan = 1

        tuntas = 1 if prediksi == "Tinggi" else 0

        perlu_belajar_ulang = (
            1 if percobaan >= 3 and tuntas == 0 else 0
        )

        conn.execute("""
            INSERT INTO progres_belajar (
                siswa_id, materi, percobaan, nilai_terakhir,
                prediksi_terakhir, tuntas, putaran_belajar,
                status_belajar_ulang, status_remedial,
                putaran_remedial
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(siswa_id, materi)
            DO UPDATE SET
                percobaan = excluded.percobaan,
                nilai_terakhir = excluded.nilai_terakhir,
                prediksi_terakhir = excluded.prediksi_terakhir,
                tuntas = excluded.tuntas,
                status_belajar_ulang = excluded.status_belajar_ulang,
                status_remedial = excluded.status_remedial,
                putaran_remedial = excluded.putaran_remedial
        """, (
            siswa_id, materi, percobaan, nilai,
            prediksi, tuntas, putaran_belajar,
            perlu_belajar_ulang, status_remedial,
            putaran_remedial
        ))

        conn.commit()

        progres_baru = conn.execute("""
            SELECT * FROM progres_belajar
            WHERE siswa_id = ? AND materi = ?
        """, (siswa_id, materi)).fetchone()

        return True, progres_baru

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def mulai_putaran_baru(siswa_id, materi):
    conn = koneksi_database()

    try:
        conn.execute("BEGIN IMMEDIATE")

        progres = conn.execute("""
            SELECT * FROM progres_belajar
            WHERE siswa_id = ? AND materi = ?
        """, (siswa_id, materi)).fetchone()

        if not progres:
            conn.rollback()
            return False

        if progres["tuntas"] == 1:
            conn.rollback()
            return False

        if progres["status_belajar_ulang"] != 1:
            conn.rollback()
            return False

        putaran_belajar = progres["putaran_belajar"]
        status_remedial = progres["status_remedial"]
        putaran_remedial = progres["putaran_remedial"]

        # Tiga putaran reguler sudah selesai:
        # mulai fase remedial mandiri.
        if status_remedial == 0 and putaran_belajar >= 3:
            status_remedial = 1
            putaran_remedial = 1

        # Masih berada dalam fase reguler.
        elif status_remedial == 0:
            putaran_belajar += 1

        # Fase remedial: putaran terus bertambah tanpa batas.
        else:
            putaran_remedial += 1

        conn.execute("""
            UPDATE progres_belajar
            SET percobaan = 0,
                putaran_belajar = ?,
                status_belajar_ulang = 0,
                status_remedial = ?,
                putaran_remedial = ?
            WHERE siswa_id = ? AND materi = ?
        """, (
            putaran_belajar,
            status_remedial,
            putaran_remedial,
            siswa_id,
            materi
        ))

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
