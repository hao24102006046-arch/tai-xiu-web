from flask import Flask, render_template, request, redirect, session
from flask_bcrypt import Bcrypt
import sqlite3
import random
import os

app = Flask(__name__)
app.secret_key = "secret_key_taixiu_123"    # khóa session
bcrypt = Bcrypt(app)

# -------------------------
# HÀM KẾT NỐI DATABASE
# -------------------------
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# -------------------------
# TẠO BẢNG USERS nếu chưa có
# -------------------------
with get_db() as db:
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            sodu INTEGER DEFAULT 1000
        );
    """)
    db.commit()

# -------------------------
# TRANG ĐĂNG KÝ
# -------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # mã hóa mật khẩu
        pw_hash = bcrypt.generate_password_hash(password).decode("utf-8")

        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO users (username, password) VALUES (?, ?)",
                    (username, pw_hash)
                )
                db.commit()
            return redirect("/login")
        except:
            return "Tên tài khoản đã tồn tại!"

    return render_template("register.html")

# -------------------------
# TRANG ĐĂNG NHẬP
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if user and bcrypt.check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect("/")
        else:
            return "Sai tài khoản hoặc mật khẩu"

    return render_template("login.html")

# -------------------------
# TRANG ĐĂNG XUẤT
# -------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# -------------------------
# TRANG NẠP TIỀN
# -------------------------
@app.route("/nap", methods=["GET", "POST"])
def nap():
    if "user_id" not in session:
        return redirect("/login")

    message = ""

    # lấy số dư hiện tại
    with get_db() as db:
        user = db.execute(
            "SELECT sodu FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()
        sodu_hien_tai = user["sodu"]

    if request.method == "POST":
        try:
            so_tien = int(request.form["so_tien"])
        except:
            message = "Phải nhập số nguyên!"
            so_tien = 0

        if so_tien <= 0:
            message = "Số tiền nạp phải > 0!"
        else:
            sodu_moi = sodu_hien_tai + so_tien
            with get_db() as db:
                db.execute(
                    "UPDATE users SET sodu = ? WHERE id = ?",
                    (sodu_moi, session["user_id"])
                )
                db.commit()
            message = f"Đã nạp {so_tien} xu!"
            sodu_hien_tai = sodu_moi

    return render_template("nap.html", sodu=sodu_hien_tai, message=message)

# -------------------------
# TRANG RÚT TIỀN
# -------------------------
@app.route("/rut", methods=["GET", "POST"])
def rut():
    if "user_id" not in session:
        return redirect("/login")

    message = ""

    # lấy số dư hiện tại
    with get_db() as db:
        user = db.execute(
            "SELECT sodu FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()
        sodu = user["sodu"]

    if request.method == "POST":
        try:
            so_tien = int(request.form["so_tien"])
        except:
            message = "Phải nhập số nguyên!"
            so_tien = 0

        if so_tien <= 0:
            message = "Số tiền rút phải > 0!"
        elif so_tien > sodu:
            message = "Không đủ tiền để rút!"
        else:
            sodu_moi = sodu - so_tien
            with get_db() as db:
                db.execute(
                    "UPDATE users SET sodu = ? WHERE id = ?",
                    (sodu_moi, session["user_id"])
                )
                db.commit()
            message = f"Đã rút {so_tien} xu!"
            sodu = sodu_moi

    return render_template("rut.html", sodu=sodu, message=message)

# -------------------------
# TRANG CHƠI TÀI XỈU
# -------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    if "user_id" not in session:
        return redirect("/login")

    # lấy người dùng hiện tại
    with get_db() as db:
        user = db.execute(
            "SELECT * FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

    sodu = user["sodu"]
    message = ""
    dice = []
    tong = None
    result = None

    if request.method == "POST":
        cuoc = int(request.form["cuoc"])
        bet = request.form["bet"]   # "tai" hoặc "xiu"

        if cuoc <= 0:
            message = "Tiền cược phải > 0!"
        elif cuoc > sodu:
            message = "Không đủ tiền!"
        else:
            # lắc xúc xắc
            dice = [random.randint(1, 6) for _ in range(3)]
            tong = sum(dice)

            result = "tai" if tong >= 11 else "xiu"

            # tính thắng thua
            if bet == result:
                sodu += cuoc
                message = f"Bạn WIN {cuoc} xu!"
            else:
                sodu -= cuoc
                message = f"Bạn THUA {cuoc} xu!"

            # cập nhật lại số dư trong DB
            with get_db() as db:
                db.execute(
                    "UPDATE users SET sodu = ? WHERE id = ?",
                    (sodu, user["id"])
                )
                db.commit()

    return render_template(
        "index.html",
        sodu=sodu,
        message=message,
        dice=dice,
        tong=tong,
        result=result
    )

# -------------------------
# CHẠY APP
# -------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

