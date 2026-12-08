# SONORA — Music Playlist Management System

A small Flask music-player project for a Data Structures course. The main playlist is implemented manually as a **Doubly Linked List** in `structures.py`. A separate Array-based implementation is included for comparison.

## 1. Requirements
- Python 3.10 or newer
- VS Code (recommended)
- A browser

## 2. Run in VS Code

Open this folder in VS Code, then open the integrated terminal.

### Windows
```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

If `py` does not work, use `python` instead.

Open the address shown in the terminal (usually http://127.0.0.1:5000).

## 3. Use the app
1. Click **Add a song**.
2. Enter the song title and artist.
3. Select an audio file you have permission to use (MP3, WAV, OGG or M4A).
4. Click the song title to play it.
5. Use the previous / play-pause / next controls.
6. Use the × button to remove a song.
7. Visit **How it works** to view the playlist implementation and comparison.

Uploaded audio is stored locally in the `uploads` folder. The playlist is kept in memory while the Flask app is running; uploaded tracks and playlist metadata are not a permanent database yet. Restarting the server clears the playlist entries, so add the tracks again after restarting.

## 4. Project structure
```text
Music_Playlist_Management/
├── app.py
├── structures.py
├── requirements.txt
├── README.md
├── ACADEMIC_NOTES.md
├── templates/
│   ├── index.html
│   └── comparison.html
├── static/
│   ├── style.css
│   └── app.js
└── uploads/              # created automatically for audio uploads
```

## 5. Important for the assignment
- `DoublyLinkedPlaylist` and `Node` are implemented manually.
- The main playlist uses the doubly linked list, not Python's built-in list.
- `ArrayPlaylist` is a separate baseline implementation for comparison.
- See `ACADEMIC_NOTES.md` for algorithms, pseudocode, complexity and suggested tests.

## 6. Supabase
Supabase is not connected in this first version. This keeps the two-day prototype easy to run. The app currently accepts local audio uploads. Supabase Storage can be added later as an audio-file source without changing the linked-list logic.
