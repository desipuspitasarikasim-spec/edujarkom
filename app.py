
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from functools import wraps
import joblib
import pandas as pd

from database import (
    buat_tabel,
    daftar_siswa,
    cari_siswa,
    cek_password,
    ambil_progres,
    catat_percobaan,
    mulai_putaran_baru
)

app = Flask(__name__)
app.secret_key = "edujarkom_kunci_prototipe_2026"

model = joblib.load("model_edujarkom.pkl")

buat_tabel()


# ==========================================
# DATA KUIS
# ==========================================

DATA_KUIS = {
    1: {
        "jawaban": ["a", "b", "c", "a", "a"],
        "soal": [
            {
                "pertanyaan": "Apa yang dimaksud dengan jaringan komputer?",
                "topik": "Pengertian jaringan komputer"
            },
            {
                "pertanyaan": "Apa manfaat jaringan komputer?",
                "topik": "Manfaat jaringan komputer"
            },
            {
                "pertanyaan": "Contoh jaringan komputer di sekolah adalah...",
                "topik": "Contoh jaringan komputer"
            },
            {
                "pertanyaan": "Perangkat yang dapat digunakan untuk menghubungkan komputer ke jaringan adalah...",
                "topik": "Perangkat jaringan"
            },
            {
                "pertanyaan": "Jaringan komputer memungkinkan kita untuk...",
                "topik": "Fungsi jaringan komputer"
            }
        ]
    },

    2: {
        "jawaban": ["c", "a", "b", "c", "a"],
        "soal": [
            {
                "pertanyaan": "Berapa jumlah lapisan dalam Model OSI?",
                "topik": "Jumlah lapisan OSI"
            },
            {
                "pertanyaan": "Lapisan OSI yang bertugas menentukan jalur pengiriman data adalah?",
                "topik": "Network Layer"
            },
            {
                "pertanyaan": "Lapisan yang berhubungan langsung dengan aplikasi pengguna adalah?",
                "topik": "Application Layer"
            },
            {
                "pertanyaan": "Lapisan OSI yang mengatur pengiriman data agar sampai dengan baik adalah?",
                "topik": "Transport Layer"
            },
            {
                "pertanyaan": "Lapisan yang bertugas mengirimkan data melalui media fisik adalah?",
                "topik": "Physical Layer"
            }
        ]
    },

    3: {
        "jawaban": ["b", "c", "a", "b", "a"],
        "soal": [
            {
                "pertanyaan": "Apa yang dimaksud dengan topologi jaringan?",
                "topik": "Pengertian topologi jaringan"
            },
            {
                "pertanyaan": "Topologi yang menggunakan satu perangkat pusat disebut?",
                "topik": "Topologi Star"
            },
            {
                "pertanyaan": "Topologi yang memiliki bentuk seperti lingkaran adalah?",
                "topik": "Topologi Ring"
            },
            {
                "pertanyaan": "Pada topologi Bus, perangkat terhubung melalui?",
                "topik": "Topologi Bus"
            },
            {
                "pertanyaan": "Topologi yang menghubungkan perangkat dengan beberapa jalur koneksi disebut?",
                "topik": "Topologi Mesh"
            }
        ]
    }
}


NAMA_MATERI = {
    1: "Konsep Dasar Jaringan Komputer",
    2: "Model Referensi OSI",
    3: "Topologi Jaringan"
}


# ==========================================
# FUNGSI BANTU
# ==========================================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "siswa_id" not in session:
            flash("Silakan login terlebih dahulu.", "error")
            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function


def materi_terbuka(nomor):
    if nomor == 1:
        return True

    progres = ambil_progres(
        session["siswa_id"],
        nomor - 1
    )

    return progres is not None and progres["tuntas"] == 1


def alamat_kuis(nomor):
    if nomor == 1:
        return url_for("kuis_1")

    return url_for("kuis_nomor", nomor=nomor)


def kuis_boleh_dibuka(progres):
    if not progres:
        return True

    if progres["tuntas"] == 1:
        return False

    if progres["status_belajar_ulang"] == 1:
        return False

    if progres["percobaan"] >= 3:
        return False

    return True


# ==========================================
# REGISTER DAN LOGIN
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        konfirmasi = request.form.get("konfirmasi_password", "")

        if not nama or not username or not password:
            flash("Semua kolom wajib diisi.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password minimal 8 karakter.", "error")
            return redirect(url_for("register"))

        if password != konfirmasi:
            flash("Konfirmasi password tidak cocok.", "error")
            return redirect(url_for("register"))

        berhasil = daftar_siswa(nama, username, password)

        if berhasil:
            flash("Pendaftaran berhasil. Silakan login.", "success")
            return redirect(url_for("login"))

        flash("Username sudah digunakan.", "error")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        siswa = cari_siswa(username)

        if siswa and cek_password(siswa["password"], password):
            session.clear()
            session["siswa_id"] = siswa["id"]
            session["nama_siswa"] = siswa["nama"]

            return redirect(url_for("home"))

        flash("Username atau password salah.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Kamu berhasil keluar.", "success")
    return redirect(url_for("login"))


