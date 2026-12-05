"""
E-Sports Team Manager
Flask + SQLite (5 Tables, PK/FK/Constraints, SQL JOIN, Full CRUD)

วิธีรัน:
    python -m pip install -r requirements.txt
    python app.py
    เปิด http://127.0.0.1:5000
"""

import os
import sqlite3

from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

app = Flask(__name__)
app.json.ensure_ascii = False

GAMES = ["RoV", "Valorant", "PUBG", "League of Legends", "Dota 2"]


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    """เปิด connection ใหม่ทุกครั้ง พร้อมเปิดใช้งาน Foreign Key"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Teams (
    team_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name     TEXT    NOT NULL UNIQUE,
    game_title    TEXT    NOT NULL,
    region        TEXT    NOT NULL,
    founded_year  INTEGER NOT NULL CHECK (founded_year BETWEEN 1990 AND 2100)
);

CREATE TABLE IF NOT EXISTS Players (
    player_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    ign        TEXT    NOT NULL UNIQUE,
    real_name  TEXT    NOT NULL,
    role       TEXT    NOT NULL,
    salary     REAL    NOT NULL CHECK (salary >= 0),
    team_id    INTEGER,
    FOREIGN KEY (team_id) REFERENCES Teams(team_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Gears (
    gear_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    gear_type         TEXT NOT NULL,
    brand_model       TEXT NOT NULL,
    serial_number     TEXT NOT NULL UNIQUE,
    condition_status  TEXT NOT NULL,
    player_id         INTEGER,
    FOREIGN KEY (player_id) REFERENCES Players(player_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Tournaments (
    tournament_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_name  TEXT NOT NULL,
    game_title       TEXT NOT NULL,
    prize_pool       REAL NOT NULL CHECK (prize_pool >= 0),
    start_date       DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS Match_Results (
    match_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_id  INTEGER NOT NULL,
    team_id        INTEGER NOT NULL,
    opponent_name  TEXT NOT NULL,
    score          TEXT NOT NULL,
    result_status  TEXT NOT NULL CHECK (result_status IN ('WIN', 'LOSS')),
    match_date     DATE NOT NULL,
    FOREIGN KEY (tournament_id) REFERENCES Tournaments(tournament_id) ON DELETE CASCADE,
    FOREIGN KEY (team_id)       REFERENCES Teams(team_id)             ON DELETE CASCADE
);
"""


