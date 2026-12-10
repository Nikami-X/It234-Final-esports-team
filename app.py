"""
APEX · E-Sports Team Manager (Challengermode-Style Game Workspace Edition)
SQLite Relational Database (7 Tables, PK/FK/Constraints, SQL JOIN, Full CRUD)
วิธีรันในเครื่อง:
    streamlit run app.py
รองรับการ Deploy บน Streamlit Community Cloud (Main file path: app.py)
"""

import base64
import html
import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import date, datetime, time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

GENRES = ["MOBA", "FPS", "Battle Royale", "Sports", "Fighting", "RTS", "Card / Strategy", "Other"]
FORMAT_PRESETS = [
    "Knockout BO3/BO5",
    "Double Elimination BO3/BO5",
    "Point System / Battle Royale",
    "League / Round Robin",
    "Swiss Stage + Playoffs",
    "1v1 Knockout BO3",
]
ROUNDS = ["Group Stage", "Quarter-Final", "Semi-Final", "Grand Final"]
EVENT_TYPES = ["Scrim", "Practice", "Match"]
PLAYER_STATUSES = ["Starter", "Sub"]

EVENT_COLORS = {
    "Scrim": ("#67e8f9", "rgba(34,211,238,.14)", "rgba(34,211,238,.4)"),
    "Practice": ("#c4b5fd", "rgba(139,92,246,.14)", "rgba(139,92,246,.4)"),
    "Match": ("#fda4af", "rgba(244,63,94,.14)", "rgba(244,63,94,.4)"),
}
EVENT_COLORS_LIGHT = {
    "Scrim": ("#0e7490", "rgba(6,182,212,.13)", "rgba(8,145,178,.35)"),
    "Practice": ("#6d28d9", "rgba(139,92,246,.13)", "rgba(124,58,237,.35)"),
    "Match": ("#be123c", "rgba(244,63,94,.12)", "rgba(225,29,72,.35)"),
}

ROLE_PERMISSIONS = {
    "Admin": {
        "site": True,
        "games": True,
        "teams": True,
        "players": True,
        "tournaments": True,
        "schedules": True,
        "matches": True,
        "desc": "สิทธิ์เต็ม: ตั้งค่าเว็บ/โลโก้ จัดการเกม และ CRUD ได้ครบทุกหน้า",
    },
    "Coach": {
        "site": False,
        "games": False,
        "teams": False,
        "players": True,
        "tournaments": False,
        "schedules": True,
        "matches": True,
        "desc": "ปรับแต่งทีมตัวเอง (โลโก้/ชื่อ/ภูมิภาค) และจัดการนักกีฬา ซ้อม ผลแข่งได้",
    },
    "Player": {
        "site": False,
        "games": False,
        "teams": False,
        "players": False,
        "tournaments": False,
        "schedules": False,
        "matches": False,
        "desc": "ปรับแต่งโลโก้/ข้อมูลทีมตัวเองได้ · ส่วนอื่นเป็นโหมดดูอย่างเดียว",
    },
}