# ==========================================
# BERANDA DAN DAFTAR MATERI
# ==========================================

@app.route("/")
@login_required
def home():
    return render_template("index.html")


@app.route("/materi")
@login_required
def daftar_materi():
    return render_template(
        "materi.html",
        ambil_progres=ambil_progres
    )


@app.route("/materi/1")
@login_required
def materi_1():
    progres = ambil_progres(session["siswa_id"], 1)

    return render_template(
        "materi_1.html",
        progres=progres
    )


@app.route("/materi/2")
@login_required
def materi_2():
    if not materi_terbuka(2):
        return render_template("terkunci.html")

    progres = ambil_progres(session["siswa_id"], 2)

    return render_template(
        "materi_2.html",
        progres=progres
    )


@app.route("/materi/3")
@login_required
def materi_3():
    if not materi_terbuka(3):
        return render_template("terkunci.html")

    progres = ambil_progres(session["siswa_id"], 3)

    return render_template(
        "materi_3.html",
        progres=progres
    )


@app.route("/materi/4")
@login_required
def materi_4():
    if not materi_terbuka(4):
        return render_template("terkunci.html")

    return render_template("materi_4.html")


# ==========================================
# KONFIRMASI SELESAI BELAJAR ULANG
# ==========================================

@app.route(
    "/belajar-ulang/<int:nomor>",
    methods=["POST"]
)
@login_required
def selesai_belajar_ulang(nomor):
    if nomor not in [1, 2, 3]:
        return redirect(url_for("daftar_materi"))

    if not materi_terbuka(nomor):
        return render_template("terkunci.html")

    berhasil = mulai_putaran_baru(
        session["siswa_id"],
        nomor
    )

    if berhasil:
        flash(
            "Belajar ulang berhasil dicatat. "
            "Sekarang kamu dapat mengerjakan kuis kembali.",
            "success"
        )
        return redirect(alamat_kuis(nomor))

    flash(
        "Kamu belum perlu memulai putaran belajar baru. "
        "Periksa kembali progres belajarmu.",
        "error"
    )

    if nomor == 1:
        return redirect(url_for("materi_1"))

    if nomor == 2:
        return redirect(url_for("materi_2"))

    return redirect(url_for("materi_3"))


# ==========================================
# PROSES KUIS DAN PREDIKSI AI
# ==========================================

