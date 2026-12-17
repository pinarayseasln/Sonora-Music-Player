import os, tempfile, unittest
from pathlib import Path

class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        os.environ["SONORA_DB_PATH"]=str(Path(self.tmp.name)/"test.db")
        import database
        database.DB_PATH=Path(os.environ["SONORA_DB_PATH"])
        database.init_db(); self.db=database
    def tearDown(self): self.tmp.cleanup()
    def test_insert_and_persistence(self):
        s=self.db.add_song("Test","Artist","x.mp3")
        self.assertEqual(self.db.get_all_songs()[0].id,s.id)
        self.assertEqual(self.db.get_all_songs()[0].title,"Test")
    def test_delete(self):
        s=self.db.add_song("Test","Artist","x.mp3")
        self.assertEqual(self.db.delete_song(s.id).id,s.id)
        self.assertEqual(self.db.get_all_songs(),[])

    def test_connection_is_closed_after_context(self):
        with self.db.get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
        with self.assertRaises(Exception):
            conn.execute("SELECT 1")

if __name__ == "__main__": unittest.main()
