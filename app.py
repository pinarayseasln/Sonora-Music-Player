import os
import uuid
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename
import database
from structures import DoublyLinkedPlaylist, ArrayPlaylist

ALLOWED_AUDIO = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac"}
ALLOWED_COVERS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get("SONORA_SECRET_KEY", "local-sonora-development-key"),
                      MAX_CONTENT_LENGTH=40 * 1024 * 1024,
                      UPLOAD_FOLDER=str(database.UPLOAD_DIR), TESTING=False)
    if test_config: app.config.update(test_config)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    database.init_db()
    app.playlist = DoublyLinkedPlaylist()
    app.array_playlist = ArrayPlaylist()
    for song in database.get_all_songs():
        app.playlist.append(song); app.array_playlist.append(song)

    def song_json(song):
        return {"id":song.id,"title":song.title,"artist":song.artist,
                "audio_url":f"/uploads/{song.audio_filename}",
                "cover_url":f"/uploads/{song.cover_filename}" if song.cover_filename else None,
                "created_at":song.created_at}

    def playlist_json(pid):
        p = database.get_playlist(pid)
        if p:
            p["cover_url"] = f"/uploads/{p['cover_filename']}" if p.get("cover_filename") else None
        return p

    def selected_songs(pid):
        return database.get_playlist_songs(pid) if pid else []

    def current_playlist_id():
        pid = request.args.get("playlist_id", type=int)
        if pid is None:
            pls = database.get_playlists()
            return pls[0]["id"] if pls else None
        return pid

    @app.get("/")
    def index(): return render_template("index.html")

    @app.get("/api/library")
    def library():
        q=request.args.get("q","").strip().casefold()
        songs=database.get_all_songs()
        if q: songs=[s for s in songs if q in s.title.casefold() or q in s.artist.casefold()]
        return jsonify({"songs":[song_json(s) for s in songs],"count":len(songs)})

    @app.get("/api/songs")
    def list_songs():
        pid=current_playlist_id()
        q=request.args.get("q","").strip().casefold()
        songs=selected_songs(pid)
        if q: songs=[s for s in songs if q in s.title.casefold() or q in s.artist.casefold()]
        return jsonify({"songs":[song_json(s) for s in songs],"count":len(songs),"playlist_id":pid})

    @app.post("/api/songs")
    def create_song():
        title=request.form.get("title","").strip()
        artist=request.form.get("artist","").strip() or "Unknown Artist"
        audio=request.files.get("audio"); cover=request.files.get("cover")
        if not title or not audio or not audio.filename:
            return jsonify({"error":"Song title and an audio file are required."}),400
        audio_ext=Path(secure_filename(audio.filename)).suffix.lower()
        if audio_ext not in ALLOWED_AUDIO:
            return jsonify({"error":"Unsupported audio format. Use MP3, WAV, OGG, M4A, AAC or FLAC."}),400
        cover_ext=None
        if cover and cover.filename:
            cover_ext=Path(secure_filename(cover.filename)).suffix.lower()
            if cover_ext not in ALLOWED_COVERS: return jsonify({"error":"Unsupported cover image format."}),400
        audio_name=f"{uuid.uuid4().hex}{audio_ext}"
        cover_name=f"{uuid.uuid4().hex}{cover_ext}" if cover_ext else None
        audio_path=Path(app.config["UPLOAD_FOLDER"])/audio_name
        cover_path=Path(app.config["UPLOAD_FOLDER"])/cover_name if cover_name else None
        try:
            audio.save(audio_path)
            if cover_path: cover.save(cover_path)
            song=database.add_song(title,artist,audio_name,cover_name)
        except Exception:
            audio_path.unlink(missing_ok=True)
            if cover_path: cover_path.unlink(missing_ok=True)
            app.logger.exception("Song upload failed")
            return jsonify({"error":"Could not save the song. Please try again."}),500
        app.playlist.append(song); app.array_playlist.append(song)
        # Uploads belong to Library only. The user can add them to any playlist.
        requested_pid=request.form.get("playlist_id",type=int)
        if requested_pid: database.add_song_to_playlist(requested_pid,song.id)
        return jsonify({"song":song_json(song),"count":len(app.playlist)}),201

    @app.patch("/api/songs/<int:song_id>")
    def edit_song(song_id):
        existing = next((s for s in database.get_all_songs() if s.id == song_id), None)
        if existing is None:
            return jsonify({"error":"Song not found."}),404

        title = request.form.get("title","").strip()
        artist = request.form.get("artist","").strip() or "Unknown Artist"
        if not title:
            return jsonify({"error":"Song title is required."}),400

        audio = request.files.get("audio")
        cover = request.files.get("cover")
        remove_cover = request.form.get("remove_cover") == "true"

        audio_ext = None
        if audio and audio.filename:
            audio_ext = Path(secure_filename(audio.filename)).suffix.lower()
            if audio_ext not in ALLOWED_AUDIO:
                return jsonify({"error":"Unsupported audio format. Use MP3, WAV, OGG, M4A, AAC or FLAC."}),400

        cover_ext = None
        if cover and cover.filename:
            cover_ext = Path(secure_filename(cover.filename)).suffix.lower()
            if cover_ext not in ALLOWED_COVERS:
                return jsonify({"error":"Unsupported cover image format."}),400

        audio_name = f"{uuid.uuid4().hex}{audio_ext}" if audio_ext else None
        cover_name = f"{uuid.uuid4().hex}{cover_ext}" if cover_ext else None
        upload_dir = Path(app.config["UPLOAD_FOLDER"])
        new_paths = []
        try:
            if audio_name:
                audio_path = upload_dir / audio_name
                audio.save(audio_path)
                new_paths.append(audio_path)
            if cover_name:
                cover_path = upload_dir / cover_name
                cover.save(cover_path)
                new_paths.append(cover_path)

            updated = database.update_song(
                song_id, title, artist,
                audio_filename=audio_name,
                cover_filename=None if remove_cover else cover_name,
                update_audio=bool(audio_name),
                update_cover=bool(cover_name) or remove_cover
            )
            if updated is None:
                for path in new_paths: path.unlink(missing_ok=True)
                return jsonify({"error":"Song not found."}),404
        except Exception:
            for path in new_paths: path.unlink(missing_ok=True)
            app.logger.exception("Song edit failed")
            return jsonify({"error":"Could not update the song. Please try again."}),500

        # Both in-memory structures reference the same Song instance; update it in place.
        node = app.playlist.find_by_id(song_id)
        if node:
            node.song.title = updated.title
            node.song.artist = updated.artist
            node.song.audio_filename = updated.audio_filename
            node.song.cover_filename = updated.cover_filename
        for item in app.array_playlist.songs:
            if item.id == song_id:
                item.title = updated.title
                item.artist = updated.artist
                item.audio_filename = updated.audio_filename
                item.cover_filename = updated.cover_filename

        if audio_name and existing.audio_filename != audio_name:
            (upload_dir / existing.audio_filename).unlink(missing_ok=True)
        if (cover_name or remove_cover) and existing.cover_filename and existing.cover_filename != updated.cover_filename:
            (upload_dir / existing.cover_filename).unlink(missing_ok=True)

        return jsonify({"song":song_json(updated)})

    @app.delete("/api/songs/<int:song_id>")
    def remove_song(song_id):
        song=database.delete_song(song_id)
        if song is None: return jsonify({"error":"Song not found."}),404
        app.playlist.remove(song_id); app.array_playlist.remove(song_id)
        for filename in (song.audio_filename,song.cover_filename):
            if filename: (Path(app.config["UPLOAD_FOLDER"])/filename).unlink(missing_ok=True)
        return jsonify({"deleted":song_id})

    @app.get("/api/playlists")
    def list_playlists():
        items = database.get_playlists()
        for p in items:
            p["cover_url"] = f"/uploads/{p['cover_filename']}" if p.get("cover_filename") else None
        return jsonify({"playlists":items})

    @app.post("/api/playlists")
    def add_playlist():
        data=request.get_json(silent=True) or {}
        try: p=database.create_playlist(str(data.get("name","")))
        except Exception as exc: return jsonify({"error":str(exc) if isinstance(exc,ValueError) else "Playlist name already exists."}),400
        return jsonify({"playlist":p}),201

    @app.patch("/api/playlists/<int:playlist_id>")
    def edit_playlist(playlist_id):
        data=request.get_json(silent=True) or {}
        try: p=database.rename_playlist(playlist_id,str(data.get("name","")))
        except Exception: return jsonify({"error":"A playlist with this name may already exist."}),400
        return (jsonify({"playlist":p}),200) if p else (jsonify({"error":"Playlist not found."}),404)

    @app.delete("/api/playlists/<int:playlist_id>")
    def remove_playlist(playlist_id):
        old = database.get_playlist(playlist_id)
        try: deleted=database.delete_playlist(playlist_id)
        except ValueError as exc: return jsonify({"error":str(exc)}),400
        if deleted and old and old.get("cover_filename"):
            (Path(app.config["UPLOAD_FOLDER"]) / old["cover_filename"]).unlink(missing_ok=True)
        return (jsonify({"deleted":playlist_id}),200) if deleted else (jsonify({"error":"Playlist not found."}),404)

    @app.post("/api/playlists/<int:playlist_id>/cover")
    def upload_playlist_cover(playlist_id):
        existing = database.get_playlist(playlist_id)
        if not existing:
            return jsonify({"error":"Playlist not found."}),404
        cover = request.files.get("cover")
        if not cover or not cover.filename:
            return jsonify({"error":"Choose an image first."}),400
        ext = Path(secure_filename(cover.filename)).suffix.lower()
        if ext not in ALLOWED_COVERS:
            return jsonify({"error":"Use PNG, JPG, WEBP or GIF."}),400
        filename = f"playlist_{uuid.uuid4().hex}{ext}"
        target = Path(app.config["UPLOAD_FOLDER"]) / filename
        try:
            cover.save(target)
            updated = database.set_playlist_cover(playlist_id, filename)
        except Exception:
            target.unlink(missing_ok=True)
            app.logger.exception("Playlist cover upload failed")
            return jsonify({"error":"Could not save playlist cover."}),500
        old_name = existing.get("cover_filename")
        if old_name and old_name != filename:
            (Path(app.config["UPLOAD_FOLDER"]) / old_name).unlink(missing_ok=True)
        updated["cover_url"] = f"/uploads/{filename}"
        return jsonify({"playlist":updated})

    @app.get("/api/playlists/<int:playlist_id>/songs")
    def playlist_songs(playlist_id):
        if not playlist_json(playlist_id): return jsonify({"error":"Playlist not found."}),404
        return jsonify({"songs":[song_json(s) for s in selected_songs(playlist_id)]})

    @app.post("/api/playlists/<int:playlist_id>/songs/<int:song_id>")
    def playlist_add_song(playlist_id,song_id):
        if not database.add_song_to_playlist(playlist_id,song_id): return jsonify({"error":"Playlist or song not found."}),404
        return jsonify({"added":song_id})

    @app.delete("/api/playlists/<int:playlist_id>/songs/<int:song_id>")
    def playlist_remove_song(playlist_id,song_id):
        if not database.remove_song_from_playlist(playlist_id,song_id): return jsonify({"error":"Song is not in this playlist."}),404
        return jsonify({"removed":song_id})

    def move_song(direction):
        pid=request.args.get("playlist_id",type=int) or (request.get_json(silent=True) or {}).get("playlist_id")
        if pid is None:
            pls=database.get_playlists(); pid=pls[0]["id"] if pls else None
        songs=selected_songs(pid)
        if not songs: return jsonify({"song":None,"message":"Playlist is empty."})
        data=request.get_json(silent=True) or {}
        current_id=data.get("song_id")
        ids=[s.id for s in songs]
        try: index=ids.index(current_id)
        except ValueError: index=-1 if direction=="next" else 0
        index=(index+1)%len(ids) if direction=="next" else (index-1)%len(ids)
        return jsonify({"song":song_json(songs[index])})

    @app.post("/api/player/current")
    def set_current():
        data=request.get_json(silent=True) or {}; sid=data.get("song_id")
        song=next((s for s in app.playlist.to_collection() if s.id==sid),None)
        if song is None: return jsonify({"error":"Song not found."}),404
        app.playlist.set_current(sid)
        return jsonify({"song":song_json(song)})

    @app.post("/api/player/next")
    def next_song(): return move_song("next")

    @app.post("/api/player/previous")
    def previous_song(): return move_song("previous")

    @app.get("/uploads/<path:filename>")
    def uploaded_file(filename): return send_from_directory(app.config["UPLOAD_FOLDER"],filename)

    @app.get("/api/health")
    def health():
        return jsonify({"status":"ok","linked_list_count":len(app.playlist),
                        "array_count":len(app.array_playlist),
                        "synchronized":len(app.playlist)==len(app.array_playlist),
                        "playlist_count":len(database.get_playlists())})
    return app

app=create_app()
if __name__=="__main__": app.run(debug=True)
