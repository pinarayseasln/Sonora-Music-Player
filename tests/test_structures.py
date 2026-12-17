import unittest
from models import Song
from structures import DoublyLinkedPlaylist, ArrayPlaylist

def song(i): return Song(i, f"Song {i}", f"Artist {i}", f"{i}.mp3")

class DoublyLinkedTests(unittest.TestCase):
    def setUp(self): self.p = DoublyLinkedPlaylist()
    def test_empty_navigation(self):
        self.assertIsNone(self.p.next_song()); self.assertIsNone(self.p.previous_song())
    def test_append_links_and_traverse(self):
        for i in range(3): self.p.append(song(i))
        self.assertEqual(len(self.p),3); self.assertIsNone(self.p.head.prev); self.assertIsNone(self.p.tail.next)
        self.assertIs(self.p.head.next.prev,self.p.head); self.assertEqual([s.id for s in self.p.traverse()],[0,1,2])
    def test_navigation_wraps(self):
        for i in range(2): self.p.append(song(i))
        self.assertEqual(self.p.previous_song().id,1); self.assertEqual(self.p.next_song().id,0)
    def test_search_and_set_current(self):
        self.p.append(song(1)); self.p.append(song(2))
        self.assertEqual(self.p.search("artist 2").song.id,2); self.assertTrue(self.p.set_current(2))
    def test_remove_head_tail_middle_and_current(self):
        for i in range(4): self.p.append(song(i))
        self.p.set_current(1); self.p.remove(1); self.assertEqual(self.p.current.song.id,2)
        self.p.remove(0); self.assertEqual(self.p.head.song.id,2)
        self.p.remove(3); self.assertEqual(self.p.tail.song.id,2)
        self.p.remove(2); self.assertEqual(len(self.p),0)
        self.assertIsNone(self.p.head); self.assertIsNone(self.p.tail); self.assertIsNone(self.p.current)
    def test_single_song_navigation_and_delete(self):
        self.p.append(song(1)); self.assertEqual(self.p.next_song().id,1)
        self.assertEqual(self.p.previous_song().id,1); self.p.remove(1); self.assertIsNone(self.p.current)

class ArrayTests(unittest.TestCase):
    def test_equivalent_operations(self):
        p=ArrayPlaylist(); p.append(song(1)); p.append(song(2))
        self.assertEqual(p.search("song 2").id,2); self.assertEqual(p.remove(1).id,1)
        self.assertEqual([s.id for s in p.traverse()],[2])

if __name__ == "__main__": unittest.main()