def seed_mock_data(conn):
    """เพิ่มข้อมูลจำลองตารางละ 10 records (รวม 50 records)"""
    teams = [
        ("Siam Phoenix", "RoV", "Thailand", 2018),
        ("Bangkok Titans", "RoV", "Thailand", 2020),
        ("Neon Vipers", "Valorant", "APAC", 2020),
        ("Shadow Reapers", "Valorant", "Thailand", 2021),
        ("Desert Hawks", "PUBG", "SEA", 2017),
        ("Iron Wolves", "PUBG", "Thailand", 2019),
        ("Celestial Dragons", "League of Legends", "Korea", 2013),
        ("Storm Rift", "League of Legends", "Vietnam", 2016),
        ("Ancient Guardians", "Dota 2", "SEA", 2012),
        ("Void Walkers", "Dota 2", "Philippines", 2015),
    ]
    conn.executemany(
        "INSERT INTO Teams (team_name, game_title, region, founded_year) VALUES (?, ?, ?, ?)",
        teams,
    )

    players = [
        ("PhoenixKing", "Somchai Jaidee", "Jungler", 45000, 1),
        ("TitanSlayer", "Anan Srisuk", "Carry", 38000, 2),
        ("ViperShot", "Kittipong Wongsa", "Duelist", 52000, 3),
        ("ReaperGhost", "Natthapong Kaewmanee", "Controller", 41000, 4),
        ("HawkEye", "Pakorn Boonmee", "Sniper", 35000, 5),
        ("WolfPack", "Thanawat Rattanakul", "IGL", 40000, 6),
        ("DragonMid", "Chanon Saetang", "Mid Laner", 60000, 7),
        ("RiftWalker", "Phuwadol Chaiyo", "Support", 33000, 8),
        ("AncientCarry", "Sarawut Meesuk", "Position 1", 48000, 9),
        ("VoidSupport", "Jirayu Thongdee", "Position 5", 30000, 10),
    ]
    conn.executemany(
        "INSERT INTO Players (ign, real_name, role, salary, team_id) VALUES (?, ?, ?, ?, ?)",
        players,
    )

    gears = [
        ("Mobile Phone", "ROG Phone 8 Pro", "SN-ROV-0001", "New", 1),
        ("Mobile Phone", "iPhone 16 Pro Max", "SN-ROV-0002", "Good", 2),
        ("Mouse", "Logitech G Pro X Superlight 2", "SN-VAL-0003", "Good", 3),
        ("Keyboard", "Wooting 60HE", "SN-VAL-0004", "New", 4),
        ("Headset", "HyperX Cloud III", "SN-PUB-0005", "Fair", 5),
        ("Monitor", "ZOWIE XL2566K", "SN-PUB-0006", "Good", 6),
        ("Mouse", "Razer DeathAdder V3 Pro", "SN-LOL-0007", "New", 7),
        ("Keyboard", "SteelSeries Apex Pro TKL", "SN-LOL-0008", "Damaged", 8),
        ("Headset", "Logitech G Pro X 2", "SN-DOT-0009", "Good", 9),
        ("Mousepad", "Artisan Hayate Otsu", "SN-DOT-0010", "Fair", 10),
    ]
    conn.executemany(
        "INSERT INTO Gears (gear_type, brand_model, serial_number, condition_status, player_id) "
        "VALUES (?, ?, ?, ?, ?)",
        gears,
    )

    tournaments = [
        ("RoV Pro League 2026 Summer", "RoV", 3000000, "2026-03-01"),
        ("RoV Thailand Championship", "RoV", 1500000, "2026-07-15"),
        ("VCT Pacific Challengers", "Valorant", 2500000, "2026-02-10"),
        ("Valorant Thailand Open", "Valorant", 800000, "2026-08-05"),
        ("PUBG Nations Cup SEA", "PUBG", 2000000, "2026-04-20"),
        ("PUBG Thailand Series", "PUBG", 600000, "2026-09-01"),
        ("LoL Asia Masters", "League of Legends", 5000000, "2026-05-12"),
        ("LoL Rift Invitational", "League of Legends", 1200000, "2026-10-03"),
        ("Dota 2 SEA Major", "Dota 2", 4000000, "2026-06-18"),
        ("Dota 2 Bangkok Cup", "Dota 2", 900000, "2026-11-11"),
    ]
    conn.executemany(
        "INSERT INTO Tournaments (tournament_name, game_title, prize_pool, start_date) "
        "VALUES (?, ?, ?, ?)",
        tournaments,
    )

    matches = [
        (1, 1, "Bangkok Titans", "3-1", "WIN", "2026-03-05"),
        (2, 2, "Siam Phoenix", "2-3", "LOSS", "2026-07-20"),
        (3, 3, "Shadow Reapers", "2-0", "WIN", "2026-02-14"),
        (4, 4, "Neon Vipers", "1-2", "LOSS", "2026-08-09"),
        (5, 5, "Iron Wolves", "1st Place (52 pts)", "WIN", "2026-04-25"),
        (6, 6, "Desert Hawks", "4th Place (31 pts)", "LOSS", "2026-09-06"),
        (7, 7, "Storm Rift", "3-0", "WIN", "2026-05-16"),
        (8, 8, "Celestial Dragons", "1-3", "LOSS", "2026-10-08"),
        (9, 9, "Void Walkers", "2-1", "WIN", "2026-06-22"),
        (10, 10, "Ancient Guardians", "2-0", "WIN", "2026-11-15"),
    ]
    conn.executemany(
        "INSERT INTO Match_Results (tournament_id, team_id, opponent_name, score, result_status, match_date) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        matches,
    )
    conn.commit()


