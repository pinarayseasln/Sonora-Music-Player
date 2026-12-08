"""Self-implemented data structures for the Music Playlist project."""
from dataclasses import dataclass
from uuid import uuid4

@dataclass
class Song:
    title: str
    artist: str
    filename: str = ""
    cover_filename: str = ""
    song_id: str = ""

    def __post_init__(self):
        if not self.song_id:
            self.song_id = uuid4().hex[:10]

class Node:
    def __init__(self, song):
        self.song = song
        self.previous = None
        self.next = None

class DoublyLinkedPlaylist:
    """Main playlist: each node points to both previous and next songs."""
    def __init__(self):
        self.head = None
        self.tail = None
        self.current = None
        self.size = 0

    def __len__(self):
        return self.size

    def append(self, title, artist, filename="", cover_filename=""):
        song = Song(title, artist, filename, cover_filename)
        node = Node(song)
        if self.head is None:
            self.head = self.tail = self.current = node
        else:
            node.previous = self.tail
            self.tail.next = node
            self.tail = node
        self.size += 1
        return song

    def to_list(self):
        result, node = [], self.head
        while node:
            result.append(node.song)
            node = node.next
        return result

    def find_node(self, song_id):
        node = self.head
        while node:
            if node.song.song_id == song_id:
                return node
            node = node.next
        return None

    def remove(self, song_id):
        node = self.find_node(song_id)
        if node is None:
            return None
        if node.previous:
            node.previous.next = node.next
        else:
            self.head = node.next
        if node.next:
            node.next.previous = node.previous
        else:
            self.tail = node.previous

        if self.current is node:
            self.current = node.next or node.previous
        self.size -= 1
        return node.song

    def set_current(self, song_id):
        node = self.find_node(song_id)
        if node is None:
            return False
        self.current = node
        return True

    def next_song(self):
        if self.current and self.current.next:
            self.current = self.current.next
        return self.current.song if self.current else None

    def previous_song(self):
        if self.current and self.current.previous:
            self.current = self.current.previous
        return self.current.song if self.current else None

    def index_of(self, song_id):
        node, index = self.head, 0
        while node:
            if node.song.song_id == song_id:
                return index
            node, index = node.next, index + 1
        return -1

class ArrayPlaylist:
    """Simple array/list reference implementation for performance comparison."""
    def __init__(self):
        self.songs = []

    def append(self, song):
        self.songs.append(song)

    def remove(self, song_id):
        for index, song in enumerate(self.songs):
            if song.song_id == song_id:
                return self.songs.pop(index)
        return None

    def find(self, song_id):
        for song in self.songs:
            if song.song_id == song_id:
                return song
        return None
