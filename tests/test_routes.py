import io, os, tempfile, unittest
from pathlib import Path
import database
from app import create_app

class RouteTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        database.DB_PATH=Path(self.tmp.name)/"routes.db"
        database.UPLOAD_DIR=Path(self.tmp.name)/"uploads"
        self.app=create_app({"TESTING":True,"UPLOAD_FOLDER":str(database.UPLOAD_DIR)})
        self.client=self.app.test_client()
    def tearDown(self): self.tmp.cleanup()
    def test_health_and_empty_player(self):
        self.assertTrue(self.client.get("/api/health").json["synchronized"])
        self.assertIsNone(self.client.post("/api/player/next").json["song"])
    def test_upload_search_navigation_delete(self):
        r=self.client.post("/api/songs",data={"title":"Blue Hour","artist":"Artist","audio":(io.BytesIO(b"fake-audio"),"blue.mp3")},content_type="multipart/form-data")
        self.assertEqual(r.status_code,201); sid=r.json["song"]["id"]
        self.assertEqual(self.client.get("/api/songs?q=blue").json["count"],1)
        self.assertEqual(self.client.post("/api/player/current",json={"song_id":sid}).status_code,200)
        self.assertEqual(self.client.post("/api/player/next").json["song"]["id"],sid)
        self.assertEqual(self.client.delete(f"/api/songs/{sid}").status_code,200)
        self.assertEqual(self.client.get("/api/health").json["linked_list_count"],0)
    def test_invalid_upload_rejected(self):
        r=self.client.post("/api/songs",data={"title":"X","artist":"Y","audio":(io.BytesIO(b"x"),"bad.exe")},content_type="multipart/form-data")
        self.assertEqual(r.status_code,400)
    def test_cover_validation(self):
        r=self.client.post("/api/songs",data={"title":"X","artist":"Y","audio":(io.BytesIO(b"x"),"ok.mp3"),"cover":(io.BytesIO(b"x"),"bad.exe")},content_type="multipart/form-data")
        self.assertEqual(r.status_code,400)


    def test_song_is_loaded_after_app_restart(self):
        response = self.client.post(
            "/api/songs",
            data={
                "title": "Persistent Track",
                "artist": "SONORA Artist",
                "audio": (io.BytesIO(b"fake-audio"), "persistent.mp3"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 201)
        song_id = response.json["song"]["id"]

        # Recreate the Flask app against the same SQLite file and upload folder.
        restarted_app = create_app({
            "TESTING": True,
            "UPLOAD_FOLDER": str(database.UPLOAD_DIR),
        })
        restarted_client = restarted_app.test_client()
        songs = restarted_client.get("/api/songs").json["songs"]

        self.assertEqual(len(songs), 1)
        self.assertEqual(songs[0]["id"], song_id)
        self.assertEqual(songs[0]["title"], "Persistent Track")
        self.assertEqual(len(restarted_app.playlist), 1)
        self.assertEqual(len(restarted_app.array_playlist), 1)
        self.assertTrue(restarted_client.get("/api/health").json["synchronized"])


    def test_playlist_create_add_remove_and_library_separation(self):
        song_response = self.client.post(
            "/api/songs",
            data={"title":"Library Track","artist":"Artist",
                  "audio":(io.BytesIO(b"audio"),"track.mp3")},
            content_type="multipart/form-data",
        )
        self.assertEqual(song_response.status_code, 201)
        song_id = song_response.json["song"]["id"]
        playlists = self.client.get("/api/playlists").json["playlists"]
        self.assertEqual(len(playlists), 0)

        created = self.client.post("/api/playlists", json={"name":"Late Night"})
        self.assertEqual(created.status_code, 201)
        playlist_id = created.json["playlist"]["id"]
        self.assertEqual(self.client.post(
            f"/api/playlists/{playlist_id}/songs/{song_id}"
        ).status_code, 200)
        self.assertEqual(len(self.client.get(
            f"/api/playlists/{playlist_id}/songs"
        ).json["songs"]), 1)
        self.assertEqual(self.client.delete(
            f"/api/playlists/{playlist_id}/songs/{song_id}"
        ).status_code, 200)
        self.assertEqual(len(self.client.get("/api/library").json["songs"]), 1)
        self.assertEqual(self.client.delete(f"/api/songs/{song_id}").status_code, 200)
        self.assertEqual(len(self.client.get("/api/library").json["songs"]), 0)

    def test_can_delete_last_playlist(self):
        created = self.client.post("/api/playlists", json={"name":"Temporary"})
        playlist_id = created.json["playlist"]["id"]
        response = self.client.delete(f"/api/playlists/{playlist_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.client.get("/api/playlists").json["playlists"]), 0)

    def test_duplicate_playlist_name_rejected(self):
        response = self.client.post("/api/playlists", json={"name":"my playlist"})
        self.assertEqual(response.status_code, 400)


    def test_playlist_rename_persists(self):
        playlist_id = self.client.get("/api/playlists").json["playlists"][0]["id"]
        response = self.client.patch(f"/api/playlists/{playlist_id}", json={"name":"Focus Mix"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/playlists").json["playlists"][0]["name"], "Focus Mix")

    def test_no_default_playlist_is_created(self):
        self.assertEqual(self.client.get("/api/playlists").json["playlists"], [])

    def test_playlist_cover_upload_and_persistence(self):
        created = self.client.post("/api/playlists", json={"name":"Cover Test"})
        playlist_id = created.json["playlist"]["id"]
        response = self.client.post(
            f"/api/playlists/{playlist_id}/cover",
            data={"cover":(io.BytesIO(b"image-bytes"),"cover.jpg")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["playlist"]["cover_url"].endswith(response.json["playlist"]["cover_filename"]))
        listed = self.client.get("/api/playlists").json["playlists"][0]
        self.assertEqual(listed["cover_filename"], response.json["playlist"]["cover_filename"])

if __name__ == "__main__": unittest.main()