def init_db():
    """สร้างฐานข้อมูลอัตโนมัติหากยังไม่มีไฟล์ database.db และเติม Mock Data เมื่อรันครั้งแรก"""
    first_run = not os.path.exists(DB_PATH)
    conn = get_db()
    try:
        conn.executescript(SCHEMA_SQL)
        team_count = conn.execute("SELECT COUNT(*) FROM Teams").fetchone()[0]
        if first_run or team_count == 0:
            seed_mock_data(conn)
            print("[init_db] สร้างฐานข้อมูลและเพิ่ม Mock Data 50 records เรียบร้อย")
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Table configuration (whitelist คอลัมน์ ป้องกัน SQL Injection)
# ---------------------------------------------------------------------------
TABLES = {
    "teams": {
        "table": "Teams",
        "pk": "team_id",
        "columns": {
            "team_name": ("text", False),
            "game_title": ("text", False),
            "region": ("text", False),
            "founded_year": ("int", False),
        },
    },
    "players": {
        "table": "Players",
        "pk": "player_id",
        "columns": {
            "ign": ("text", False),
            "real_name": ("text", False),
            "role": ("text", False),
            "salary": ("real", False),
            "team_id": ("int", True),
        },
    },
    "gears": {
        "table": "Gears",
        "pk": "gear_id",
        "columns": {
            "gear_type": ("text", False),
            "brand_model": ("text", False),
            "serial_number": ("text", False),
            "condition_status": ("text", False),
            "player_id": ("int", True),
        },
    },
    "tournaments": {
        "table": "Tournaments",
        "pk": "tournament_id",
        "columns": {
            "tournament_name": ("text", False),
            "game_title": ("text", False),
            "prize_pool": ("real", False),
            "start_date": ("date", False),
        },
    },
    "matches": {
        "table": "Match_Results",
        "pk": "match_id",
        "columns": {
            "tournament_id": ("int", False),
            "team_id": ("int", False),
            "opponent_name": ("text", False),
            "score": ("text", False),
            "result_status": ("text", False),
            "match_date": ("date", False),
        },
    },
}


class ValidationError(Exception):
    pass


def clean_payload(cfg, data):
    """ตรวจสอบและแปลงชนิดข้อมูลก่อนบันทึก"""
    values = {}
    for col, (col_type, nullable) in cfg["columns"].items():
        raw = data.get(col)
        if raw is None or (isinstance(raw, str) and raw.strip() == ""):
            if nullable:
                values[col] = None
                continue
            raise ValidationError(f"กรุณากรอกข้อมูล '{col}'")
        try:
            if col_type == "int":
                values[col] = int(raw)
            elif col_type == "real":
                values[col] = float(raw)
            else:
                values[col] = str(raw).strip()
        except (TypeError, ValueError):
            raise ValidationError(f"ข้อมูล '{col}' ต้องเป็นตัวเลข")
    return values


def get_cfg(entity):
    cfg = TABLES.get(entity)
    if cfg is None:
        raise ValidationError("ไม่พบตารางที่ระบุ")
    return cfg


def validate_match_game(conn, values):
    """ตรวจสอบว่าทีมและรายการแข่งขันเป็นเกมเดียวกัน"""
    tr = conn.execute(
        "SELECT game_title, tournament_name FROM Tournaments WHERE tournament_id = ?",
        (values["tournament_id"],),
    ).fetchone()
    tm = conn.execute(
        "SELECT game_title, team_name FROM Teams WHERE team_id = ?",
        (values["team_id"],),
    ).fetchone()
    if tr and tm and tr["game_title"] != tm["game_title"]:
        raise ValidationError(
            f"ทีม '{tm['team_name']}' ({tm['game_title']}) ไม่ตรงกับเกมของรายการ '{tr['tournament_name']}' ({tr['game_title']})"
        )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html", games=GAMES)