def proses_kuis(nomor):
    if nomor not in DATA_KUIS:
        return redirect(url_for("daftar_materi"))

    if not materi_terbuka(nomor):
        return render_template("terkunci.html")

    progres_lama = ambil_progres(
        session["siswa_id"],
        nomor
    )

    if not kuis_boleh_dibuka(progres_lama):
        flash(
            "Pelajari kembali materi terlebih dahulu "
            "sebelum mengerjakan kuis berikutnya.",
            "error"
        )

        if nomor == 1:
            return redirect(url_for("materi_1"))

        if nomor == 2:
            return redirect(url_for("materi_2"))

        return redirect(url_for("materi_3"))

    jawaban_siswa = []

    for i in range(1, 6):
        jawaban = request.form.get(f"q{i}")

        if jawaban not in ["a", "b", "c"]:
            flash(
                "Jawab semua pertanyaan terlebih dahulu.",
                "error"
            )
            return redirect(alamat_kuis(nomor))

        jawaban_siswa.append(jawaban)

    data_soal = DATA_KUIS[nomor]
    kunci = data_soal["jawaban"]

    jumlah_benar = sum(
        1
        for jawaban, benar in zip(jawaban_siswa, kunci)
        if jawaban == benar
    )

    jumlah_salah = 5 - jumlah_benar
    nilai = jumlah_benar * 20

    data_prediksi = pd.DataFrame(
        [[nilai, jumlah_benar]],
        columns=["nilai_kuis", "jawaban_benar"]
    )

    prediksi = str(model.predict(data_prediksi)[0])

    if prediksi not in ["Rendah", "Sedang", "Tinggi"]:
        flash("Hasil prediksi model tidak dikenali.", "error")
        return redirect(alamat_kuis(nomor))

    berhasil, progres = catat_percobaan(
        session["siswa_id"],
        nomor,
        nilai,
        prediksi
    )

    if not berhasil:
        flash(
            "Kuis tidak dapat disimpan. "
            "Silakan periksa status belajarmu.",
            "error"
        )
        return redirect(url_for("daftar_materi"))

    percobaan = progres["percobaan"]
    putaran_belajar = progres["putaran_belajar"]
    status_remedial = progres["status_remedial"]
    putaran_remedial = progres["putaran_remedial"]

    sisa_percobaan = max(0, 3 - percobaan)

    soal_salah = []

    for i in range(5):
        if jawaban_siswa[i] != kunci[i]:
            soal_salah.append({
                "nomor": i + 1,
                "pertanyaan": data_soal["soal"][i]["pertanyaan"],
                "topik": data_soal["soal"][i]["topik"]
            })

    bisa_lanjut = prediksi == "Tinggi"
    percobaan_habis = percobaan >= 3 and not bisa_lanjut

    putaran_habis = (
        percobaan_habis
        and status_remedial == 0
        and putaran_belajar >= 3
    )

    if bisa_lanjut:
        rekomendasi = (
            "Hebat! Kamu sudah menguasai materi ini. "
            "Silakan lanjutkan ke materi berikutnya."
        )

    elif prediksi == "Sedang":
        rekomendasi = (
            "Pemahamanmu sudah cukup baik. "
            "Pelajari kembali topik yang masih salah "
            "dan kerjakan latihan lagi."
        )

    else:
        rekomendasi = (
            "Ayo pelajari kembali materi dari bagian dasar. "
            "Perhatikan penjelasan pada topik yang masih salah."
        )

    if soal_salah:
        daftar_topik = ", ".join(
            soal["topik"] for soal in soal_salah
        )
        rekomendasi += " Fokus belajar: " + daftar_topik + "."

    if percobaan_habis:
        rekomendasi += (
            " Kesempatan pada putaran ini sudah habis. "
            "Silakan kembali mempelajari materi."
        )

    if putaran_habis:
        rekomendasi += (
            " Tiga putaran reguler sudah selesai. "
            "Selanjutnya kamu akan memasuki fase remedial mandiri "
            "dengan materi penguatan tambahan."
        )

    if status_remedial == 1:
        rekomendasi += (
            f" Kamu sedang berada pada fase remedial mandiri, "
            f"putaran ke-{putaran_remedial}."
        )

    return render_template(
        "hasil_adaptif.html",
        materi_nomor=nomor,
        nama_materi=NAMA_MATERI[nomor],
        nilai=nilai,
        jumlah_benar=jumlah_benar,
        jumlah_salah=jumlah_salah,
        prediksi=prediksi,
        percobaan=percobaan,
        sisa_percobaan=sisa_percobaan,
        soal_salah=soal_salah,
        rekomendasi=rekomendasi,
        bisa_lanjut=bisa_lanjut,
        percobaan_habis=percobaan_habis,
        putaran_habis=putaran_habis,
        putaran_belajar=putaran_belajar,
        status_remedial=status_remedial,
        fase_remedial=status_remedial == 1,
        putaran_remedial=putaran_remedial,
        status_belajar_ulang=progres["status_belajar_ulang"],
        materi_berikutnya=nomor + 1
    )


# ==========================================
# ROUTE KUIS
# ==========================================

@app.route("/kuis", methods=["GET", "POST"])
@app.route("/kuis/ulang", methods=["GET", "POST"])
@login_required
def kuis_1():
    if request.method == "POST":
        return proses_kuis(1)

    progres = ambil_progres(session["siswa_id"], 1)

    if not kuis_boleh_dibuka(progres):
        flash(
            "Silakan pelajari kembali Materi 1 terlebih dahulu.",
            "error"
        )
        return redirect(url_for("materi_1"))

    return render_template(
        "kuis.html",
        progres=progres
    )


@app.route("/kuis/<int:nomor>", methods=["GET", "POST"])
@login_required
def kuis_nomor(nomor):
    if nomor not in [2, 3]:
        return redirect(url_for("daftar_materi"))

    if not materi_terbuka(nomor):
        return render_template("terkunci.html")

    if request.method == "POST":
        return proses_kuis(nomor)

    progres = ambil_progres(session["siswa_id"], nomor)

    if not kuis_boleh_dibuka(progres):
        if nomor == 2:
            return redirect(url_for("materi_2"))

        return redirect(url_for("materi_3"))

    if nomor == 2:
        return render_template(
            "kuis_2.html",
            progres=progres
        )

    return render_template(
        "kuis_3.html",
        progres=progres
    )


# ==========================================
# MENJALANKAN APLIKASI
# ==========================================

if __name__ == "__main__":
    # Agar bisa diakses perangkat lain melalui Wi-Fi yang sama
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )