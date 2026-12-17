"""Self-implemented doubly linked playlist and list-based reference implementation."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Iterator
from models import Song

@dataclass
class Node:
    song: Song
    prev: Optional["Node"] = None
    next: Optional["Node"] = None

class DoublyLinkedPlaylist:
    def __init__(self):
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None
        self.current: Optional[Node] = None
        self.size = 0

    def append(self, song: Song) -> Node:
        node = Node(song)
        if self.tail is None:
            self.head = self.tail = self.current = node
        else:
            node.prev = self.tail
            self.tail.next = node
            self.tail = node
        self.size += 1
        return node

    def search(self, query: str) -> Optional[Node]:
        q = query.casefold()
        node = self.head
        while node:
            if q in node.song.title.casefold() or q in node.song.artist.casefold():
                return node
            node = node.next
        return None

    def find_by_id(self, song_id: int) -> Optional[Node]:
        node = self.head
        while node:
            if node.song.id == song_id:
                return node
            node = node.next
        return None

    def remove(self, song_id: int) -> Optional[Song]:
        node = self.find_by_id(song_id)
        if node is None:
            return None
        successor = node.next or node.prev
        if node.prev:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next:
            node.next.prev = node.prev
        else:
            self.tail = node.prev
        if self.current is node:
            self.current = successor
        self.size -= 1
        if self.size == 0:
            self.head = self.tail = self.current = None
        elif self.current is None:
            self.current = self.head
        node.prev = node.next = None
        return node.song

    def set_current(self, song_id: int) -> bool:
        node = self.find_by_id(song_id)
        if node is None:
            return False
        self.current = node
        return True

    def next_song(self) -> Optional[Song]:
        if self.current is None:
            return None
        self.current = self.current.next or self.head
        return self.current.song

    def previous_song(self) -> Optional[Song]:
        if self.current is None:
            return None
        self.current = self.current.prev or self.tail
        return self.current.song

    def traverse(self) -> Iterator[Song]:
        node = self.head
        while node:
            yield node.song
            node = node.next

    def to_collection(self) -> list[Song]:
        return list(self.traverse())

    def __len__(self):
        return self.size

class ArrayPlaylist:
    """Reference implementation backed by Python's built-in list."""
    def __init__(self):
        self.songs: list[Song] = []
    def append(self, song: Song):
        self.songs.append(song)
    def search(self, query: str) -> Optional[Song]:
        q = query.casefold()
        return next((s for s in self.songs if q in s.title.casefold() or q in s.artist.casefold()), None)
    def remove(self, song_id: int) -> Optional[Song]:
        for i, song in enumerate(self.songs):
            if song.id == song_id:
                return self.songs.pop(i)
        return None
    def traverse(self):
        return iter(self.songs)
    def to_collection(self):
        return self.songs.copy()
    def __len__(self):
        return len(self.songs)
