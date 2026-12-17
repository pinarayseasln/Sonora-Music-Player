import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from models import Song

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("SONORA_DB_PATH", BASE_DIR / "sonora.db"))
UPLOAD_DIR = Path(os.environ.get("SONORA_UPLOAD_DIR", BASE_DIR / "uploads"))

@contextmanager
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db():
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, artist TEXT NOT NULL,
            audio_filename TEXT NOT NULL, cover_filename TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS playlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS playlist_songs (
            playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
            song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
            position INTEGER NOT NULL DEFAULT 0,
            added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (playlist_id, song_id))""")
        # Safe schema migration for existing user databases.
        columns = {row[1] for row in conn.execute("PRAGMA table_info(playlists)").fetchall()}
        if "cover_filename" not in columns:
            conn.execute("ALTER TABLE playlists ADD COLUMN cover_filename TEXT")
        # Do not create a starter playlist. Library songs remain independent until
        # the user explicitly creates a playlist and adds tracks to it.
        # Remove the previous automatically-created starter playlist on upgrade;
        # cascading deletes only its membership rows, never the Library songs.
        conn.execute("DELETE FROM playlists WHERE name = 'My Playlist' COLLATE NOCASE")

def row_to_song(row):
    return Song(row["id"], row["title"], row["artist"], row["audio_filename"],
                row["cover_filename"], row["created_at"])

def get_all_songs():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM songs ORDER BY id ASC").fetchall()
    return [row_to_song(r) for r in rows]

def add_song(title, artist, audio_filename, cover_filename=None):
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO songs(title,artist,audio_filename,cover_filename) VALUES(?,?,?,?)",
                           (title, artist, audio_filename, cover_filename))
        row = conn.execute("SELECT * FROM songs WHERE id=?", (cur.lastrowid,)).fetchone()
    return row_to_song(row)

def delete_song(song_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM songs WHERE id=?", (song_id,)).fetchone()
        if row is None: return None
        conn.execute("DELETE FROM songs WHERE id=?", (song_id,))
    return row_to_song(row)

def update_song(song_id, title, artist, audio_filename=None, cover_filename=None, update_audio=False, update_cover=False):
    """Update song metadata and optional media while preserving its ID and playlist memberships."""
    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM songs WHERE id=?", (song_id,)).fetchone()
        if existing is None:
            return None
        new_audio = audio_filename if update_audio else existing["audio_filename"]
        new_cover = cover_filename if update_cover else existing["cover_filename"]
        conn.execute(
            "UPDATE songs SET title=?, artist=?, audio_filename=?, cover_filename=? WHERE id=?",
            (title, artist, new_audio, new_cover, song_id)
        )
        updated = conn.execute("SELECT * FROM songs WHERE id=?", (song_id,)).fetchone()
    return row_to_song(updated)

def get_playlists():
    with get_connection() as conn:
        rows = conn.execute("""SELECT p.id,p.name,p.created_at,p.cover_filename,COUNT(ps.song_id) AS song_count
            FROM playlists p LEFT JOIN playlist_songs ps ON ps.playlist_id=p.id
            GROUP BY p.id ORDER BY p.id""").fetchall()
    return [dict(r) for r in rows]

def create_playlist(name):
    name = name.strip()
    if not name: raise ValueError("Playlist name is required.")
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO playlists(name) VALUES (?)", (name,))
        row = conn.execute("SELECT id,name,created_at,cover_filename FROM playlists WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)

def rename_playlist(playlist_id, name):
    name = name.strip()
    if not name: raise ValueError("Playlist name is required.")
    with get_connection() as conn:
        cur = conn.execute("UPDATE playlists SET name=? WHERE id=?", (name, playlist_id))
        if not cur.rowcount: return None
        row = conn.execute("SELECT id,name,created_at,cover_filename FROM playlists WHERE id=?", (playlist_id,)).fetchone()
    return dict(row)

def delete_playlist(playlist_id):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM playlists WHERE id=?", (playlist_id,))
        return cur.rowcount > 0

def get_playlist_songs(playlist_id):
    with get_connection() as conn:
        rows = conn.execute("""SELECT s.* FROM songs s JOIN playlist_songs ps ON ps.song_id=s.id
            WHERE ps.playlist_id=? ORDER BY ps.position, ps.added_at, s.id""", (playlist_id,)).fetchall()
    return [row_to_song(r) for r in rows]

def add_song_to_playlist(playlist_id, song_id):
    with get_connection() as conn:
        if not conn.execute("SELECT 1 FROM playlists WHERE id=?", (playlist_id,)).fetchone(): return False
        if not conn.execute("SELECT 1 FROM songs WHERE id=?", (song_id,)).fetchone(): return False
        pos = conn.execute("SELECT COALESCE(MAX(position),-1)+1 FROM playlist_songs WHERE playlist_id=?", (playlist_id,)).fetchone()[0]
        conn.execute("INSERT OR IGNORE INTO playlist_songs(playlist_id,song_id,position) VALUES(?,?,?)",
                     (playlist_id, song_id, pos))
        return True

def remove_song_from_playlist(playlist_id, song_id):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM playlist_songs WHERE playlist_id=? AND song_id=?", (playlist_id,song_id))
        return cur.rowcount > 0


def get_playlist(playlist_id):
    with get_connection() as conn:
        row = conn.execute("SELECT id,name,created_at,cover_filename FROM playlists WHERE id=?", (playlist_id,)).fetchone()
    return dict(row) if row else None


def set_playlist_cover(playlist_id, filename):
    with get_connection() as conn:
        cur = conn.execute("UPDATE playlists SET cover_filename=? WHERE id=?", (filename, playlist_id))
        if not cur.rowcount:
            return None
        row = conn.execute("SELECT id,name,created_at,cover_filename FROM playlists WHERE id=?", (playlist_id,)).fetchone()
    return dict(row)