st.set_page_config(
    page_title="APEX · E-Sports Team Manager",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ===========================================================================
# 1. DATABASE LAYER (7 Relational Tables + PRAGMA foreign_keys = ON)
# ===========================================================================
def get_db():
    """เปิดการเชื่อมต่อ SQLite พร้อมบังคับใช้ Foreign Key Constraint ทุกครั้ง"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS site_settings (
    setting_id       INTEGER PRIMARY KEY CHECK (setting_id = 1),
    site_name        TEXT    NOT NULL DEFAULT 'APEX ESPORTS',
    site_subtitle    TEXT    DEFAULT 'Team Manager Pro',
    logo_url         TEXT    DEFAULT '',
    hero_banner_url  TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS games (
    game_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    game_name       TEXT    NOT NULL UNIQUE,
    genre           TEXT    NOT NULL,
    team_size       INTEGER NOT NULL DEFAULT 5 CHECK (team_size >= 1),
    default_roles   TEXT,
    default_format  TEXT,
    accent_color    TEXT    DEFAULT '#22d3ee',
    cover_url       TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS teams (
    team_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name   TEXT    NOT NULL UNIQUE,
    game_title  TEXT    NOT NULL,
    region      TEXT    DEFAULT 'Thailand',
    created_at  TEXT    NOT NULL DEFAULT (date('now')),
    logo_url    TEXT    DEFAULT '',
    FOREIGN KEY (game_title) REFERENCES games(game_name) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS players (
    player_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id     INTEGER,
    ign         TEXT    NOT NULL UNIQUE,
    full_name   TEXT    NOT NULL,
    role        TEXT    NOT NULL,
    status      TEXT    NOT NULL CHECK (status IN ('Starter', 'Sub')),
    gear_setup  TEXT,
    FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS tournaments (
    tournament_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL UNIQUE,
    game_title     TEXT    NOT NULL,
    format_type    TEXT    DEFAULT 'Knockout BO3/BO5',
    start_date     DATE,
    prize_pool     REAL    DEFAULT 0 CHECK (prize_pool >= 0),
    rules          TEXT,
    youtube_url    TEXT,
    cover_url      TEXT    DEFAULT '',
    FOREIGN KEY (game_title) REFERENCES games(game_name) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schedules (
    schedule_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    team_id         INTEGER NOT NULL,
    event_type      TEXT    NOT NULL CHECK (event_type IN ('Scrim', 'Practice', 'Match')),
    title           TEXT    NOT NULL,
    event_datetime  TEXT    NOT NULL,
    notes           TEXT,
    FOREIGN KEY (team_id) REFERENCES teams(team_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS matches (
    match_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_id   INTEGER NOT NULL,
    team_a_id       INTEGER NOT NULL,
    team_b_id       INTEGER NOT NULL,
    round_name      TEXT    NOT NULL,
    score_a         INTEGER NOT NULL DEFAULT 0 CHECK (score_a >= 0),
    score_b         INTEGER NOT NULL DEFAULT 0 CHECK (score_b >= 0),
    winner_team_id  INTEGER,
    match_date      DATE    NOT NULL,
    vod_url         TEXT,
    FOREIGN KEY (tournament_id)  REFERENCES tournaments(tournament_id) ON DELETE CASCADE,
    FOREIGN KEY (team_a_id)      REFERENCES teams(team_id)             ON DELETE CASCADE,
    FOREIGN KEY (team_b_id)      REFERENCES teams(team_id)             ON DELETE CASCADE,
    FOREIGN KEY (winner_team_id) REFERENCES teams(team_id)             ON DELETE SET NULL
);
"""


def _schema_is_compatible(conn):
    """ตรวจสอบว่า database.db มีครบทั้ง 7 ตารางและคอลัมน์ตามโครงสร้างล่าสุด"""
    expected = {
        "site_settings": {"setting_id", "site_name", "site_subtitle", "logo_url", "hero_banner_url"},
        "games": {"game_id", "game_name", "genre", "team_size", "default_roles", "default_format", "accent_color", "cover_url"},
        "teams": {"team_id", "team_name", "game_title", "region", "created_at", "logo_url"},
        "players": {"player_id", "team_id", "ign", "full_name", "role", "status", "gear_setup"},
        "tournaments": {"tournament_id", "name", "game_title", "format_type", "start_date", "prize_pool", "rules", "youtube_url", "cover_url"},
        "schedules": {"schedule_id", "team_id", "event_type", "title", "event_datetime", "notes"},
        "matches": {
            "match_id", "tournament_id", "team_a_id", "team_b_id",
            "round_name", "score_a", "score_b", "winner_team_id", "match_date", "vod_url",
        },
    }
    for tbl, cols in expected.items():
        found = {r["name"] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
        if not cols.issubset(found):
            return False
    return True


def seed_mock_data(conn):
    """เติมข้อมูลจำลองครบ 7 ตาราง (รวม 66 Records)"""
    conn.execute(
        "INSERT OR IGNORE INTO site_settings (setting_id, site_name, site_subtitle, logo_url, hero_banner_url) "
        "VALUES (1, 'APEX ESPORTS', 'Team Manager Pro · Esports Platform', '', '')"
    )

    games = [
        ("RoV", "MOBA", 5, "Jungler, Mid Laner, Carry, Support, Dark Slayer", "Knockout BO3/BO5", "#f59e0b", ""),
        ("Valorant", "FPS", 5, "Duelist, Controller, Initiator, Sentinel, Flex", "Double Elimination BO3/BO5", "#f43f5e", ""),
        ("PUBG", "Battle Royale", 4, "IGL, Fragger, Sniper, Support", "Point System / Battle Royale", "#f97316", ""),
        ("League of Legends", "MOBA", 5, "Top Laner, Jungler, Mid Laner, ADC, Support", "Knockout BO3/BO5", "#0ea5e9", ""),
        ("Dota 2", "MOBA", 5, "Position 1, Position 2, Position 3, Position 4, Position 5", "Double Elimination BO3/BO5", "#ef4444", ""),
        ("Free Fire", "Battle Royale", 4, "Rusher, Sniper, Bomber, Support", "Point System / Battle Royale", "#eab308", ""),
        ("CS2", "FPS", 5, "IGL, Entry Fragger, AWPer, Lurker, Support", "Swiss Stage + Playoffs", "#6366f1", ""),
        ("Overwatch 2", "FPS", 5, "Tank, Hitscan DPS, Flex DPS, Main Support, Flex Support", "Knockout BO3/BO5", "#ec4899", ""),
        ("Apex Legends", "Battle Royale", 3, "IGL, Fragger, Anchor", "Point System / Battle Royale", "#dc2626", ""),
        ("FC Online", "Sports", 1, "Solo Pro Player", "1v1 Knockout BO3", "#10b981", ""),
    ]
    conn.executemany(
        "INSERT INTO games (game_name, genre, team_size, default_roles, default_format, accent_color, cover_url) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        games,
    )

    teams = [
        ("Siam Phoenix", "RoV", "Thailand", "2023-01-15", ""),
        ("Bangkok Titans", "RoV", "Thailand", "2023-02-20", ""),
        ("Chao Phraya Kings", "RoV", "Thailand", "2023-05-10", ""),
        ("Lanna Falcons", "RoV", "Thailand", "2023-07-08", ""),
        ("Neon Vipers", "Valorant", "APAC", "2023-08-12", ""),
        ("Shadow Reapers", "Valorant", "Thailand", "2023-09-01", ""),
        ("Desert Hawks", "PUBG", "SEA", "2022-11-18", ""),
        ("Iron Wolves", "PUBG", "Thailand", "2023-03-25", ""),
        ("Celestial Dragons", "League of Legends", "Korea", "2022-06-30", ""),
        ("Ancient Guardians", "Dota 2", "SEA", "2022-04-14", ""),
    ]
    conn.executemany(
        "INSERT INTO teams (team_name, game_title, region, created_at, logo_url) VALUES (?, ?, ?, ?, ?)",
        teams,
    )

    players = [
        (1, "PhoenixKing", "สมชาย ใจดี", "Jungler", "Starter", "ROG Phone 8 Pro · ROG Cetra True Wireless"),
        (1, "FlareMid", "ธนกฤต แสงทอง", "Mid Laner", "Starter", "iPhone 16 Pro Max · Apple EarPods"),
        (1, "EmberSub", "พีรพัฒน์ วงศ์สุวรรณ", "Support", "Sub", "ROG Phone 8 · HyperX Cloud Earbuds"),
        (2, "TitanSlayer", "อนันต์ ศรีสุข", "Carry", "Starter", "iPhone 16 Pro Max · Sony Inzone Buds"),
        (3, "RiverTank", "กิตติศักดิ์ มั่นคง", "Dark Slayer", "Starter", "ROG Phone 8 Pro · Razer Hammerhead"),
        (4, "FalconWing", "วรพล เชียงใหม่", "Support", "Starter", "iPhone 15 Pro Max · Moondrop Chu II"),
        (5, "ViperShot", "กิตติพงศ์ วงษา", "Duelist", "Starter", "Logitech G Pro X Superlight 2 · Wooting 60HE · ZOWIE XL2566K"),
        (5, "NeonFlex", "ณัฐดนัย รุ่งเรือง", "Initiator", "Sub", "Razer Viper V3 Pro · Apex Pro Mini · Artisan Zero"),
        (6, "ReaperGhost", "ณัฐพงศ์ แก้วมณี", "Controller", "Starter", "Lamzu Atlantis · Wooting 60HE · HyperX Cloud III"),
        (7, "HawkEye", "ปกรณ์ บุญมี", "Sniper", "Starter", "Razer DeathAdder V3 Pro · Huntsman V3 Pro · G Pro X 2"),
        (8, "WolfPack", "ธนวัฒน์ รัตนกุล", "IGL", "Starter", "ZOWIE EC2-CW · Keychron Q1 · Sennheiser IE 200"),
        (9, "DragonMid", "ชานนท์ แซ่ตั้ง", "Mid Laner", "Starter", "G Pro X Superlight 2 · SteelSeries Apex Pro TKL"),
        (10, "AncientCarry", "สราวุธ มีสุข", "Position 1", "Starter", "Razer Viper V3 Pro · Wooting 80HE · Artisan Hayate Otsu"),
    ]
    conn.executemany(
        "INSERT INTO players (team_id, ign, full_name, role, status, gear_setup) VALUES (?, ?, ?, ?, ?, ?)",
        players,
    )

    tournaments = [
        (
            "RoV Pro League 2026 Winter", "RoV", "Knockout BO3/BO5", "2026-10-01", 3000000,
            "Global Ban-Pick · BO5 รอบ Playoffs และ BO7 รอบ Grand Final",
            "https://www.youtube.com/watch?v=fB8TyLTD7EE", "",
        ),
        (
            "RoV Thailand Championship 2026", "RoV", "Knockout BO3/BO5", "2026-11-15", 1500000,
            "Single Elimination BO5 · ใช้เซิร์ฟเวอร์แข่งขันกลาง",
            "https://www.youtube.com/watch?v=aR-KAldshAE", "",
        ),
        (
            "VCT Pacific Challengers 2026", "Valorant", "Double Elimination BO3/BO5", "2026-09-12", 2500000,
            "Standard Competitive Map Pool · BO3 ทุกคู่, Grand Final BO5",
            "https://www.youtube.com/watch?v=e_E9W2vsRbQ", "",
        ),
        (
            "Valorant Thailand Open Cup", "Valorant", "Double Elimination BO3/BO5", "2026-11-28", 800000,
            "Double Elimination · 13 Rounds to Win (Overtime Win by 2)",
            "https://www.youtube.com/watch?v=I76wvt0aEE4", "",
        ),
        (
            "PUBG Nations Cup SEA 2026", "PUBG", "Point System / Battle Royale", "2026-08-20", 2000000,
            "SUPER Point System · แข่ง 6 แมตช์/วัน แผนที่ Erangel / Miramar / Taego",
            "https://www.youtube.com/watch?v=DqgK4llE1cw", "",
        ),
        (
            "PUBG Thailand Series Season 12", "PUBG", "Point System / Battle Royale", "2026-10-18", 600000,
            "Squad FPP 16 ทีม · เก็บคะแนนสะสม 3 สัปดาห์",
            "https://www.youtube.com/watch?v=h7MYJghRWt0", "",
        ),
        (
            "LoL Asia Masters 2026", "League of Legends", "Knockout BO3/BO5", "2026-07-10", 5000000,
            "Fearless Draft · BO3 รอบแบ่งกลุ่ม และ BO5 รอบน็อกเอาต์",
            "https://www.youtube.com/watch?v=ZHhqwBwmRkI", "",
        ),
        (
            "LoL Rift Invitational Bangkok", "League of Legends", "League / Round Robin", "2026-12-01", 1200000,
            "Tournament Draft 5v5 · แบนทีมละ 5 ตัวละคร",
            "https://www.youtube.com/watch?v=r6zIGXun57U", "",
        ),
        (
            "Dota 2 SEA Major 2026", "Dota 2", "Double Elimination BO3/BO5", "2026-09-05", 4000000,
            "Captains Mode · Upper & Lower Bracket BO3, Final BO5",
            "https://www.youtube.com/watch?v=C3GouGa0noM", "",
        ),
        (
            "Dota 2 Bangkok Masters Cup", "Dota 2", "Knockout BO3/BO5", "2026-12-10", 900000,
            "Captains Mode · รอบชิงชนะเลิศ LAN Event",
            "https://www.youtube.com/watch?v=fB8TyLTD7EE", "",
        ),
    ]
    conn.executemany(
        "INSERT INTO tournaments (name, game_title, format_type, start_date, prize_pool, rules, youtube_url, cover_url) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        tournaments,
    )

    schedules = [
        (1, "Scrim", "Scrim BO5 vs Bangkok Titans", "2026-12-09 19:00", "ซ้อมแผนคุมเลนกลางและเดินเกมช่วง 4 นาทีแรก"),
        (1, "Practice", "วิเคราะห์ Replay รอบ Semi-Final", "2026-12-10 15:00", "เช็กจุดยืน Support และจังหวะเปิด Dark Slayer"),
        (2, "Scrim", "Scrim BO3 vs Lanna Falcons", "2026-12-09 20:30", "ทดสอบคอมพ์แครี่เลทเกม"),
        (3, "Practice", "ซ้อม Draft Global Ban-Pick", "2026-12-11 18:00", "เตรียมแผนแก้ทางทีมฝั่งตรงข้าม"),
        (4, "Match", "รอบคัดเลือก RoV Thailand Championship", "2026-12-12 17:00", "สแตนด์บายห้องแข่งก่อนเวลา 30 นาที"),
        (5, "Scrim", "Valorant Scrim: Ascent & Haven", "2026-12-09 21:00", "ซ้อม Execute ฝั่งบุก A-Site กับโค้ช"),
        (6, "Practice", "Aim Routine & Post-Plant Setup", "2026-12-10 16:30", "ฝึก Lineup Smoke และ Retake"),
        (7, "Scrim", "PUBG Lobby Scrim 6 Maps", "2026-12-11 20:00", "เน้นการหมุนเข้าวง 3-4 และสื่อสาร IGL"),
        (9, "Match", "LoL Rift Invitational Round 1", "2026-12-13 18:30", "ตรวจสอบ Patch ล่าสุดและ Rune Setup"),
        (10, "Practice", "Dota 2 Laning & Smoke Timing", "2026-12-12 19:30", "ซ้อมจังหวะ Roshan และ Vision Control"),
    ]
    conn.executemany(
        "INSERT INTO schedules (team_id, event_type, title, event_datetime, notes) VALUES (?, ?, ?, ?, ?)",
        schedules,
    )

    matches = [
        (1, 1, 4, "Quarter-Final", 3, 1, 1, "2026-10-10", "https://www.youtube.com/watch?v=fB8TyLTD7EE"),
        (1, 2, 3, "Quarter-Final", 3, 2, 2, "2026-10-11", "https://www.youtube.com/watch?v=aR-KAldshAE"),
        (1, 1, 3, "Quarter-Final", 3, 0, 1, "2026-10-12", "https://www.youtube.com/watch?v=ZHhqwBwmRkI"),
        (1, 2, 4, "Quarter-Final", 3, 1, 2, "2026-10-13", "https://www.youtube.com/watch?v=r6zIGXun57U"),
        (1, 1, 2, "Semi-Final", 3, 2, 1, "2026-10-18", "https://www.youtube.com/watch?v=C3GouGa0noM"),
        (1, 3, 4, "Semi-Final", 3, 1, 3, "2026-10-19", "https://www.youtube.com/watch?v=fB8TyLTD7EE"),
        (1, 1, 3, "Grand Final", 4, 2, 1, "2026-10-25", "https://www.youtube.com/watch?v=aR-KAldshAE"),
        (2, 2, 1, "Grand Final", 3, 2, 2, "2026-11-22", "https://www.youtube.com/watch?v=ZHhqwBwmRkI"),
        (3, 5, 6, "Semi-Final", 2, 0, 5, "2026-09-20", "https://www.youtube.com/watch?v=e_E9W2vsRbQ"),
        (4, 6, 5, "Grand Final", 3, 1, 6, "2026-12-02", "https://www.youtube.com/watch?v=I76wvt0aEE4"),
        (5, 7, 8, "Grand Final", 2, 1, 7, "2026-08-29", "https://www.youtube.com/watch?v=DqgK4llE1cw"),
        (6, 8, 7, "Semi-Final", 2, 0, 8, "2026-10-28", "https://www.youtube.com/watch?v=h7MYJghRWt0"),
    ]
    conn.executemany(
        "INSERT INTO matches (tournament_id, team_a_id, team_b_id, round_name, score_a, score_b, winner_team_id, match_date, vod_url) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        matches,
    )
    conn.commit()


def init_db():
    """สร้างฐานข้อมูล 7 ตารางอัตโนมัติ และเติม Mock Data หากยังไม่มีข้อมูล"""
    conn = get_db()
    try:
        if not _schema_is_compatible(conn):
            conn.execute("PRAGMA foreign_keys = OFF;")
            for old_tbl in (
                "Match_Results", "Gears", "matches", "schedules",
                "tournaments", "players", "teams", "games", "site_settings",
            ):
                conn.execute(f"DROP TABLE IF EXISTS {old_tbl};")
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON;")

        conn.executescript(SCHEMA_SQL)
        if conn.execute("SELECT COUNT(*) FROM site_settings").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO site_settings (setting_id, site_name, site_subtitle, logo_url, hero_banner_url) "
                "VALUES (1, 'APEX ESPORTS', 'Team Manager Pro · Esports Platform', '', '')"
            )
            conn.commit()
        if conn.execute("SELECT COUNT(*) FROM games").fetchone()[0] == 0:
            seed_mock_data(conn)
    finally:
        conn.close()


def friendly_error(e):
    msg = str(e)
    if "UNIQUE" in msg:
        return f"ข้อมูลซ้ำกับที่มีอยู่แล้ว ({msg.split(':')[-1].strip()})"
    if "FOREIGN KEY" in msg:
        return "ข้อมูลอ้างอิง (Foreign Key) ไม่ถูกต้อง"
    if "CHECK" in msg:
        return "ข้อมูลไม่ผ่านเงื่อนไข (เช่น ขนาดทีม < 1, คะแนน/เงินรางวัลติดลบ หรือสถานะไม่ถูกต้อง)"
    if "NOT NULL" in msg:
        return "กรุณากรอกข้อมูลที่จำเป็นให้ครบถ้วน"
    return msg


# ===========================================================================
# 2. SQL QUERIES (7-Table SQL JOINs & Aggregations)
# ===========================================================================
SQL_GAMES_OVERVIEW = """
SELECT
    g.game_id, g.game_name, g.genre, g.team_size, g.default_roles,
    g.default_format, g.accent_color, g.cover_url,
    (SELECT COUNT(*) FROM teams t WHERE t.game_title = g.game_name) AS team_count,
    (SELECT COUNT(*) FROM players p INNER JOIN teams t ON p.team_id = t.team_id WHERE t.game_title = g.game_name) AS player_count,
    (SELECT COUNT(*) FROM tournaments tr WHERE tr.game_title = g.game_name) AS tournament_count,
    (SELECT COUNT(*) FROM matches m INNER JOIN tournaments tr ON m.tournament_id = tr.tournament_id WHERE tr.game_title = g.game_name) AS match_count
FROM games g
ORDER BY team_count DESC, g.game_id ASC;
"""

SQL_POPULAR_TOURNAMENTS = """
SELECT
    tr.tournament_id, tr.name, tr.game_title, tr.format_type,
    tr.start_date, tr.prize_pool, tr.rules, tr.youtube_url, tr.cover_url,
    g.accent_color, g.genre,
    (SELECT COUNT(*) FROM matches m WHERE m.tournament_id = tr.tournament_id) AS match_count
FROM tournaments tr
INNER JOIN games g ON tr.game_title = g.game_name
ORDER BY tr.prize_pool DESC, tr.start_date ASC
LIMIT 6;
"""

SQL_TEAM_STANDINGS_BY_GAME = """
SELECT
    t.team_id,
    t.team_name,
    t.game_title,
    t.region,
    t.created_at,
    t.logo_url,
    (SELECT COUNT(*) FROM players p WHERE p.team_id = t.team_id) AS player_count,
    COUNT(m.match_id) AS matches_played,
    COALESCE(SUM(CASE WHEN m.winner_team_id = t.team_id THEN 1 ELSE 0 END), 0) AS wins,
    COALESCE(SUM(CASE WHEN m.winner_team_id IS NOT NULL AND m.winner_team_id != t.team_id THEN 1 ELSE 0 END), 0) AS losses
FROM teams t
LEFT JOIN matches m
    ON m.team_a_id = t.team_id OR m.team_b_id = t.team_id
WHERE t.game_title = ?
GROUP BY t.team_id
ORDER BY wins DESC, matches_played DESC, t.team_id ASC;
"""

SQL_PLAYERS_BY_GAME = """
SELECT
    p.player_id, p.team_id, p.ign, p.full_name, p.role, p.status, p.gear_setup,
    t.team_name, t.game_title
FROM players p
INNER JOIN teams t ON p.team_id = t.team_id
WHERE t.game_title = ?
ORDER BY p.player_id ASC;
"""

SQL_TOURNAMENTS_BY_GAME = """
SELECT
    tr.*,
    (SELECT COUNT(*) FROM matches m WHERE m.tournament_id = tr.tournament_id) AS match_count
FROM tournaments tr
WHERE tr.game_title = ?
ORDER BY tr.start_date ASC, tr.tournament_id ASC;
"""

SQL_SCHEDULES_BY_GAME = """
SELECT
    s.schedule_id, s.team_id, s.event_type, s.title, s.event_datetime, s.notes,
    t.team_name, t.game_title
FROM schedules s
INNER JOIN teams t ON s.team_id = t.team_id
WHERE t.game_title = ?
ORDER BY s.event_datetime ASC;
"""

SQL_MATCHES_BY_GAME = """
SELECT
    m.match_id, m.tournament_id, m.team_a_id, m.team_b_id,
    m.round_name, m.score_a, m.score_b, m.winner_team_id, m.match_date, m.vod_url,
    tr.name AS tournament_name,
    tr.game_title,
    ta.team_name AS team_a_name,
    tb.team_name AS team_b_name,
    tw.team_name AS winner_name
FROM matches m
INNER JOIN tournaments tr ON m.tournament_id = tr.tournament_id
INNER JOIN teams       ta ON m.team_a_id     = ta.team_id
INNER JOIN teams       tb ON m.team_b_id     = tb.team_id
LEFT  JOIN teams       tw ON m.winner_team_id = tw.team_id
WHERE tr.game_title = ?
ORDER BY m.match_date DESC, m.match_id DESC;
"""


def fetch_site_settings():
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM site_settings WHERE setting_id = 1").fetchone()
        if row:
            return dict(row)
        return {
            "setting_id": 1,
            "site_name": "APEX ESPORTS",
            "site_subtitle": "Team Manager Pro · Esports Platform",
            "logo_url": "",
            "hero_banner_url": "",
        }
    finally:
        conn.close()


def fetch_games():
    conn = get_db()
    try:
        return [dict(r) for r in conn.execute(SQL_GAMES_OVERVIEW).fetchall()]
    finally:
        conn.close()


def fetch_popular_tournaments():
    conn = get_db()
    try:
        return [dict(r) for r in conn.execute(SQL_POPULAR_TOURNAMENTS).fetchall()]
    finally:
        conn.close()


def fetch_global_counts():
    conn = get_db()
    try:
        return {
            tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            for tbl in ("site_settings", "games", "teams", "players", "tournaments", "schedules", "matches")
        }
    finally:
        conn.close()


def fetch_workspace_data(game_name):
    conn = get_db()
    try:
        q = lambda sql, params: [dict(r) for r in conn.execute(sql, params).fetchall()]
        teams = q(SQL_TEAM_STANDINGS_BY_GAME, (game_name,))
        players = q(SQL_PLAYERS_BY_GAME, (game_name,))
        tournaments = q(SQL_TOURNAMENTS_BY_GAME, (game_name,))
        schedules = q(SQL_SCHEDULES_BY_GAME, (game_name,))
        matches = q(SQL_MATCHES_BY_GAME, (game_name,))

        for t in teams:
            played = t["matches_played"]
            t["win_rate"] = round((t["wins"] / played) * 100, 1) if played else 0.0
            team_matches = [
                m for m in matches if m["team_a_id"] == t["team_id"] or m["team_b_id"] == t["team_id"]
            ][:5]
            t["recent_form"] = [
                "W" if m["winner_team_id"] == t["team_id"] else "L"
                for m in team_matches
                if m["winner_team_id"] is not None
            ]

        return {
            "teams": teams,
            "players": players,
            "tournaments": tournaments,
            "schedules": schedules,
            "matches": matches,
        }
    finally:
        conn.close()


def get_github_sync_config():
    """อ่านค่า GitHub Auto-Sync จาก Streamlit Secrets (ไม่ Error หากรันในเครื่องโดยไม่มี Secrets)"""
    try:
        secrets = st.secrets
        token = str(secrets.get("GITHUB_TOKEN", "") or "").strip()
        repo = str(secrets.get("GITHUB_REPO", "") or "").strip()
        branch = str(secrets.get("GITHUB_BRANCH", "main") or "main").strip()
        db_path = str(secrets.get("GITHUB_DB_PATH", "database.db") or "database.db").strip().lstrip("/")
        if token and repo and "/" in repo:
            return {
                "token": token,
                "repo": repo,
                "branch": branch,
                "db_path": db_path,
            }
    except Exception:
        pass
    return None


def _github_api_request(url, token, method="GET", payload=None):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "APEX-Esports-Manager",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sync_db_to_github(commit_message="Auto-sync database.db from Streamlit"):
    """อัปเดตไฟล์ database.db กลับขึ้น GitHub Repository ผ่าน GitHub REST API"""
    cfg = get_github_sync_config()
    if not cfg:
        return False, "not_configured"
    if not os.path.isfile(DB_PATH):
        return False, "ไม่พบไฟล์ database.db"

    api_base = f"https://api.github.com/repos/{cfg['repo']}/contents/{cfg['db_path']}"
    with open(DB_PATH, "rb") as f:
        b64_content = base64.b64encode(f.read()).decode("ascii")

    for attempt in range(2):
        sha = None
        try:
            meta = _github_api_request(f"{api_base}?ref={cfg['branch']}", cfg["token"], method="GET")
            sha = meta.get("sha")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                msg = f"GitHub GET Error {e.code}"
                st.session_state["last_github_sync"] = ("error", msg)
                return False, msg
        except Exception as e:
            msg = f"เชื่อมต่อ GitHub ไม่สำเร็จ: {e}"
            st.session_state["last_github_sync"] = ("error", msg)
            return False, msg

        body = {
            "message": commit_message,
            "content": b64_content,
            "branch": cfg["branch"],
        }
        if sha:
            body["sha"] = sha

        try:
            _github_api_request(api_base, cfg["token"], method="PUT", payload=body)
            ts = datetime.now().strftime("%H:%M:%S")
            st.session_state["last_github_sync"] = ("ok", f"อัปเดตขึ้น GitHub แล้ว ({ts})")
            return True, None
        except urllib.error.HTTPError as e:
            if e.code == 409 and attempt == 0:
                continue  # ไฟล์เพิ่งเปลี่ยน SHA บน GitHub ให้ลองดึง SHA ใหม่ 1 ครั้ง
            msg = f"GitHub Sync Error {e.code} (ตรวจสิทธิ์ Contents: Read and write ของ Token)"
            st.session_state["last_github_sync"] = ("error", msg)
            return False, msg
        except Exception as e:
            msg = f"Sync ไม่สำเร็จ: {e}"
            st.session_state["last_github_sync"] = ("error", msg)
            return False, msg

    return False, "Sync conflict"


def execute_write(sql, params):
    conn = get_db()
    ok = False
    err = None
    try:
        conn.execute(sql, params)
        conn.commit()
        ok = True
    except sqlite3.IntegrityError as e:
        err = friendly_error(e)
    finally:
        conn.close()

    if ok and get_github_sync_config():
        sync_db_to_github(f"Auto-sync database.db ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
    return ok, err


# ===========================================================================
# 3. IMAGE, THEME & HTML HELPERS (Cloud-Safe Base64 Data URI + Templates)
# ===========================================================================
def inject_css(is_light=False):
    """โหลดไฟล์ธีม HTML/CSS จากโฟลเดอร์ templates/ แล้วส่งเข้า st.html()"""
    filename = "theme_light.html" if is_light else "theme_dark.html"
    theme_path = os.path.join(BASE_DIR, "templates", filename)
    with open(theme_path, "r", encoding="utf-8") as f:
        st.html(f.read())


def image_to_data_uri(uploaded_file):
    """แปลงไฟล์รูปที่อัปโหลด (png/jpg/jpeg/webp) เป็น Base64 Data URI สำหรับเก็บใน SQLite"""
    if uploaded_file is None:
        return ""
    raw = uploaded_file.getvalue()
    if not raw:
        return ""
    mime = getattr(uploaded_file, "type", "") or ""
    if not mime.startswith("image/"):
        ext = os.path.splitext(getattr(uploaded_file, "name", "") or "")[1].lower()
        mime_map = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
        }
        mime = mime_map.get(ext, "image/png")
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def resolve_image_input(uploaded_file, url_text, current_val="", clear_flag=False):
    """จัดลำดับความสำคัญรูปภาพ: ลบรูป > ไฟล์อัปโหลด > ลิงก์ URL > คงรูปเดิม"""
    if clear_flag:
        return ""
    if uploaded_file is not None:
        return image_to_data_uri(uploaded_file)
    cleaned = (url_text or "").strip()
    if cleaned:
        return cleaned
    # ถ้ารูปเดิมเป็น Base64 Data URI และไม่ได้วาง URL ใหม่ ให้คงรูปเดิมไว้
    if str(current_val or "").startswith("data:image/"):
        return current_val
    return ""


def is_valid_image_src(src):
    if not src or not isinstance(src, str):
        return False
    s = src.strip()
    return s.startswith("data:image/") or s.startswith("http://") or s.startswith("https://")


def url_input_default(val):
    """ไม่แสดงสายอักขระ Base64 ยาวๆ ในช่อง text_input"""
    s = str(val or "").strip()
    if s.startswith("data:image/"):
        return ""
    return s


def esc(v):
    return html.escape(str(v if v is not None else ""))


def esc_attr(v):
    return html.escape(str(v if v is not None else ""), quote=True)


def money(n):
    return f"{float(n or 0):,.0f}"


def initials_of(name, max_chars=2):
    words = [w for w in str(name or "").strip().split() if w]
    if not words:
        return "AP"
    if len(words) == 1:
        return words[0][:max_chars].upper()
    return "".join(w[0] for w in words[:max_chars]).upper()


def accent_pill(text, accent_hex="#22d3ee"):
    is_light = st.session_state.get("theme_mode") == "Light Mode"
    fg = "#1e293b" if is_light else accent_hex
    bg = f"{accent_hex}22"
    bd = f"{accent_hex}66"
    return f'<span class="pill" style="color:{fg};background:{bg};border-color:{bd};">{esc(text)}</span>'


def event_pill(et):
    palette = EVENT_COLORS_LIGHT if st.session_state.get("theme_mode") == "Light Mode" else EVENT_COLORS
    fg, bg, bd = palette.get(et, ("#475569", "#f1f5f9", "#cbd5e1"))
    return f'<span class="pill" style="color:{fg};background:{bg};border-color:{bd};">{esc(et)}</span>'


def status_pill(status):
    is_light = st.session_state.get("theme_mode") == "Light Mode"
    if status == "Starter":
        fg = "#047857" if is_light else "#6ee7b7"
        return f'<span class="pill" style="color:{fg};background:rgba(16,185,129,.14);border-color:rgba(16,185,129,.4);">Starter (ตัวจริง)</span>'
    fg = "#b45309" if is_light else "#fcd34d"
    return f'<span class="pill" style="color:{fg};background:rgba(245,158,11,.14);border-color:rgba(217,119,6,.4);">Sub (สำรอง)</span>'


def render_brand_logo(logo_url):
    if is_valid_image_src(logo_url):
        return f'<div class="brand-logo-box"><img src="{esc_attr(logo_url)}" alt="Site Logo" /></div>'
    return '<div class="brand-logo-box apex-title">⚡</div>'


def render_game_poster_3_4(src, game_name, genre, team_size, accent_hex="#22d3ee"):
    ac = accent_hex if str(accent_hex or "").startswith("#") else "#22d3ee"
    size_badge = f"{team_size}v{team_size}"
    if is_valid_image_src(src):
        media_html = f'<img src="{esc_attr(src)}" alt="{esc_attr(game_name)}" />'
        bg_style = "background:#0f172a;"
    else:
        ini = initials_of(game_name, 2)
        media_html = (
            f'<div class="apex-title" style="font-size:56px;font-weight:800;color:rgba(255,255,255,.92);'
            f'letter-spacing:.08em;text-shadow:0 8px 24px rgba(0,0,0,.45);transform:translateY(-14px);">{esc(ini)}</div>'
        )
        bg_style = f"background:linear-gradient(180deg,{ac}ee 0%,#1e1b4b 58%,#090d16 100%);"
    return (
        f'<div class="game-poster-3-4" style="{bg_style}">'
        f'{media_html}'
        f'<span class="game-poster-genre">{esc(genre)}</span>'
        f'<div class="game-poster-overlay">'
        f'<div class="apex-title game-poster-title">{esc(game_name)}</div>'
        f'<div class="game-poster-meta">👥 {esc(size_badge)} · {team_size} คน/ทีม</div>'
        f'</div>'
        f'</div>'
    )


def render_cover_16_9(src, label, accent_hex="#22d3ee", badge_text=""):
    ac = accent_hex if str(accent_hex or "").startswith("#") else "#22d3ee"
    badge_html = (
        f'<span style="position:absolute;top:10px;right:10px;background:rgba(2,6,23,.76);color:#f8fafc;'
        f'border:1px solid rgba(255,255,255,.22);padding:3px 10px;border-radius:999px;font-size:11px;'
        f'font-weight:700;backdrop-filter:blur(6px);">{esc(badge_text)}</span>'
        if badge_text
        else ""
    )
    if is_valid_image_src(src):
        return (
            f'<div class="cover-16-9" style="background:#0f172a;">'
            f'<img src="{esc_attr(src)}" alt="{esc_attr(label)}" />'
            f'{badge_html}'
            f'</div>'
        )
    ini = initials_of(label, 2)
    return (
        f'<div class="cover-16-9" style="background:linear-gradient(135deg,{ac}cc 0%,#0f172a 55%,#312e81 100%);">'
        f'<div style="text-align:center;padding:10px;">'
        f'<div class="apex-title" style="font-size:30px;font-weight:800;color:#ffffff;letter-spacing:.08em;text-shadow:0 4px 16px rgba(0,0,0,.45);">{esc(ini)}</div>'
        f'<div style="font-size:11px;color:rgba(226,232,240,.88);margin-top:2px;font-weight:600;">{esc(label)}</div>'
        f'</div>'
        f'{badge_html}'
        f'</div>'
    )


def render_team_logo_sq(src, team_name, accent_hex="#22d3ee"):
    ac = accent_hex if str(accent_hex or "").startswith("#") else "#22d3ee"
    if is_valid_image_src(src):
        return (
            f'<div class="team-logo-sq" style="background:#0f172a;">'
            f'<img src="{esc_attr(src)}" alt="{esc_attr(team_name)}" />'
            f'</div>'
        )
    ini = initials_of(team_name, 2)
    return (
        f'<div class="team-logo-sq" style="background:linear-gradient(145deg,{ac}dd 0%,#1e1b4b 58%,#0f172a 100%);">'
        f'<div class="apex-title" style="font-size:36px;font-weight:800;color:#ffffff;letter-spacing:.06em;text-shadow:0 4px 16px rgba(0,0,0,.45);">{esc(ini)}</div>'
        f'</div>'
    )


def render_hero_banner(site, total_games, total_teams, total_tournaments):
    bg_url = site.get("hero_banner_url") or ""
    if is_valid_image_src(bg_url):
        bg_style = (
            f"background-image:linear-gradient(115deg,rgba(2,6,23,.88) 0%,rgba(15,23,42,.74) 55%,rgba(30,27,75,.68) 100%),"
            f"url('{esc_attr(bg_url)}');"
        )
    else:
        bg_style = (
            "background-image:radial-gradient(circle at 82% 20%,rgba(34,211,238,.28),transparent 42%),"
            "radial-gradient(circle at 18% 90%,rgba(139,92,246,.32),transparent 48%),"
            "linear-gradient(135deg,#090f1f 0%,#131c36 52%,#1e1b4b 100%);"
        )
    logo_html = (
        f'<div class="game-banner-thumb" style="width:68px;height:68px;background:rgba(15,23,42,.85);">'
        f'<img src="{esc_attr(site["logo_url"])}" alt="Logo" /></div>'
        if is_valid_image_src(site.get("logo_url"))
        else '<div class="game-banner-thumb apex-title" style="width:68px;height:68px;background:linear-gradient(135deg,#22d3ee,#6366f1);color:#020617;">⚡</div>'
    )
    st.markdown(
        f"""
        <div class="hero-banner" style="{bg_style}">
          <div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap;">
            {logo_html}
            <div style="flex:1;min-width:220px;">
              <div style="font-size:11px;font-weight:700;color:#38bdf8;text-transform:uppercase;letter-spacing:.14em;margin-bottom:4px;">ESPORTS COMPETITIVE PLATFORM</div>
              <div class="apex-title banner-title" style="font-size:32px;font-weight:800;line-height:1.15;">{esc(site.get('site_name') or 'APEX ESPORTS')}</div>
              <div class="banner-sub" style="font-size:14px;margin-top:6px;">{esc(site.get('site_subtitle') or 'Team Manager Pro')}</div>
              <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px;">
                <span style="background:rgba(15,23,42,.65);border:1px solid rgba(56,189,248,.35);color:#e2e8f0;padding:4px 12px;border-radius:999px;font-size:12px;font-weight:600;">🎮 {total_games} เกมในระบบ</span>
                <span style="background:rgba(15,23,42,.65);border:1px solid rgba(167,139,250,.35);color:#e2e8f0;padding:4px 12px;border-radius:999px;font-size:12px;font-weight:600;">🛡️ {total_teams} ทีมแข่ง</span>
                <span style="background:rgba(15,23,42,.65);border:1px solid rgba(52,211,153,.35);color:#e2e8f0;padding:4px 12px;border-radius:999px;font-size:12px;font-weight:600;">🏆 {total_tournaments} ทัวร์นาเมนต์</span>
              </div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_game_banner(game):
    ac = game["accent_color"] or "#22d3ee"
    cover = game.get("cover_url") or ""
    if is_valid_image_src(cover):
        bg_style = (
            f"background-image:linear-gradient(110deg,rgba(2,6,23,.90) 0%,rgba(15,23,42,.78) 60%,rgba(15,23,42,.62) 100%),"
            f"url('{esc_attr(cover)}');border-left:5px solid {ac};"
        )
        thumb_html = f'<div class="game-banner-thumb"><img src="{esc_attr(cover)}" alt="{esc_attr(game["game_name"])}" /></div>'
    else:
        bg_style = (
            f"background-image:linear-gradient(125deg,#0b1120 0%,{ac}44 55%,#1e1b4b 100%);border-left:5px solid {ac};"
        )
        thumb_html = (
            f'<div class="game-banner-thumb apex-title" style="background:linear-gradient(135deg,{ac},#1e1b4b);">'
            f'{esc(initials_of(game["game_name"], 2))}</div>'
        )
    st.markdown(
        f"""
        <div class="game-banner" style="{bg_style}">
          {thumb_html}
          <div style="flex:1;min-width:220px;">
            <div style="font-size:11px;font-weight:700;color:{ac};text-transform:uppercase;letter-spacing:.12em;">GAME WORKSPACE</div>
            <div class="apex-title banner-title" style="font-size:28px;font-weight:800;line-height:1.15;margin-top:2px;">{esc(game['game_name'])}</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">
              <span style="background:rgba(15,23,42,.72);border:1px solid {ac}88;color:#f8fafc;padding:3px 11px;border-radius:999px;font-size:12px;font-weight:600;">{esc(game['genre'])}</span>
              <span style="background:rgba(15,23,42,.72);border:1px solid rgba(255,255,255,.22);color:#e2e8f0;padding:3px 11px;border-radius:999px;font-size:12px;font-weight:600;">👥 {game['team_size']} คน/ทีม</span>
              <span style="background:rgba(15,23,42,.72);border:1px solid rgba(255,255,255,.22);color:#e2e8f0;padding:3px 11px;border-radius:999px;font-size:12px;font-weight:600;">🏆 {esc(game['default_format'] or 'Knockout')}</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def parse_date(val):
    try:
        return datetime.strptime(str(val)[:10], "%Y-%m-%d").date()
    except Exception:
        return date.today()


def parse_datetime_parts(val):
    try:
        dt = datetime.strptime(str(val)[:16], "%Y-%m-%d %H:%M")
        return dt.date(), dt.time()
    except Exception:
        return date.today(), time(19, 0)


def parse_roles(default_roles_str):
    if not default_roles_str:
        return []
    return [r.strip() for r in str(default_roles_str).split(",") if r.strip()]


# ===========================================================================
# 4. DIALOGS: SITE SETTINGS (ADMIN) & 7-TABLE SQL INSPECTOR
# ===========================================================================
@st.dialog("⚙️ ตั้งค่าเว็บและโลโก้ (Site Settings)", width="medium")
def show_site_settings_dialog(current_site):
    st.caption("ปรับแต่งชื่อแพลตฟอร์ม คำบรรยาย โลโก้ และภาพ Hero Banner (รองรับอัปโหลดไฟล์เก็บลง SQLite โดยตรง หรือวางลิงก์ URL)")
    with st.form("site_settings_form"):
        s_name = st.text_input("ชื่อแพลตฟอร์ม / เว็บไซต์ *", value=current_site.get("site_name") or "APEX ESPORTS")
        s_sub = st.text_input("คำบรรยายใต้ชื่อเว็บ (Subtitle)", value=current_site.get("site_subtitle") or "")

        st.markdown("**โลโก้เว็บไซต์ (Site Logo)**")
        up_logo = st.file_uploader("อัปโหลดไฟล์โลโก้ (png / jpg / jpeg / webp)", type=["png", "jpg", "jpeg", "webp"], key="site_logo_up")
        url_logo = st.text_input("หรือวางลิงก์โลโก้ (URL)", value=url_input_default(current_site.get("logo_url")), placeholder="https://...")
        clr_logo = st.checkbox("ล้างรูปโลโก้ (กลับไปใช้ไอคอน ⚡ เริ่มต้น)")

        st.markdown("**ภาพแบนเนอร์หน้าแรก (Hero Banner)**")
        up_hero = st.file_uploader("อัปโหลดภาพ Hero Banner (แนะนำ 16:9)", type=["png", "jpg", "jpeg", "webp"], key="site_hero_up")
        url_hero = st.text_input("หรือวางลิงก์ Hero Banner (URL)", value=url_input_default(current_site.get("hero_banner_url")), placeholder="https://...")
        clr_hero = st.checkbox("ล้างภาพ Hero Banner (ใช้พื้นหลังไล่สี Esports)")

        if st.form_submit_button("บันทึกการตั้งค่าเว็บ", type="primary", use_container_width=True):
            if not s_name.strip():
                st.error("กรุณากรอกชื่อเว็บไซต์")
            else:
                final_logo = resolve_image_input(up_logo, url_logo, current_site.get("logo_url", ""), clr_logo)
                final_hero = resolve_image_input(up_hero, url_hero, current_site.get("hero_banner_url", ""), clr_hero)
                ok, err = execute_write(
                    "UPDATE site_settings SET site_name=?, site_subtitle=?, logo_url=?, hero_banner_url=? WHERE setting_id=1",
                    (s_name.strip(), s_sub.strip(), final_logo, final_hero),
                )
                if ok:
                    st.toast("บันทึกการตั้งค่าเว็บและโลโก้เรียบร้อย!")
                    st.rerun()
                else:
                    st.error(err)


@st.dialog("Database Schema & SQL JOIN Inspector (7 Tables)", width="large")
def show_sql_inspector():
    counts = fetch_global_counts()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**ความสัมพันธ์ระหว่าง 7 ตาราง (Foreign Keys & Config)**")
        st.markdown(
            """
            - `site_settings` (`CHECK (setting_id = 1)` เก็บแบรนด์ โลโก้ และ Hero Banner)
            - `games (1) → (N) teams` (`ON UPDATE CASCADE ON DELETE CASCADE`)
            - `games (1) → (N) tournaments` (`ON UPDATE CASCADE ON DELETE CASCADE`)
            - `teams (1) → (N) players` (`ON DELETE SET NULL`)
            - `teams (1) → (N) schedules` (`ON DELETE CASCADE`)
            - `tournaments (1) → (N) matches` (`ON DELETE CASCADE`)
            - `teams (1) → (N) matches` (`team_a_id`, `team_b_id`, `winner_team_id`)
            """
        )
    with c2:
        st.markdown("**จำนวนข้อมูลใน SQLite ปัจจุบัน (รวมทุกเกม)**")
        total = sum(counts.values())
        st.markdown(
            f"- `site_settings`: **{counts['site_settings']}** แถว\n"
            f"- `games`: **{counts['games']}** แถว\n"
            f"- `teams`: **{counts['teams']}** แถว\n"
            f"- `players`: **{counts['players']}** แถว\n"
            f"- `tournaments`: **{counts['tournaments']}** แถว\n"
            f"- `schedules`: **{counts['schedules']}** แถว\n"
            f"- `matches`: **{counts['matches']}** แถว\n"
            f"- **รวมทั้งหมด:** **{total}** แถว"
        )
    st.caption("1) Game Lobby Overview (Subquery + INNER JOIN across games, teams, players, matches)")
    st.code(SQL_GAMES_OVERVIEW.strip(), language="sql")
    st.caption("2) Popular Tournaments Across Games (INNER JOIN tournaments + games)")
    st.code(SQL_POPULAR_TOURNAMENTS.strip(), language="sql")
    st.caption("3) Team Standings & Win Rate by Game (LEFT JOIN + COUNT/SUM)")
    st.code(SQL_TEAM_STANDINGS_BY_GAME.strip(), language="sql")
    st.caption("4) Matches & Bracket by Game (4-Table JOIN: matches + tournaments + teams A/B/Winner)")
    st.code(SQL_MATCHES_BY_GAME.strip(), language="sql")


# ===========================================================================
# 5. APP INITIALIZATION & SESSION STATE
# ===========================================================================
init_db()
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Dark Mode"
if "selected_game" not in st.session_state:
    st.session_state.selected_game = None
if "active_page" not in st.session_state:
    st.session_state.active_page = "Dashboard & Stats"
if "my_team_by_game" not in st.session_state:
    st.session_state.my_team_by_game = {}

is_light = st.session_state.theme_mode == "Light Mode"
inject_css(is_light)

site_settings = fetch_site_settings()
all_games = fetch_games()
game_lookup = {g["game_name"]: g for g in all_games}

if st.session_state.selected_game and st.session_state.selected_game not in game_lookup:
    st.session_state.selected_game = None

selected_game_name = st.session_state.selected_game
active_game = game_lookup.get(selected_game_name) if selected_game_name else None
data = fetch_workspace_data(selected_game_name) if selected_game_name else None
my_team_id = None


# ===========================================================================
# 6. SIDEBAR (Dynamic Brand, Role Switcher, My Team Ownership, Navigation)
# ===========================================================================
with st.sidebar:
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:12px;padding:4px 0 14px 0;border-bottom:1px solid rgba(56,189,248,.16);margin-bottom:14px;">
          {render_brand_logo(site_settings.get('logo_url'))}
          <div style="min-width:0;">
            <div class="apex-title" style="font-weight:700;color:var(--text-primary);font-size:15px;letter-spacing:.05em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(site_settings.get('site_name') or 'APEX ESPORTS')}</div>
            <div style="font-size:11px;color:var(--text-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(site_settings.get('site_subtitle') or 'Team Manager Pro')}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if active_game:
        ac = active_game["accent_color"] or "#22d3ee"
        st.markdown(
            f"""
            <div style="background:var(--role-box-bg);border:1px solid var(--role-box-border);border-left:4px solid {ac};border-radius:10px;padding:10px 12px;margin-bottom:8px;">
              <div style="font-size:10px;color:var(--text-muted);text-transform:uppercase;letter-spacing:.08em;">กำลังจัดการเกม</div>
              <div class="apex-title" style="font-size:16px;font-weight:700;color:var(--text-primary);margin-top:2px;">{esc(active_game['game_name'])}</div>
              <div style="font-size:11px;color:var(--text-muted);margin-top:2px;">{esc(active_game['genre'])} · {active_game['team_size']} คน/ทีม</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("⬅️ เปลี่ยนเกม", use_container_width=True):
            st.session_state.selected_game = None
            st.rerun()
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # Role Switcher
    st.markdown("<div style='font-size:11px;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin-bottom:4px;'>สลับบทบาทผู้ใช้งาน (Role)</div>", unsafe_allow_html=True)
    current_role = st.selectbox(
        "บทบาทผู้ใช้งาน",
        ["Admin", "Coach", "Player"],
        index=0,
        label_visibility="collapsed",
    )
    perms = ROLE_PERMISSIONS[current_role]
    role_color = (
        {"Admin": "#0284c7", "Coach": "#7c3aed", "Player": "#059669"}
        if is_light
        else {"Admin": "#22d3ee", "Coach": "#a78bfa", "Player": "#34d399"}
    )[current_role]
    st.markdown(
        f"<div style='font-size:12px;color:var(--text-secondary);background:var(--role-box-bg);border:1px solid var(--role-box-border);border-left:3px solid {role_color};padding:8px 10px;border-radius:8px;margin-bottom:12px;'>"
        f"<b style='color:{role_color};'>{current_role}</b><br><span style='font-size:11px;color:var(--text-muted);'>{perms['desc']}</span></div>",
        unsafe_allow_html=True,
    )

    # Coach / Player: My Team Ownership Selector (when inside a Game Workspace with teams)
    if current_role in ("Coach", "Player") and active_game and data and data["teams"]:
        st.markdown("<div style='font-size:11px;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin-bottom:4px;'>ทีมของคุณ (My Team)</div>", unsafe_allow_html=True)
        team_ids = [t["team_id"] for t in data["teams"]]
        team_labels = {t["team_id"]: t["team_name"] for t in data["teams"]}
        saved_tid = st.session_state.my_team_by_game.get(selected_game_name)
        default_idx = team_ids.index(saved_tid) if saved_tid in team_ids else 0
        my_team_id = st.selectbox(
            "ทีมของคุณ (My Team)",
            team_ids,
            index=default_idx,
            format_func=lambda x: team_labels[x],
            label_visibility="collapsed",
            key=f"my_team_sel_{selected_game_name}",
        )
        st.session_state.my_team_by_game[selected_game_name] = my_team_id
        st.caption(f"แก้ไขโลโก้/ชื่อ/ภูมิภาคได้เฉพาะทีม **{team_labels[my_team_id]}**")

    # Workspace Navigation
    if active_game and data is not None:
        st.markdown("<div style='font-size:11px;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin:10px 0 6px 0;'>เมนูระบบ</div>", unsafe_allow_html=True)
        pages = [
            ("Dashboard & Stats", "📊  Dashboard & Stats"),
            ("Teams & Players", f"🛡️  Teams & Players ({len(data['teams'])}/{len(data['players'])})"),
            ("Tournaments & LIVE/VOD", f"🏆  Tournaments & VOD ({len(data['tournaments'])})"),
            ("Schedules", f"📅  Schedules ({len(data['schedules'])})"),
            ("Matches & Bracket View", f"⚔️  Matches & Bracket ({len(data['matches'])})"),
        ]
        for p_key, p_label in pages:
            if st.button(
                p_label,
                key=f"nav_{p_key}",
                use_container_width=True,
                type="primary" if st.session_state.active_page == p_key else "secondary",
            ):
                st.session_state.active_page = p_key
                st.rerun()

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    if perms["site"]:
        if st.button("⚙️  ตั้งค่าเว็บและโลโก้", use_container_width=True):
            show_site_settings_dialog(site_settings)

    if st.button("🗄️  ดูโครงสร้าง DB & SQL JOIN", use_container_width=True):
        show_sql_inspector()

    # สถานะ GitHub Auto-Sync & ปุ่ม Sync / ดาวน์โหลด database.db (Admin)
    gh_cfg = get_github_sync_config()
    if gh_cfg:
        sync_state = st.session_state.get("last_github_sync")
        if sync_state and sync_state[0] == "error":
            st.caption(f"⚠️ GitHub Sync: {sync_state[1]}")
        elif sync_state and sync_state[0] == "ok":
            st.caption(f"☁️ {sync_state[1]}")
        else:
            st.caption(f"☁️ Auto-Sync เปิดอยู่ ({gh_cfg['repo']})")
        if perms["site"]:
            if st.button("☁️  Sync DB ขึ้น GitHub ตอนนี้", use_container_width=True):
                s_ok, s_err = sync_db_to_github("Manual sync database.db from Streamlit")
                if s_ok:
                    st.toast("อัปเดตไฟล์ database.db ขึ้น GitHub เรียบร้อย!")
                    st.rerun()
                else:
                    st.error(s_err)
    elif perms["site"]:
        st.caption("💻 Local SQLite Mode (ยังไม่ได้ตั้งค่า GitHub Secrets)")

    if perms["site"] and os.path.isfile(DB_PATH):
        with open(DB_PATH, "rb") as db_f:
            st.download_button(
                "⬇️  ดาวน์โหลด database.db",
                data=db_f.read(),
                file_name="database.db",
                mime="application/x-sqlite3",
                use_container_width=True,
            )

    # Dark / Light Mode Toggle at bottom
    st.markdown("<div style='margin-top:auto;padding-top:70px;border-bottom:1px solid rgba(148,163,184,.18);margin-bottom:12px;'></div>", unsafe_allow_html=True)
    toggled_light = st.toggle(
        "☀️ Light Mode" if is_light else "🌙 Dark Mode",
        value=is_light,
        key="theme_toggle_widget",
    )
    new_mode = "Light Mode" if toggled_light else "Dark Mode"
    if new_mode != st.session_state.theme_mode:
        st.session_state.theme_mode = new_mode
        st.rerun()


# ===========================================================================
# 7. CASE 1: ESPORTS LOBBY (Hero Banner + Browse Games + Popular Tournaments)
# ===========================================================================
if active_game is None:
    counts_all = fetch_global_counts()
    render_hero_banner(
        site_settings,
        counts_all["games"],
        counts_all["teams"],
        counts_all["tournaments"],
    )

    st.markdown("<h3 class='apex-title' style='color:var(--text-primary);margin:4px 0 2px 0;'>🎮 Browse Games</h3>", unsafe_allow_html=True)
    st.caption("เลือกเกมที่ต้องการเข้าจัดการทีม นักกีฬา รายการแข่งขัน ตารางซ้อม และสายการแข่งขัน")

    # Admin: Create New Game (with cover upload / URL)
    if perms["games"]:
        with st.expander("➕ เพิ่มเกมใหม่ (Create Game)", expanded=False):
            with st.form("add_game_form", clear_on_submit=True):
                gc1, gc2, gc3 = st.columns(3)
                with gc1:
                    ng_name = st.text_input("ชื่อเกม (ห้ามซ้ำ) *", placeholder="เช่น Mobile Legends, Rainbow Six")
                    ng_genre = st.selectbox("แนวเกม (Genre) *", GENRES)
                with gc2:
                    ng_size = st.number_input("ขนาดทีมตัวจริง (คน/ทีม) *", min_value=1, max_value=20, value=5, step=1)
                    ng_fmt = st.selectbox("รูปแบบทัวร์นาเมนต์เริ่มต้น", FORMAT_PRESETS)
                with gc3:
                    ng_roles = st.text_input("ตำแหน่งเริ่มต้น (คั่นด้วยลูกน้ำ)", placeholder="เช่น Jungler, Mid, Carry, Support")
                    ng_color = st.color_picker("สีประจำเกม (Accent Color)", value="#22d3ee")
                gi1, gi2 = st.columns(2)
                with gi1:
                    ng_cover_up = st.file_uploader("อัปโหลดภาพปกเกม (แนวตั้ง 3:4)", type=["png", "jpg", "jpeg", "webp"], key="ng_cover_up")
                with gi2:
                    ng_cover_url = st.text_input("หรือวางลิงก์ภาพปกเกม (URL)", placeholder="https://...")
                if st.form_submit_button("เพิ่มเกมใหม่ลงฐานข้อมูล", type="primary"):
                    if not ng_name.strip():
                        st.error("กรุณากรอกชื่อเกม")
                    else:
                        final_cover = resolve_image_input(ng_cover_up, ng_cover_url)
                        ok, err = execute_write(
                            "INSERT INTO games (game_name, genre, team_size, default_roles, default_format, accent_color, cover_url) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (ng_name.strip(), ng_genre, int(ng_size), ng_roles.strip(), ng_fmt, ng_color, final_cover),
                        )
                        if ok:
                            st.toast(f"เพิ่มเกม {ng_name.strip()} ลงฐานข้อมูลเรียบร้อย!")
                            st.rerun()
                        else:
                            st.error(err)

    lobby_search = st.text_input("ค้นหาเกมในระบบ", placeholder="พิมพ์ชื่อเกม หรือแนวเกม (MOBA, FPS, Battle Royale...)")
    shown_games = [
        g for g in all_games
        if not lobby_search.strip()
        or lobby_search.strip().lower() in f"{g['game_name']} {g['genre']} {g['default_roles']}".lower()
    ]

    if not shown_games:
        st.info("ไม่พบเกมที่ค้นหา")
    else:
        g_cols = st.columns(4)
        for idx, g in enumerate(shown_games):
            ac = g["accent_color"] or "#22d3ee"
            with g_cols[idx % 4]:
                st.markdown(
                    f"""
                    <div class="game-box-card" style="--game-accent:{ac};">
                      {render_game_poster_3_4(g.get('cover_url'), g['game_name'], g['genre'], g['team_size'], ac)}
                      <div class="game-poster-stats">
                        <span>🛡️ <b>{g['team_count']}</b> ทีม</span>
                        <span style="opacity:.45;">·</span>
                        <span>🎮 <b>{g['player_count']}</b> คน</span>
                        <span style="opacity:.45;">·</span>
                        <span>⚔️ <b>{g['match_count']}</b> แมตช์</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("เข้าจัดการเกมนี้ →", key=f"enter_game_{g['game_id']}", type="primary", use_container_width=True):
                    st.session_state.selected_game = g["game_name"]
                    st.session_state.active_page = "Dashboard & Stats"
                    st.rerun()

                if perms["games"]:
                    with st.expander(f"✏️ แก้ไข / 🗑️ ลบ — {g['game_name']}", expanded=False):
                        with st.form(f"edit_game_{g['game_id']}"):
                            eg_name = st.text_input("ชื่อเกม *", value=g["game_name"])
                            g_idx = GENRES.index(g["genre"]) if g["genre"] in GENRES else 0
                            eg_genre = st.selectbox("แนวเกม", GENRES, index=g_idx)
                            eg_size = st.number_input("ขนาดทีม (คน)", min_value=1, max_value=20, value=int(g["team_size"]), step=1)
                            eg_roles = st.text_input("ตำแหน่งเริ่มต้น", value=g["default_roles"] or "")
                            eg_fmt = st.text_input("รูปแบบทัวร์นาเมนต์", value=g["default_format"] or "")
                            eg_color = st.color_picker("สีประจำเกม", value=ac if str(ac).startswith("#") and len(str(ac)) == 7 else "#22d3ee")
                            eg_cover_up = st.file_uploader("อัปโหลดภาพปกใหม่ (แนวตั้ง 3:4)", type=["png", "jpg", "jpeg", "webp"], key=f"eg_cov_up_{g['game_id']}")
                            eg_cover_url = st.text_input("หรือวางลิงก์ภาพปก (URL)", value=url_input_default(g.get("cover_url")), placeholder="https://...")
                            eg_clr_cov = st.checkbox("ล้างภาพปกเกม", key=f"eg_clr_{g['game_id']}")
                            bs, bd = st.columns([2, 1])
                            with bs:
                                s_btn = st.form_submit_button("บันทึก", type="primary", use_container_width=True)
                            with bd:
                                d_btn = st.form_submit_button("ลบเกม", use_container_width=True)
                            if s_btn:
                                if not eg_name.strip():
                                    st.error("กรุณากรอกชื่อเกม")
                                else:
                                    final_cov = resolve_image_input(eg_cover_up, eg_cover_url, g.get("cover_url", ""), eg_clr_cov)
                                    ok, err = execute_write(
                                        "UPDATE games SET game_name=?, genre=?, team_size=?, default_roles=?, default_format=?, accent_color=?, cover_url=? WHERE game_id=?",
                                        (eg_name.strip(), eg_genre, int(eg_size), eg_roles.strip(), eg_fmt.strip(), eg_color, final_cov, g["game_id"]),
                                    )
                                    if ok:
                                        st.toast("อัปเดตข้อมูลเกมเรียบร้อย")
                                        st.rerun()
                                    else:
                                        st.error(err)
                            elif d_btn:
                                ok, err = execute_write("DELETE FROM games WHERE game_id=?", (g["game_id"],))
                                if ok:
                                    st.toast(f"ลบเกม {g['game_name']} เรียบร้อย")
                                    st.rerun()
                                else:
                                    st.error(err)
                st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    # Popular Tournaments Section (up to 6 featured tournaments across all games)
    popular_tr = fetch_popular_tournaments()
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    st.markdown("<h3 class='apex-title' style='color:var(--text-primary);margin-bottom:2px;'>🏆 Popular Tournaments</h3>", unsafe_allow_html=True)
    st.caption("รายการแข่งขันเด่นเงินรางวัลสูงสุดจากทุกเกม — กดเข้าสู่ทัวร์นาเมนต์เพื่อดูสายการแข่งขันและถ่ายทอดสดได้ทันที")

    if not popular_tr:
        st.info("ยังไม่มีรายการแข่งขันในระบบ")
    else:
        pt_cols = st.columns(3)
        for idx, tr in enumerate(popular_tr):
            tr_ac = tr["accent_color"] or "#22d3ee"
            with pt_cols[idx % 3]:
                st.markdown(
                    f"""
                    <div class="es-card" style="margin-bottom:8px;">
                      {render_cover_16_9(tr.get('cover_url'), tr['name'], tr_ac, tr['game_title'])}
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
                        {accent_pill(tr['format_type'] or 'Knockout', tr_ac)}
                        <span style="font-size:11px;color:var(--text-muted);">เริ่ม {esc(tr['start_date'])}</span>
                      </div>
                      <div class="apex-title" style="font-size:15px;font-weight:700;color:var(--text-primary);min-height:38px;">{esc(tr['name'])}</div>
                      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px;padding-top:8px;border-top:1px solid rgba(51,65,85,.3);">
                        <span style="color:var(--accent-win);font-weight:700;">💰 ฿{money(tr['prize_pool'])}</span>
                        <span style="font-size:12px;color:var(--text-secondary);">แมตช์: <b>{tr['match_count']}</b></span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(f"เข้าสู่ทัวร์นาเมนต์ {tr['game_title']} →", key=f"jump_tr_{tr['tournament_id']}", use_container_width=True):
                    st.session_state.selected_game = tr["game_title"]
                    st.session_state.active_page = "Tournaments & LIVE/VOD"
                    st.rerun()
                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    st.stop()


# ===========================================================================
# 8. CASE 2: GAME WORKSPACE (Scoped strictly to active_game)
# ===========================================================================
page = st.session_state.active_page
g_name = active_game["game_name"]
g_accent = active_game["accent_color"] or "#22d3ee"
g_roles = parse_roles(active_game["default_roles"])

# Game Workspace Header Banner across all 5 pages
render_game_banner(active_game)


# ---------------------------------------------------------------------------
# PAGE 1: DASHBOARD & STATS
# ---------------------------------------------------------------------------
if page == "Dashboard & Stats":
    st.markdown(f"<h3 class='apex-title' style='color:var(--text-primary);margin-bottom:2px;'>📊 Dashboard & Analytics</h3>", unsafe_allow_html=True)
    st.caption(f"สถิติเฉพาะเกม {g_name} ({active_game['genre']} · {active_game['team_size']} คน/ทีม) ดึงข้อมูลจาก SQL JOIN + COUNT/SUM")

    teams_with_matches = [t for t in data["teams"] if t["matches_played"] > 0]
    top_team = max(teams_with_matches, key=lambda x: (x["win_rate"], x["wins"])) if teams_with_matches else None
    top_team_label = top_team["team_name"] if top_team else "—"
    top_team_sub = f"Win Rate {top_team['win_rate']:.1f}% ({top_team['wins']}W-{top_team['losses']}L)" if top_team else "ยังไม่มีผลการแข่ง"

    k1, k2, k3, k4 = st.columns(4)
    kpis = [
        (k1, "ทีมในเกมนี้ (Teams)", str(len(data["teams"])), f"ขนาดทีมมาตรฐาน {active_game['team_size']} คน", "#38bdf8"),
        (k2, "นักกีฬา (Players)", str(len(data["players"])), f"ตัวจริง {sum(1 for p in data['players'] if p['status']=='Starter')} · สำรอง {sum(1 for p in data['players'] if p['status']=='Sub')}", "#a78bfa"),
        (k3, "แมตช์ทั้งหมด (Matches)", str(len(data["matches"])), f"รายการแข่ง {len(data['tournaments'])} รายการ", "#f472b6"),
        (k4, "ทีม Win Rate สูงสุด", top_team_label, top_team_sub, "#34d399"),
    ]
    for col, lbl, val, sub, accent in kpis:
        with col:
            st.markdown(
                f"""
                <div class="kpi-card" style="border-top:3px solid {accent};">
                  <div style="font-size:12px;color:var(--text-muted);">{lbl}</div>
                  <div class="apex-title" style="font-size:26px;font-weight:700;color:var(--text-primary);margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(val)}</div>
                  <div style="font-size:12px;color:{accent};margin-top:4px;">{esc(sub)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    if not data["teams"]:
        st.info(f"เกม {g_name} ยังไม่มีข้อมูลทีม — ไปที่เมนู **Teams & Players** เพื่อเริ่มสร้างทีมแรกได้เลยครับ")
    else:
        c_chart, c_table = st.columns([1.25, 1])
        with c_chart:
            st.markdown("<div class='apex-title' style='font-size:16px;font-weight:700;color:var(--text-primary);margin-bottom:6px;'>กราฟอัตราการชนะ (Win Rate %) แยกตามทีม</div>", unsafe_allow_html=True)
            chart_df = pd.DataFrame(data["teams"]).sort_values(["win_rate", "wins"], ascending=[True, True])
            colors = ["#22d3ee" if wr >= 60 else ("#818cf8" if wr >= 40 else "#fb7185") for wr in chart_df["win_rate"]]
            fig = go.Figure(
                go.Bar(
                    x=chart_df["win_rate"],
                    y=chart_df["team_name"],
                    orientation="h",
                    marker=dict(color=colors, line=dict(width=0)),
                    text=[f"{wr:.1f}% ({w}W-{l}L)" for wr, w, l in zip(chart_df["win_rate"], chart_df["wins"], chart_df["losses"])],
                    textposition="outside",
                    textfont=dict(color="#0f172a" if is_light else "#e2e8f0", size=11),
                )
            )
            axis_color = "#0f172a" if is_light else "#cbd5e1"
            fig.update_layout(
                template="plotly_white" if is_light else "plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)" if is_light else "rgba(13,20,36,0.88)",
                plot_bgcolor="rgba(0,0,0,0)" if is_light else "rgba(13,20,36,0.0)",
                font=dict(color=axis_color, family="Noto Sans Thai"),
                height=max(260, min(420, 65 * len(chart_df) + 80)),
                margin=dict(l=10, r=70, t=15, b=25),
                xaxis=dict(
                    range=[0, 118],
                    title=dict(text="Win Rate (%)", font=dict(color=axis_color)),
                    tickfont=dict(color=axis_color),
                    gridcolor="rgba(148,163,184,.32)" if is_light else "rgba(51,65,85,.35)",
                    zeroline=False,
                ),
                yaxis=dict(
                    title="",
                    tickfont=dict(color=axis_color),
                    gridcolor="rgba(148,163,184,.16)" if is_light else "rgba(51,65,85,.15)",
                ),
            )
            st.plotly_chart(fig, use_container_width=True, theme=None)

        with c_table:
            st.markdown("<div class='apex-title' style='font-size:16px;font-weight:700;color:var(--text-primary);margin-bottom:6px;'>อันดับทีมและฟอร์มย้อนหลัง (Recent Form)</div>", unsafe_allow_html=True)
            for rank, t in enumerate(data["teams"], start=1):
                form_html = "".join(
                    '<span class="form-w">W</span>' if f == "W" else '<span class="form-l">L</span>'
                    for f in t["recent_form"]
                ) or '<span style="font-size:11px;color:var(--text-muted);">ยังไม่แข่ง</span>'
                st.markdown(
                    f"""
                    <div class="es-card" style="padding:10px 14px;display:flex;justify-content:space-between;align-items:center;gap:8px;">
                      <div>
                        <span style="color:var(--text-muted);font-weight:700;margin-right:6px;">#{rank}</span>
                        <b style="color:var(--text-primary);">{esc(t['team_name'])}</b>
                        <div style="font-size:11px;color:var(--text-muted);margin-top:3px;">แข่ง {t['matches_played']} · ชนะ <b style="color:var(--accent-win);">{t['wins']}</b> · แพ้ <b style="color:var(--accent-loss);">{t['losses']}</b> · Win Rate <b>{t['win_rate']:.1f}%</b></div>
                      </div>
                      <div>{form_html}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("<div class='apex-title' style='font-size:16px;font-weight:700;color:var(--text-primary);margin:14px 0 8px 0;'>ผลการแข่งขันล่าสุด</div>", unsafe_allow_html=True)
    if not data["matches"]:
        st.info("ยังไม่มีผลการแข่งขันในเกมนี้")
    else:
        m_cols = st.columns(2)
        for idx, m in enumerate(data["matches"][:6]):
            with m_cols[idx % 2]:
                st.markdown(
                    f"""
                    <div class="es-card" style="padding:12px 16px;">
                      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                        <span>{accent_pill(m['round_name'], g_accent)} <span style="font-size:12px;color:var(--text-muted);margin-left:4px;">{esc(m['tournament_name'])}</span></span>
                        <span style="font-size:11px;color:var(--text-muted);">{esc(m['match_date'])}</span>
                      </div>
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-weight:700;color:{'var(--accent-win)' if m['winner_team_id']==m['team_a_id'] else 'var(--text-primary)'};">{esc(m['team_a_name'])}</span>
                        <span style="background:var(--score-bg);border:1px solid var(--score-border);padding:2px 12px;border-radius:8px;font-family:monospace;font-weight:700;color:var(--text-primary);">{m['score_a']} - {m['score_b']}</span>
                        <span style="font-weight:700;color:{'var(--accent-win)' if m['winner_team_id']==m['team_b_id'] else 'var(--text-primary)'};">{esc(m['team_b_name'])}</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


# ---------------------------------------------------------------------------
# PAGE 2: TEAMS & PLAYERS (4-Column Square Team Logos + Ownership Customization)
# ---------------------------------------------------------------------------
elif page == "Teams & Players":
    st.markdown("<h3 class='apex-title' style='color:var(--text-primary);margin-bottom:2px;'>🛡️ Teams & Players</h3>", unsafe_allow_html=True)
    st.caption(f"จัดการทีม โลโก้ทีม และรายชื่อนักกีฬาเฉพาะเกม {g_name} (ขนาดทีมมาตรฐาน {active_game['team_size']} คน)")

    tab_teams, tab_players = st.tabs(["🛡️ ทีม (Teams)", "🎮 นักกีฬา (Players)"])

    # --- SUBTAB: TEAMS (4-Column Square Logo Grid + Ownership) ---
    with tab_teams:
        if perms["teams"]:
            with st.expander(f"➕ สร้างทีมใหม่ในเกม {g_name} (Create Team)", expanded=False):
                with st.form("add_team_form", clear_on_submit=True):
                    tc1, tc2 = st.columns(2)
                    with tc1:
                        nt_name = st.text_input("ชื่อทีม (ห้ามซ้ำ) *")
                        nt_logo_up = st.file_uploader("อัปโหลดโลโก้ทีม (สี่เหลี่ยมจัตุรัส 1:1)", type=["png", "jpg", "jpeg", "webp"], key="nt_logo_up")
                    with tc2:
                        nt_region = st.text_input("ภูมิภาค", value="Thailand")
                        nt_logo_url = st.text_input("หรือวางลิงก์โลโก้ทีม (URL)", placeholder="https://...")
                    if st.form_submit_button("สร้างทีม", type="primary"):
                        if not nt_name.strip():
                            st.error("กรุณากรอกชื่อทีม")
                        else:
                            final_logo = resolve_image_input(nt_logo_up, nt_logo_url)
                            ok, err = execute_write(
                                "INSERT INTO teams (team_name, game_title, region, created_at, logo_url) VALUES (?, ?, ?, ?, ?)",
                                (nt_name.strip(), g_name, nt_region.strip() or "Thailand", date.today().isoformat(), final_logo),
                            )
                            if ok:
                                st.toast(f"สร้างทีม {nt_name.strip()} ในเกม {g_name} สำเร็จ!")
                                st.rerun()
                            else:
                                st.error(err)
        else:
            st.info(f"บทบาท {current_role} สามารถปรับแต่งโลโก้ ชื่อ และภูมิภาคของ **ทีมของคุณ (My Team)** ที่เลือกไว้ใน Sidebar ได้โดยตรง")

        if not data["teams"]:
            st.info(f"ยังไม่มีทีมในเกม {g_name}")
        else:
            t_cols = st.columns(4)
            for idx, t in enumerate(data["teams"]):
                is_my_team = current_role in ("Coach", "Player") and t["team_id"] == my_team_id
                can_edit_team = perms["teams"] or is_my_team
                can_delete_team = perms["teams"]  # เฉพาะ Admin เท่านั้นที่ลบทีมได้
                owner_badge = (
                    '<div style="margin-top:4px;"><span class="pill" style="color:#ffffff;background:#7c3aed;border-color:#7c3aed;">⭐ ทีมของคุณ</span></div>'
                    if is_my_team
                    else ""
                )
                with t_cols[idx % 4]:
                    st.markdown(
                        f"""
                        <div class="es-card" style="padding:12px;margin-bottom:8px;{'border:2px solid ' + g_accent + ';' if is_my_team else ''}">
                          {render_team_logo_sq(t.get('logo_url'), t['team_name'], g_accent)}
                          <div class="apex-title" style="font-size:15px;font-weight:700;color:var(--text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{esc(t['team_name'])}</div>
                          <div style="font-size:11px;color:var(--text-muted);margin-top:2px;">{esc(t['region'] or 'Thailand')} · 👥 {t['player_count']}/{active_game['team_size']}</div>
                          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px;padding-top:6px;border-top:1px solid rgba(51,65,85,.28);font-size:12px;">
                            <span><b style="color:var(--accent-win);">{t['wins']}W</b> - <b style="color:var(--accent-loss);">{t['losses']}L</b></span>
                            <b style="color:var(--accent-cyan);">{t['win_rate']:.1f}%</b>
                          </div>
                          {owner_badge}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if can_edit_team:
                        with st.expander("✏️ ปรับแต่งทีม / เปลี่ยนโลโก้", expanded=False):
                            with st.form(f"edit_team_{t['team_id']}"):
                                et_name = st.text_input("ชื่อทีม *", value=t["team_name"])
                                et_reg = st.text_input("ภูมิภาค", value=t["region"] or "")
                                et_logo_up = st.file_uploader("อัปโหลดโลโก้ทีมใหม่", type=["png", "jpg", "jpeg", "webp"], key=f"et_logo_up_{t['team_id']}")
                                et_logo_url = st.text_input("หรือวางลิงก์โลโก้ (URL)", value=url_input_default(t.get("logo_url")), placeholder="https://...")
                                et_clr_logo = st.checkbox("ล้างโลโก้ทีม", key=f"et_clr_{t['team_id']}")

                                if can_delete_team:
                                    bs, bd = st.columns([2, 1])
                                    with bs:
                                        s_btn = st.form_submit_button("บันทึก", type="primary", use_container_width=True)
                                    with bd:
                                        d_btn = st.form_submit_button("ลบทีม", use_container_width=True)
                                else:
                                    s_btn = st.form_submit_button("บันทึกการปรับแต่งทีม", type="primary", use_container_width=True)
                                    d_btn = False

                                if s_btn:
                                    if not et_name.strip():
                                        st.error("กรุณากรอกชื่อทีม")
                                    else:
                                        final_logo = resolve_image_input(et_logo_up, et_logo_url, t.get("logo_url", ""), et_clr_logo)
                                        ok, err = execute_write(
                                            "UPDATE teams SET team_name=?, region=?, logo_url=? WHERE team_id=?",
                                            (et_name.strip(), et_reg.strip(), final_logo, t["team_id"]),
                                        )
                                        if ok:
                                            st.toast("อัปเดตข้อมูลและโลโก้ทีมเรียบร้อย!")
                                            st.rerun()
                                        else:
                                            st.error(err)
                                elif d_btn and can_delete_team:
                                    ok, err = execute_write("DELETE FROM teams WHERE team_id=?", (t["team_id"],))
                                    if ok:
                                        st.toast(f"ลบทีม {t['team_name']} เรียบร้อย")
                                        st.rerun()
                                    else:
                                        st.error(err)
                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # --- SUBTAB: PLAYERS ---
    with tab_players:
        f1, f2, f3 = st.columns([2.5, 1.5, 1.2])
        with f1:
            p_search = st.text_input("ค้นหานักกีฬา (IGN / ชื่อจริง / ตำแหน่ง / อุปกรณ์)", placeholder="พิมพ์คำค้นหา...")
        with f2:
            team_filter_opts = ["ทุกทีม"] + [t["team_name"] for t in data["teams"]]
            p_team_filter = st.selectbox("กรองตามทีม", team_filter_opts)
        with f3:
            p_status_filter = st.selectbox("สถานะ", ["ทั้งหมด", "Starter", "Sub"])

        if perms["players"]:
            with st.expander("➕ เพิ่มนักกีฬาใหม่ (Create Player)", expanded=False):
                if not data["teams"]:
                    st.warning(f"กรุณาสร้างทีมในเกม {g_name} อย่างน้อย 1 ทีมก่อน (ที่แท็บ ทีม) จึงจะเพิ่มนักกีฬาเข้าสังกัดได้")
                else:
                    with st.form("add_player_form", clear_on_submit=True):
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            new_ign = st.text_input("IGN (ชื่อในเกม) *")
                            new_full = st.text_input("ชื่อ-นามสกุล *")
                        with c2:
                            role_opts = g_roles + ["กำหนดเอง (พิมพ์ด้านล่าง)"] if g_roles else ["กำหนดเอง (พิมพ์ด้านล่าง)"]
                            sel_role = st.selectbox("ตำแหน่งจากค่ามาตรฐานของเกม", role_opts)
                            custom_role = st.text_input("ตำแหน่งกำหนดเอง (ถ้าเลือกกำหนดเอง)", placeholder="เช่น Flex, Coach-Player")
                        with c3:
                            t_opts = [t["team_id"] for t in data["teams"]]
                            t_lbl = {t["team_id"]: t["team_name"] for t in data["teams"]}
                            new_tid = st.selectbox("สังกัดทีม *", t_opts, format_func=lambda x: t_lbl[x])
                            new_status = st.selectbox("สถานะ", PLAYER_STATUSES)
                        new_gear = st.text_input("อุปกรณ์ / Gear Setup", placeholder="เช่น ROG Phone 8 Pro / G Pro X Superlight 2")
                        if st.form_submit_button("บันทึกนักกีฬา", type="primary"):
                            final_role = custom_role.strip() if sel_role == "กำหนดเอง (พิมพ์ด้านล่าง)" else sel_role
                            if not new_ign.strip() or not new_full.strip() or not final_role:
                                st.error("กรุณากรอก IGN, ชื่อ-นามสกุล และตำแหน่งให้ครบถ้วน")
                            else:
                                ok, err = execute_write(
                                    "INSERT INTO players (team_id, ign, full_name, role, status, gear_setup) VALUES (?, ?, ?, ?, ?, ?)",
                                    (new_tid, new_ign.strip(), new_full.strip(), final_role, new_status, new_gear.strip()),
                                )
                                if ok:
                                    st.toast(f"เพิ่มนักกีฬา {new_ign.strip()} สำเร็จ!")
                                    st.rerun()
                                else:
                                    st.error(err)

        filtered_players = []
        for p in data["players"]:
            if p_team_filter != "ทุกทีม" and p["team_name"] != p_team_filter:
                continue
            if p_status_filter != "ทั้งหมด" and p["status"] != p_status_filter:
                continue
            if p_search.strip():
                hay = f"{p['ign']} {p['full_name']} {p['role']} {p['gear_setup']} {p['team_name']}".lower()
                if p_search.strip().lower() not in hay:
                    continue
            filtered_players.append(p)

        if not filtered_players:
            st.info(f"ยังไม่มีข้อมูลนักกีฬาในเกม {g_name} ตามเงื่อนไขที่เลือก")
        else:
            for p in filtered_players:
                st.markdown(
                    f"""
                    <div class="es-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
                      <div>
                        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                          <span class="apex-title" style="font-size:16px;font-weight:700;color:var(--accent-cyan);">{esc(p['ign'])}</span>
                          <span style="color:var(--text-muted);font-size:13px;">({esc(p['full_name'])})</span>
                          {status_pill(p['status'])}
                        </div>
                        <div style="font-size:12px;color:var(--text-secondary);margin-top:5px;">
                          ทีม: <b>{esc(p['team_name'])}</b> · ตำแหน่ง: <b>{esc(p['role'])}</b>
                        </div>
                        <div style="font-size:12px;color:var(--text-muted);margin-top:2px;">
                          🎧 Gear: {esc(p['gear_setup'] or '—')}
                        </div>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if perms["players"]:
                    with st.expander(f"✏️ แก้ไข / 🗑️ ลบ — {p['ign']}", expanded=False):
                        with st.form(f"edit_player_{p['player_id']}"):
                            ec1, ec2, ec3 = st.columns(3)
                            with ec1:
                                e_ign = st.text_input("IGN *", value=p["ign"])
                                e_full = st.text_input("ชื่อ-นามสกุล *", value=p["full_name"])
                            with ec2:
                                e_role_opts = list(dict.fromkeys([p["role"]] + g_roles)) + ["กำหนดเอง (พิมพ์ด้านล่าง)"]
                                e_sel_role = st.selectbox("ตำแหน่ง *", e_role_opts, index=0)
                                e_custom_role = st.text_input("ตำแหน่งกำหนดเอง (ถ้าเลือกกำหนดเอง)", value="")
                            with ec3:
                                t_opts = [t["team_id"] for t in data["teams"]]
                                t_lbl = {t["team_id"]: t["team_name"] for t in data["teams"]}
                                cur_idx = t_opts.index(p["team_id"]) if p["team_id"] in t_opts else 0
                                e_tid = st.selectbox("สังกัดทีม", t_opts, index=cur_idx, format_func=lambda x: t_lbl[x])
                                e_status = st.selectbox("สถานะ", PLAYER_STATUSES, index=PLAYER_STATUSES.index(p["status"]))
                            e_gear = st.text_input("อุปกรณ์ / Gear", value=p["gear_setup"] or "")
                            b_save, b_del = st.columns([3, 1])
                            with b_save:
                                save_clicked = st.form_submit_button("บันทึกการแก้ไข", type="primary", use_container_width=True)
                            with b_del:
                                del_clicked = st.form_submit_button("ลบนักกีฬา", use_container_width=True)
                            if save_clicked:
                                final_r = e_custom_role.strip() if e_sel_role == "กำหนดเอง (พิมพ์ด้านล่าง)" else e_sel_role
                                if not e_ign.strip() or not e_full.strip() or not final_r:
                                    st.error("กรุณากรอกข้อมูลให้ครบถ้วน")
                                else:
                                    ok, err = execute_write(
                                        "UPDATE players SET team_id=?, ign=?, full_name=?, role=?, status=?, gear_setup=? WHERE player_id=?",
                                        (e_tid, e_ign.strip(), e_full.strip(), final_r, e_status, e_gear.strip(), p["player_id"]),
                                    )
                                    if ok:
                                        st.toast("อัปเดตข้อมูลนักกีฬาเรียบร้อย")
                                        st.rerun()
                                    else:
                                        st.error(err)
                            elif del_clicked:
                                ok, err = execute_write("DELETE FROM players WHERE player_id=?", (p["player_id"],))
                                if ok:
                                    st.toast(f"ลบนักกีฬา {p['ign']} เรียบร้อย")
                                    st.rerun()
                                else:
                                    st.error(err)


# ---------------------------------------------------------------------------
# PAGE 3: TOURNAMENTS & LIVE/VOD (16:9 Cover + CRUD + st.video)
# ---------------------------------------------------------------------------
elif page == "Tournaments & LIVE/VOD":
    st.markdown("<h3 class='apex-title' style='color:var(--text-primary);margin-bottom:2px;'>🏆 Tournaments & LIVE / VOD</h3>", unsafe_allow_html=True)
    st.caption(f"รายการแข่งขัน ภาพปกทัวร์นาเมนต์ กติกา และรับชม YouTube Embedded เฉพาะเกม {g_name}")

    # LIVE / VOD Player Section
    st.markdown("<div class='apex-title' style='font-size:16px;font-weight:700;color:var(--accent-cyan);margin-bottom:6px;'>📺 LIVE / VOD Player (Embedded YouTube)</div>", unsafe_allow_html=True)
    video_sources = []
    for tr in data["tournaments"]:
        if tr["youtube_url"]:
            video_sources.append((f"[Tournament] {tr['name']}", tr["youtube_url"], f"รูปแบบ: {tr['format_type'] or '—'} | {tr['rules'] or ''}"))
    for m in data["matches"]:
        if m["vod_url"]:
            video_sources.append((f"[Match VOD] {m['team_a_name']} {m['score_a']}-{m['score_b']} {m['team_b_name']} ({m['round_name']})", m["vod_url"], f"{m['tournament_name']} · {m['match_date']}"))

    if not video_sources:
        st.info(f"ยังไม่มีลิงก์ถ่ายทอดสดหรือ Match VOD ในเกม {g_name}")
    else:
        v_col1, v_col2 = st.columns([1.8, 1])
        with v_col1:
            selected_idx = st.selectbox(
                "เลือกรายการถ่ายทอดสด หรือ Match VOD ที่ต้องการรับชม",
                range(len(video_sources)),
                format_func=lambda i: video_sources[i][0],
            )
            st.video(video_sources[selected_idx][1])
        with v_col2:
            st.markdown(
                f"""
                <div class="es-card" style="height:100%;">
                  <div style="font-size:11px;color:var(--accent-cyan);text-transform:uppercase;letter-spacing:.08em;">กำลังรับชม</div>
                  <div class="apex-title" style="font-size:17px;font-weight:700;color:var(--text-primary);margin:6px 0 10px 0;">{esc(video_sources[selected_idx][0])}</div>
                  <div style="font-size:13px;color:var(--text-secondary);line-height:1.6;">{esc(video_sources[selected_idx][2])}</div>
                  <div style="font-size:11px;color:var(--text-muted);margin-top:12px;word-break:break-all;">URL: {esc(video_sources[selected_idx][1])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Create Tournament (with 16:9 cover upload / URL)
    if perms["tournaments"]:
        with st.expander(f"➕ เพิ่มรายการแข่งขันใหม่ในเกม {g_name} (Create Tournament)", expanded=False):
            with st.form("add_tr_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                with c1:
                    tr_name = st.text_input("ชื่อรายการแข่งขัน (ห้ามซ้ำ) *")
                    fmt_opts = list(dict.fromkeys(([active_game["default_format"]] if active_game["default_format"] else []) + FORMAT_PRESETS))
                    tr_fmt = st.selectbox("รูปแบบการแข่งขัน (Format)", fmt_opts, index=0)
                with c2:
                    tr_date = st.date_input("วันเริ่มแข่งขัน", value=date.today())
                    tr_prize = st.number_input("เงินรางวัลรวม (บาท)", min_value=0.0, value=1000000.0, step=50000.0)
                with c3:
                    tr_yt = st.text_input("YouTube URL (LIVE/Highlight)", placeholder="https://www.youtube.com/watch?v=...")
                    tr_rules = st.text_input("กติกาการแข่งขัน", placeholder="เช่น BO5 Global Ban-Pick")
                ti1, ti2 = st.columns(2)
                with ti1:
                    tr_cov_up = st.file_uploader("อัปโหลดภาพปกทัวร์นาเมนต์ (16:9)", type=["png", "jpg", "jpeg", "webp"], key="tr_cov_up")
                with ti2:
                    tr_cov_url = st.text_input("หรือวางลิงก์ภาพปกทัวร์นาเมนต์ (URL)", placeholder="https://...")
                if st.form_submit_button("บันทึกรายการแข่ง", type="primary"):
                    if not tr_name.strip():
                        st.error("กรุณากรอกชื่อรายการแข่งขัน")
                    else:
                        final_cov = resolve_image_input(tr_cov_up, tr_cov_url)
                        ok, err = execute_write(
                            "INSERT INTO tournaments (name, game_title, format_type, start_date, prize_pool, rules, youtube_url, cover_url) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (tr_name.strip(), g_name, tr_fmt, tr_date.isoformat(), float(tr_prize), tr_rules.strip(), tr_yt.strip(), final_cov),
                        )
                        if ok:
                            st.toast(f"เพิ่มรายการ {tr_name.strip()} สำเร็จ!")
                            st.rerun()
                        else:
                            st.error(err)

    if not data["tournaments"]:
        st.info(f"ยังไม่มีรายการแข่งขันในเกม {g_name}")
    else:
        tr_cols = st.columns(2)
        for idx, tr in enumerate(data["tournaments"]):
            with tr_cols[idx % 2]:
                st.markdown(
                    f"""
                    <div class="es-card">
                      {render_cover_16_9(tr.get('cover_url'), tr['name'], g_accent, tr['format_type'] or 'Knockout')}
                      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:6px;">
                        <span class="apex-title" style="font-size:17px;font-weight:700;color:var(--text-primary);">{esc(tr['name'])}</span>
                        <span style="font-size:12px;color:var(--text-muted);">เริ่ม {esc(tr['start_date'])}</span>
                      </div>
                      <div style="font-size:12px;color:var(--text-muted);margin-top:4px;">{esc(tr['rules'] or '—')}</div>
                      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:10px;padding-top:8px;border-top:1px solid rgba(51,65,85,.35);">
                        <span style="color:var(--accent-win);font-weight:700;">💰 ฿{money(tr['prize_pool'])}</span>
                        <span style="font-size:12px;color:var(--text-secondary);">แมตช์ในระบบ: <b>{tr['match_count']}</b></span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if perms["tournaments"]:
                    with st.expander(f"✏️ แก้ไข / 🗑️ ลบ — {tr['name']}", expanded=False):
                        with st.form(f"edit_tr_{tr['tournament_id']}"):
                            en = st.text_input("ชื่อรายการ *", value=tr["name"])
                            efmt_opts = list(dict.fromkeys(([tr["format_type"]] if tr["format_type"] else []) + FORMAT_PRESETS))
                            efmt = st.selectbox("รูปแบบการแข่งขัน", efmt_opts, index=0)
                            ed = st.date_input("วันเริ่มแข่ง", value=parse_date(tr["start_date"]))
                            ep = st.number_input("เงินรางวัล (บาท)", min_value=0.0, value=float(tr["prize_pool"] or 0), step=50000.0)
                            er = st.text_input("กติกา", value=tr["rules"] or "")
                            ey = st.text_input("YouTube URL", value=tr["youtube_url"] or "")
                            ecov_up = st.file_uploader("อัปโหลดภาพปกใหม่ (16:9)", type=["png", "jpg", "jpeg", "webp"], key=f"etr_cov_up_{tr['tournament_id']}")
                            ecov_url = st.text_input("หรือวางลิงก์ภาพปก (URL)", value=url_input_default(tr.get("cover_url")), placeholder="https://...")
                            ecov_clr = st.checkbox("ล้างภาพปกทัวร์นาเมนต์", key=f"etr_clr_{tr['tournament_id']}")
                            bs, bd = st.columns([3, 1])
                            with bs:
                                s_btn = st.form_submit_button("บันทึก", type="primary", use_container_width=True)
                            with bd:
                                d_btn = st.form_submit_button("ลบ", use_container_width=True)
                            if s_btn:
                                if not en.strip():
                                    st.error("กรุณากรอกชื่อรายการแข่งขัน")
                                else:
                                    final_cov = resolve_image_input(ecov_up, ecov_url, tr.get("cover_url", ""), ecov_clr)
                                    ok, err = execute_write(
                                        "UPDATE tournaments SET name=?, format_type=?, start_date=?, prize_pool=?, rules=?, youtube_url=?, cover_url=? WHERE tournament_id=?",
                                        (en.strip(), efmt, ed.isoformat(), float(ep), er.strip(), ey.strip(), final_cov, tr["tournament_id"]),
                                    )
                                    if ok:
                                        st.toast("อัปเดตรายการแข่งขันเรียบร้อย")
                                        st.rerun()
                                    else:
                                        st.error(err)
                            elif d_btn:
                                ok, err = execute_write("DELETE FROM tournaments WHERE tournament_id=?", (tr["tournament_id"],))
                                if ok:
                                    st.toast(f"ลบรายการ {tr['name']} เรียบร้อย")
                                    st.rerun()
                                else:
                                    st.error(err)


# ---------------------------------------------------------------------------
# PAGE 4: SCHEDULES (FULL CRUD — Scoped to selected_game)
# ---------------------------------------------------------------------------
elif page == "Schedules":
    st.markdown("<h3 class='apex-title' style='color:var(--text-primary);margin-bottom:2px;'>📅 Team Schedules</h3>", unsafe_allow_html=True)
    st.caption(f"ตารางซ้อม สคริม และแข่งขันเฉพาะทีมในเกม {g_name}")

    sf1, sf2 = st.columns(2)
    with sf1:
        s_team = st.selectbox("กรองตามทีม", ["ทุกทีม"] + [t["team_name"] for t in data["teams"]])
    with sf2:
        s_type = st.selectbox("ประเภทกิจกรรม", ["ทั้งหมด"] + EVENT_TYPES)

    if perms["schedules"]:
        with st.expander("➕ เพิ่มตารางนัดหมายใหม่ (Create Schedule)", expanded=False):
            if not data["teams"]:
                st.warning(f"กรุณาสร้างทีมในเกม {g_name} อย่างน้อย 1 ทีมก่อนเพิ่มตารางนัดหมาย")
            else:
                with st.form("add_sched_form", clear_on_submit=True):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        t_ids = [t["team_id"] for t in data["teams"]]
                        t_lbl = {t["team_id"]: t["team_name"] for t in data["teams"]}
                        sc_tid = st.selectbox("ทีม *", t_ids, format_func=lambda x: t_lbl[x])
                        sc_type = st.selectbox("ประเภทกิจกรรม *", EVENT_TYPES)
                    with c2:
                        sc_title = st.text_input("หัวข้อนัดหมาย *", placeholder="เช่น Scrim BO5 vs Bangkok Titans")
                        sc_notes = st.text_input("รายละเอียดเพิ่มเติม", placeholder="จุดเน้นในการซ้อม / ห้องแข่ง")
                    with c3:
                        sc_d = st.date_input("วันที่", value=date.today())
                        sc_t = st.time_input("เวลา", value=time(19, 0))
                    if st.form_submit_button("เพิ่มตารางนัดหมาย", type="primary"):
                        if not sc_title.strip():
                            st.error("กรุณากรอกหัวข้อนัดหมาย")
                        else:
                            dt_str = f"{sc_d.isoformat()} {sc_t.strftime('%H:%M')}"
                            ok, err = execute_write(
                                "INSERT INTO schedules (team_id, event_type, title, event_datetime, notes) VALUES (?, ?, ?, ?, ?)",
                                (sc_tid, sc_type, sc_title.strip(), dt_str, sc_notes.strip()),
                            )
                            if ok:
                                st.toast("เพิ่มตารางนัดหมายเรียบร้อย")
                                st.rerun()
                            else:
                                st.error(err)

    filtered_sched = [
        sc for sc in data["schedules"]
        if (s_team == "ทุกทีม" or sc["team_name"] == s_team)
        and (s_type == "ทั้งหมด" or sc["event_type"] == s_type)
    ]

    if not filtered_sched:
        st.info(f"ยังไม่มีตารางนัดหมายในเกม {g_name} ตามเงื่อนไขที่เลือก")
    else:
        for sc in filtered_sched:
            st.markdown(
                f"""
                <div class="es-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
                  <div>
                    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
                      {event_pill(sc['event_type'])}
                      <span style="font-size:13px;color:var(--text-secondary);font-weight:600;">{esc(sc['team_name'])}</span>
                    </div>
                    <div class="apex-title" style="font-size:16px;font-weight:700;color:var(--text-primary);">{esc(sc['title'])}</div>
                    <div style="font-size:12px;color:var(--text-muted);margin-top:3px;">📝 {esc(sc['notes'] or '—')}</div>
                  </div>
                  <div style="background:var(--score-bg);border:1px solid var(--score-border);padding:8px 14px;border-radius:10px;text-align:right;">
                    <div style="font-size:11px;color:var(--text-muted);">วัน-เวลานัดหมาย</div>
                    <div class="apex-title" style="font-size:15px;font-weight:700;color:var(--accent-cyan);">{esc(sc['event_datetime'])}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if perms["schedules"] and data["teams"]:
                with st.expander(f"✏️ แก้ไข / 🗑️ ลบ — {sc['title']}", expanded=False):
                    with st.form(f"edit_sc_{sc['schedule_id']}"):
                        t_ids = [t["team_id"] for t in data["teams"]]
                        t_lbl = {t["team_id"]: t["team_name"] for t in data["teams"]}
                        ec1, ec2, ec3 = st.columns(3)
                        with ec1:
                            e_tid = st.selectbox("ทีม", t_ids, index=t_ids.index(sc["team_id"]), format_func=lambda x: t_lbl[x])
                            e_type = st.selectbox("ประเภท", EVENT_TYPES, index=EVENT_TYPES.index(sc["event_type"]))
                        with ec2:
                            e_title = st.text_input("หัวข้อ *", value=sc["title"])
                            e_notes = st.text_input("หมายเหตุ", value=sc["notes"] or "")
                        with ec3:
                            d0, t0 = parse_datetime_parts(sc["event_datetime"])
                            e_d = st.date_input("วันที่", value=d0)
                            e_t = st.time_input("เวลา", value=t0)
                        bs, bd = st.columns([3, 1])
                        with bs:
                            s_btn = st.form_submit_button("บันทึก", type="primary", use_container_width=True)
                        with bd:
                            d_btn = st.form_submit_button("ลบ", use_container_width=True)
                        if s_btn:
                            dt_str = f"{e_d.isoformat()} {e_t.strftime('%H:%M')}"
                            ok, err = execute_write(
                                "UPDATE schedules SET team_id=?, event_type=?, title=?, event_datetime=?, notes=? WHERE schedule_id=?",
                                (e_tid, e_type, e_title.strip(), dt_str, e_notes.strip(), sc["schedule_id"]),
                            )
                            if ok:
                                st.toast("อัปเดตตารางนัดหมายเรียบร้อย")
                                st.rerun()
                            else:
                                st.error(err)
                        elif d_btn:
                            ok, err = execute_write("DELETE FROM schedules WHERE schedule_id=?", (sc["schedule_id"],))
                            if ok:
                                st.toast("ลบตารางนัดหมายเรียบร้อย")
                                st.rerun()
                            else:
                                st.error(err)


# ---------------------------------------------------------------------------
# PAGE 5: MATCHES & BRACKET VIEW (FULL CRUD + VISUAL BRACKET — Scoped)
# ---------------------------------------------------------------------------
elif page == "Matches & Bracket View":
    st.markdown("<h3 class='apex-title' style='color:var(--text-primary);margin-bottom:2px;'>⚔️ Matches & Bracket</h3>", unsafe_allow_html=True)
    st.caption(f"สายการแข่งขันและบันทึกผลการแข่งขันเฉพาะเกม {g_name}")

    tab_bracket, tab_crud = st.tabs(["🏆 Bracket View (สายการแข่งขัน)", "📝 จัดการผลการแข่งขัน (CRUD)"])

    # --- SUBTAB 1: BRACKET VIEW ---
    with tab_bracket:
        if not data["tournaments"]:
            st.info(f"ยังไม่มีรายการแข่งขันในเกม {g_name} — เพิ่มรายการแข่งขันก่อนที่เมนู Tournaments & VOD")
        else:
            tr_ids = [t["tournament_id"] for t in data["tournaments"]]
            tr_map = {t["tournament_id"]: t for t in data["tournaments"]}
            sel_tr_id = st.selectbox(
                "เลือกรายการแข่งขันเพื่อดูสายการแข่งขัน",
                tr_ids,
                format_func=lambda x: f"{tr_map[x]['name']} ({tr_map[x]['format_type'] or 'Knockout'}) — {tr_map[x]['match_count']} แมตช์",
            )
            tr_matches = [m for m in data["matches"] if m["tournament_id"] == sel_tr_id]
            tr_info = tr_map[sel_tr_id]
            st.markdown(
                f"<div style='margin-bottom:14px;'>{accent_pill(tr_info['format_type'] or 'Knockout', g_accent)} "
                f"<span style='color:var(--text-secondary);font-size:13px;margin-left:6px;'>เงินรางวัลรวม <b style='color:var(--accent-win);'>฿{money(tr_info['prize_pool'])}</b> · {esc(tr_info['rules'] or '')}</span></div>",
                unsafe_allow_html=True,
            )

            if not tr_matches:
                st.info("ยังไม่มีผลการแข่งขันในรายการนี้")
            else:
                round_order = ["Quarter-Final", "Semi-Final", "Grand Final"]
                other_rounds = [m["round_name"] for m in tr_matches if m["round_name"] not in round_order]
                display_rounds = [r for r in round_order if any(m["round_name"] == r for m in tr_matches)]
                for r in dict.fromkeys(other_rounds):
                    display_rounds.insert(0, r)

                b_cols = st.columns(len(display_rounds))
                for col, r_name in zip(b_cols, display_rounds):
                    with col:
                        r_matches = [m for m in tr_matches if m["round_name"] == r_name]
                        accent = "#fbbf24" if r_name == "Grand Final" else ("#22d3ee" if r_name == "Semi-Final" else "#818cf8")
                        st.markdown(
                            f"<div class='apex-title' style='text-align:center;font-weight:700;color:{accent};padding:8px;border-radius:10px;background:var(--round-bg);border:1px solid {accent}55;margin-bottom:12px;'>"
                            f"{'👑 ' if r_name == 'Grand Final' else ''}{esc(r_name)} ({len(r_matches)})</div>",
                            unsafe_allow_html=True,
                        )
                        for m in r_matches:
                            a_win = m["winner_team_id"] == m["team_a_id"]
                            b_win = m["winner_team_id"] == m["team_b_id"]
                            st.markdown(
                                f"""
                                <div class="bracket-card">
                                  <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--text-muted);">
                                    <span>Match #{m['match_id']}</span>
                                    <span>{esc(m['match_date'])}</span>
                                  </div>
                                  <div class="bracket-row {'bracket-winner' if a_win else ''}">
                                    <span style="font-weight:{'700' if a_win else '500'};color:{'var(--accent-win)' if a_win else 'var(--text-primary)'};">{'🏆 ' if a_win else ''}{esc(m['team_a_name'])}</span>
                                    <span style="font-family:monospace;font-weight:700;color:var(--text-primary);">{m['score_a']}</span>
                                  </div>
                                  <div class="bracket-row {'bracket-winner' if b_win else ''}">
                                    <span style="font-weight:{'700' if b_win else '500'};color:{'var(--accent-win)' if b_win else 'var(--text-primary)'};">{'🏆 ' if b_win else ''}{esc(m['team_b_name'])}</span>
                                    <span style="font-family:monospace;font-weight:700;color:var(--text-primary);">{m['score_b']}</span>
                                  </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

    # --- SUBTAB 2: MATCHES CRUD ---
    with tab_crud:
        if perms["matches"]:
            with st.expander("➕ บันทึกผลการแข่งขันใหม่ (Create Match)", expanded=False):
                if not data["tournaments"] or len(data["teams"]) < 2:
                    st.warning(f"เกม {g_name} ต้องมีรายการแข่งขันอย่างน้อย 1 รายการ และทีมอย่างน้อย 2 ทีมก่อนบันทึกผลการแข่งขัน")
                else:
                    with st.form("add_match_form", clear_on_submit=True):
                        tr_ids = [t["tournament_id"] for t in data["tournaments"]]
                        tr_lbl = {t["tournament_id"]: t["name"] for t in data["tournaments"]}
                        t_ids = [t["team_id"] for t in data["teams"]]
                        t_lbl = {t["team_id"]: t["team_name"] for t in data["teams"]}

                        mc1, mc2, mc3 = st.columns(3)
                        with mc1:
                            m_tr = st.selectbox("รายการแข่งขัน *", tr_ids, format_func=lambda x: tr_lbl[x])
                            m_round = st.selectbox("รอบการแข่งขัน *", ROUNDS)
                        with mc2:
                            m_ta = st.selectbox("ทีม A *", t_ids, index=0, format_func=lambda x: t_lbl[x])
                            m_tb = st.selectbox("ทีม B *", t_ids, index=min(1, len(t_ids) - 1), format_func=lambda x: t_lbl[x])
                        with mc3:
                            m_sa = st.number_input("สกอร์ทีม A", min_value=0, value=2, step=1)
                            m_sb = st.number_input("สกอร์ทีม B", min_value=0, value=1, step=1)

                        mc4, mc5 = st.columns(2)
                        with mc4:
                            m_date = st.date_input("วันที่แข่งขัน", value=date.today())
                        with mc5:
                            m_vod = st.text_input("ลิงก์ YouTube VOD (ถ้ามี)", placeholder="https://www.youtube.com/watch?v=...")

                        if st.form_submit_button("บันทึกผลการแข่งขัน", type="primary"):
                            if m_ta == m_tb:
                                st.error("ทีม A และ ทีม B ต้องไม่ใช่ทีมเดียวกัน")
                            else:
                                winner_id = m_ta if m_sa > m_sb else (m_tb if m_sb > m_sa else None)
                                ok, err = execute_write(
                                    "INSERT INTO matches (tournament_id, team_a_id, team_b_id, round_name, score_a, score_b, winner_team_id, match_date, vod_url) "
                                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                    (m_tr, m_ta, m_tb, m_round, int(m_sa), int(m_sb), winner_id, m_date.isoformat(), m_vod.strip()),
                                )
                                if ok:
                                    st.toast("บันทึกผลการแข่งขันสำเร็จ!")
                                    st.rerun()
                                else:
                                    st.error(err)

        if not data["matches"]:
            st.info(f"ยังไม่มีผลการแข่งขันในเกม {g_name}")
        else:
            for m in data["matches"]:
                st.markdown(
                    f"""
                    <div class="es-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
                      <div>
                        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
                          <span style="font-size:12px;color:var(--text-secondary);font-weight:600;">{esc(m['tournament_name'])}</span>
                          <span style="font-size:11px;padding:1px 8px;border-radius:6px;background:var(--score-bg);border:1px solid var(--score-border);color:var(--accent-cyan);">{esc(m['round_name'])}</span>
                          <span style="font-size:11px;color:var(--text-muted);">{esc(m['match_date'])}</span>
                        </div>
                        <div class="apex-title" style="font-size:16px;">
                          <b style="color:{'var(--accent-win)' if m['winner_team_id']==m['team_a_id'] else 'var(--text-primary)'};">{esc(m['team_a_name'])}</b>
                          <span style="margin:0 10px;background:var(--score-bg);border:1px solid var(--score-border);padding:2px 10px;border-radius:8px;font-family:monospace;color:var(--text-primary);">{m['score_a']} - {m['score_b']}</span>
                          <b style="color:{'var(--accent-win)' if m['winner_team_id']==m['team_b_id'] else 'var(--text-primary)'};">{esc(m['team_b_name'])}</b>
                        </div>
                      </div>
                      <div style="font-size:12px;color:var(--accent-win);">🏆 ผู้ชนะ: <b>{esc(m['winner_name'] or 'เสมอ')}</b></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if perms["matches"] and data["tournaments"] and len(data["teams"]) >= 2:
                    with st.expander(f"✏️ แก้ไข / 🗑️ ลบ — Match #{m['match_id']} ({m['team_a_name']} vs {m['team_b_name']})", expanded=False):
                        with st.form(f"edit_match_{m['match_id']}"):
                            tr_ids = [t["tournament_id"] for t in data["tournaments"]]
                            tr_lbl = {t["tournament_id"]: t["name"] for t in data["tournaments"]}
                            t_ids = [t["team_id"] for t in data["teams"]]
                            t_lbl = {t["team_id"]: t["team_name"] for t in data["teams"]}

                            ec1, ec2, ec3 = st.columns(3)
                            with ec1:
                                em_tr = st.selectbox("รายการแข่งขัน", tr_ids, index=tr_ids.index(m["tournament_id"]), format_func=lambda x: tr_lbl[x])
                                r_idx = ROUNDS.index(m["round_name"]) if m["round_name"] in ROUNDS else 0
                                em_round = st.selectbox("รอบการแข่งขัน", ROUNDS, index=r_idx)
                            with ec2:
                                em_ta = st.selectbox("ทีม A", t_ids, index=t_ids.index(m["team_a_id"]), format_func=lambda x: t_lbl[x])
                                em_tb = st.selectbox("ทีม B", t_ids, index=t_ids.index(m["team_b_id"]), format_func=lambda x: t_lbl[x])
                            with ec3:
                                em_sa = st.number_input("สกอร์ทีม A", min_value=0, value=int(m["score_a"]), step=1)
                                em_sb = st.number_input("สกอร์ทีม B", min_value=0, value=int(m["score_b"]), step=1)
                            ec4, ec5 = st.columns(2)
                            with ec4:
                                em_date = st.date_input("วันที่แข่ง", value=parse_date(m["match_date"]))
                            with ec5:
                                em_vod = st.text_input("YouTube VOD URL", value=m["vod_url"] or "")
                            bs, bd = st.columns([3, 1])
                            with bs:
                                s_btn = st.form_submit_button("บันทึกการแก้ไข", type="primary", use_container_width=True)
                            with bd:
                                d_btn = st.form_submit_button("ลบแมตช์", use_container_width=True)
                            if s_btn:
                                if em_ta == em_tb:
                                    st.error("ทีม A และ ทีม B ต้องไม่ใช่ทีมเดียวกัน")
                                else:
                                    winner_id = em_ta if em_sa > em_sb else (em_tb if em_sb > em_sa else None)
                                    ok, err = execute_write(
                                        "UPDATE matches SET tournament_id=?, team_a_id=?, team_b_id=?, round_name=?, score_a=?, score_b=?, winner_team_id=?, match_date=?, vod_url=? WHERE match_id=?",
                                        (em_tr, em_ta, em_tb, em_round, int(em_sa), int(em_sb), winner_id, em_date.isoformat(), em_vod.strip(), m["match_id"]),
                                    )
                                    if ok:
                                        st.toast("อัปเดตผลการแข่งขันเรียบร้อย")
                                        st.rerun()
                                    else:
                                        st.error(err)
                            elif d_btn:
                                ok, err = execute_write("DELETE FROM matches WHERE match_id=?", (m["match_id"],))
                                if ok:
                                    st.toast("ลบผลการแข่งขันเรียบร้อย")
                                    st.rerun()
                                else:
                                    st.error(err)
