from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename
from structures import DoublyLinkedPlaylist, ArrayPlaylist
import uuid

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_EXTENSIONS = {"mp3", "wav", "ogg", "m4a"}
IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024

# The main playlist is our own Doubly Linked List implementation.
playlist = DoublyLinkedPlaylist()
array_reference = ArrayPlaylist()  # Used only for the academic comparison page.

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def song_dict(song, index):
    return {
        "id": song.song_id, "title": song.title, "artist": song.artist,
        "filename": song.filename, "cover_filename": song.cover_filename,
        "cover_url": f"/covers/{song.cover_filename}" if song.cover_filename else None,
        "index": index
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/songs", methods=["GET"])
def get_songs():
    return jsonify({"songs": [song_dict(song, i) for i, song in enumerate(playlist.to_list())],
                    "current_id": playlist.current.song_id if playlist.current else None})

@app.route("/api/songs", methods=["POST"])
def add_song():
    title = request.form.get("title", "").strip()
    artist = request.form.get("artist", "").strip() or "Unknown Artist"
    audio = request.files.get("audio")
    if not title:
        return jsonify({"error": "Please enter a song title."}), 400
    if not audio or not audio.filename:
        return jsonify({"error": "Please choose an audio file."}), 400
    if not allowed_file(audio.filename):
        return jsonify({"error": "Supported formats: MP3, WAV, OGG, M4A."}), 400

    safe_name = secure_filename(audio.filename)
    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    audio.save(UPLOAD_DIR / stored_name)
    cover = request.files.get("cover")
    cover_name = ""
    if cover and cover.filename:
        if "." not in cover.filename or cover.filename.rsplit(".", 1)[1].lower() not in IMAGE_EXTENSIONS:
            (UPLOAD_DIR / stored_name).unlink(missing_ok=True)
            return jsonify({"error": "Cover must be PNG, JPG, JPEG or WEBP."}), 400
        cover_safe = secure_filename(cover.filename)
        cover_name = f"{uuid.uuid4().hex}_{cover_safe}"
        cover.save(UPLOAD_DIR / cover_name)

    song = playlist.append(title, artist, stored_name, cover_name)
    array_reference.append(song)
    return jsonify({"message": "Song added.", "song": song_dict(song, len(playlist) - 1)}), 201

@app.route("/api/songs/<song_id>", methods=["DELETE"])
def delete_song(song_id):
    removed = playlist.remove(song_id)
    if not removed:
        return jsonify({"error": "Song not found."}), 404
    for stored_file in (removed.filename, removed.cover_filename):
        if stored_file:
            try:
                (UPLOAD_DIR / stored_file).unlink(missing_ok=True)
            except OSError:
                pass
    array_reference.remove(song_id)
    return jsonify({"message": "Song deleted."})

@app.route("/api/songs/<song_id>/play", methods=["POST"])
def set_current(song_id):
    if not playlist.set_current(song_id):
        return jsonify({"error": "Song not found."}), 404
    return jsonify({"current_id": playlist.current.song_id})

@app.route("/api/next", methods=["POST"])
def next_song():
    song = playlist.next_song()
    return jsonify({"song": song_dict(song, playlist.index_of(song.song_id)) if song else None})

@app.route("/api/previous", methods=["POST"])
def previous_song():
    song = playlist.previous_song()
    return jsonify({"song": song_dict(song, playlist.index_of(song.song_id)) if song else None})

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)

@app.route("/covers/<path:filename>")
def cover_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)


if __name__ == "__main__":
    app.run(debug=True)
