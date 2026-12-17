# SONORA — Music Playlist Management System

SONORA is a local music library and playlist manager built with Python, Flask, SQLite, HTML, CSS and vanilla JavaScript.

## Features

- **Library:** all uploaded audio tracks are stored once in SQLite and the local `uploads/` folder.
- **Multiple playlists:** create, rename and delete playlists; the last remaining playlist is protected.
- **Playlist membership:** add a Library track to any playlist or remove it from one playlist without deleting the original track.
- **Safe deletion:** deleting a track from Library removes it from every playlist and deletes its uploaded audio/cover files after confirmation in the UI.
- **Music player:** play/pause, next/previous, progress seeking, volume, shuffle, repeat-one and repeat-all.
- **Search:** search the current Library or selected playlist by title and artist.
- **Persistence:** playlists and membership survive application restarts. Existing single-playlist databases are migrated automatically.
- **Academic structures:** the app keeps the self-implemented Doubly Linked List and Python-list reference implementation synchronized with the complete Library.
- **Validation:** supported audio and cover extensions are checked before upload.

## Run locally

Open a terminal in the folder containing `app.py`.

```bash
py -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

On Windows PowerShell, activate with:

```powershell
.venv\\Scripts\\Activate.ps1
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Benchmark

```bash
python benchmark.py
```

Benchmark output is saved under `benchmarks/`.

## Project structure

- `app.py` — Flask routes and application setup
- `database.py` — SQLite schema, migration and persistence operations
- `models.py` — Song model
- `structures.py` — Doubly Linked List and ArrayPlaylist
- `templates/index.html` — application layout
- `static/style.css` — styling and responsive layout
- `static/app.js` — Library, playlist and player interactions
- `uploads/` — locally stored audio and cover files
- `tests/` — automated tests
- `reports/complexity_analysis.md` — Big-O analysis
- `benchmarks/` — benchmark CSV and graph

## Data safety notes

The SQLite database and uploaded media are local project data. Back up `sonora.db` and `uploads/` together before moving or replacing the project folder.

## Playlist cover photos
Each playlist can have its own cover image. Open a playlist and use **Add cover photo** (or **Change cover photo**) in its header. The image is stored in the local uploads folder and its filename is saved in SQLite, so it remains after restarting the application. Existing databases are migrated automatically by adding the `cover_filename` column when needed.

The Library banner is intentionally compact and appears only in the Library view. Playlist views use their own cover header instead.