@app.route("/api/data")
def api_data():
    """ดึงข้อมูลทั้งหมดสำหรับแอป (รวม SQL JOIN 3 จุด + Aggregation)"""
    conn = get_db()
    try:
        q = lambda sql: [dict(r) for r in conn.execute(sql).fetchall()]

        summary = {
            "teams": conn.execute("SELECT COUNT(*) FROM Teams").fetchone()[0],
            "players": conn.execute("SELECT COUNT(*) FROM Players").fetchone()[0],
            "gears": conn.execute("SELECT COUNT(*) FROM Gears").fetchone()[0],
            "tournaments": conn.execute("SELECT COUNT(*) FROM Tournaments").fetchone()[0],
            "wins": conn.execute(
                "SELECT COUNT(*) FROM Match_Results WHERE result_status = 'WIN'"
            ).fetchone()[0],
            "losses": conn.execute(
                "SELECT COUNT(*) FROM Match_Results WHERE result_status = 'LOSS'"
            ).fetchone()[0],
            "total_salary": conn.execute(
                "SELECT COALESCE(SUM(salary), 0) FROM Players"
            ).fetchone()[0],
            "total_prize_pool": conn.execute(
                "SELECT COALESCE(SUM(prize_pool), 0) FROM Tournaments"
            ).fetchone()[0],
            "available_gears": conn.execute(
                "SELECT COUNT(*) FROM Gears WHERE player_id IS NULL"
            ).fetchone()[0],
            "damaged_gears": conn.execute(
                "SELECT COUNT(*) FROM Gears WHERE condition_status = 'Damaged'"
            ).fetchone()[0],
        }

        # --- JOIN 1: Players LEFT JOIN Teams (+ จำนวนอุปกรณ์ที่ถือครอง) ---
        players = q("""
            SELECT p.player_id, p.ign, p.real_name, p.role, p.salary, p.team_id,
                   t.team_name, t.game_title,
                   (SELECT COUNT(*) FROM Gears g WHERE g.player_id = p.player_id) AS gear_count
            FROM Players p
            LEFT JOIN Teams t ON p.team_id = t.team_id
            ORDER BY p.player_id
        """)

        # --- JOIN 2: Gears LEFT JOIN Players LEFT JOIN Teams ---
        gears = q("""
            SELECT g.gear_id, g.gear_type, g.brand_model, g.serial_number,
                   g.condition_status, g.player_id,
                   p.ign, t.team_name, t.game_title
            FROM Gears g
            LEFT JOIN Players p ON g.player_id = p.player_id
            LEFT JOIN Teams   t ON p.team_id   = t.team_id
            ORDER BY g.gear_id
        """)

        # --- JOIN 3: Match_Results INNER JOIN Teams INNER JOIN Tournaments ---
        matches = q("""
            SELECT m.match_id, m.tournament_id, m.team_id, m.opponent_name, m.score,
                   m.result_status, m.match_date,
                   t.team_name, tr.tournament_name, tr.game_title
            FROM Match_Results m
            INNER JOIN Teams       t  ON m.team_id       = t.team_id
            INNER JOIN Tournaments tr ON m.tournament_id = tr.tournament_id
            ORDER BY m.match_date DESC, m.match_id DESC
        """)

        teams = q("""
            SELECT t.*,
                   (SELECT COUNT(*) FROM Players p WHERE p.team_id = t.team_id) AS player_count,
                   (SELECT COUNT(*) FROM Match_Results m WHERE m.team_id = t.team_id AND m.result_status = 'WIN') AS wins,
                   (SELECT COUNT(*) FROM Match_Results m WHERE m.team_id = t.team_id AND m.result_status = 'LOSS') AS losses
            FROM Teams t
            ORDER BY t.team_id
        """)

        tournaments = q("""
            SELECT tr.*,
                   (SELECT COUNT(*) FROM Match_Results m WHERE m.tournament_id = tr.tournament_id) AS match_count
            FROM Tournaments tr
            ORDER BY tr.start_date
        """)

        win_loss = q("""
            SELECT tr.game_title,
                   SUM(CASE WHEN m.result_status = 'WIN'  THEN 1 ELSE 0 END) AS wins,
                   SUM(CASE WHEN m.result_status = 'LOSS' THEN 1 ELSE 0 END) AS losses
            FROM Match_Results m
            JOIN Tournaments tr ON m.tournament_id = tr.tournament_id
            GROUP BY tr.game_title
        """)

        return jsonify(
            summary=summary,
            players=players,
            gears=gears,
            matches=matches,
            teams=teams,
            tournaments=tournaments,
            win_loss=win_loss,
        )
    finally:
        conn.close()


@app.route("/api/<entity>", methods=["POST"])
def api_create(entity):
    """CREATE: เพิ่มข้อมูลได้ทั้ง 5 ตาราง"""
    try:
        cfg = get_cfg(entity)
        values = clean_payload(cfg, request.get_json(silent=True) or {})
    except ValidationError as e:
        return jsonify(error=str(e)), 400

    cols = ", ".join(values.keys())
    marks = ", ".join("?" for _ in values)
    conn = get_db()
    try:
        if entity == "matches":
            validate_match_game(conn, values)
        cur = conn.execute(
            f"INSERT INTO {cfg['table']} ({cols}) VALUES ({marks})", list(values.values())
        )
        conn.commit()
        return jsonify(ok=True, id=cur.lastrowid), 201
    except ValidationError as e:
        return jsonify(error=str(e)), 400
    except sqlite3.IntegrityError as e:
        return jsonify(error=friendly_error(e)), 400
    finally:
        conn.close()


@app.route("/api/<entity>/<int:row_id>", methods=["PUT"])
def api_update(entity, row_id):
    """UPDATE: แก้ไขข้อมูลได้ทั้ง 5 ตาราง"""
    try:
        cfg = get_cfg(entity)
        values = clean_payload(cfg, request.get_json(silent=True) or {})
    except ValidationError as e:
        return jsonify(error=str(e)), 400

    sets = ", ".join(f"{c} = ?" for c in values)
    conn = get_db()
    try:
        if entity == "matches":
            validate_match_game(conn, values)
        cur = conn.execute(
            f"UPDATE {cfg['table']} SET {sets} WHERE {cfg['pk']} = ?",
            list(values.values()) + [row_id],
        )
        conn.commit()
        if cur.rowcount == 0:
            return jsonify(error="ไม่พบข้อมูลที่ต้องการแก้ไข"), 404
        return jsonify(ok=True)
    except ValidationError as e:
        return jsonify(error=str(e)), 400
    except sqlite3.IntegrityError as e:
        return jsonify(error=friendly_error(e)), 400
    finally:
        conn.close()


@app.route("/api/<entity>/<int:row_id>", methods=["DELETE"])
def api_delete(entity, row_id):
    """DELETE: ลบข้อมูลได้ทั้ง 5 ตาราง"""
    try:
        cfg = get_cfg(entity)
    except ValidationError as e:
        return jsonify(error=str(e)), 400

    conn = get_db()
    try:
        cur = conn.execute(f"DELETE FROM {cfg['table']} WHERE {cfg['pk']} = ?", (row_id,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify(error="ไม่พบข้อมูลที่ต้องการลบ"), 404
        return jsonify(ok=True)
    except sqlite3.IntegrityError as e:
        return jsonify(error=friendly_error(e)), 400
    finally:
        conn.close()


def friendly_error(e):
    msg = str(e)
    if "UNIQUE" in msg:
        return f"ข้อมูลซ้ำกับที่มีอยู่แล้ว ({msg.split(':')[-1].strip()})"
    if "FOREIGN KEY" in msg:
        return "ข้อมูลอ้างอิง (Foreign Key) ไม่ถูกต้อง"
    if "CHECK" in msg:
        return "ข้อมูลไม่ผ่านเงื่อนไข เช่น ตัวเลขติดลบ หรือผลการแข่งไม่ใช่ WIN/LOSS"
    if "NOT NULL" in msg:
        return "กรุณากรอกข้อมูลให้ครบถ้วน"
    return msg


init_db()

import threading
import webbrowser

if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=True)