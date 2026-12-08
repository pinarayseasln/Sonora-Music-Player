# Academic Notes — Music Playlist Management System

## 1. Problem definition
Music listeners need a simple way to maintain a sequence of songs and move to the next or previous track. The application supports adding, deleting, searching through, and navigating songs in a playlist.

## 2. Data structure selection
### Main structure: Doubly Linked List
Each node stores one song and two references:
- `previous`: the node before the current song
- `next`: the node after the current song

The playlist stores `head`, `tail`, `current`, and `size`. This supports forward and backward navigation. Deleting a node is O(1) once that node is already known. Finding a song by ID still requires traversal and is O(n).

### Comparison structure: Array
`ArrayPlaylist` uses Python's dynamic array (`list`) as a comparison approach. It provides direct index access, but deleting an item generally shifts later elements.

## 3. Algorithms (pseudocode)
### Append a song
```text
CREATE new node
IF playlist is empty:
    head = tail = current = new node
ELSE:
    new_node.previous = tail
    tail.next = new_node
    tail = new_node
INCREASE size
```

### Find a song
```text
node = head
WHILE node is not null:
    IF node.song_id equals target_id:
        RETURN node
    node = node.next
RETURN not found
```

### Delete a song
```text
node = FIND target song
IF node not found: RETURN
IF node.previous exists: node.previous.next = node.next
ELSE: head = node.next
IF node.next exists: node.next.previous = node.previous
ELSE: tail = node.previous
IF current is node: current = node.next OR node.previous
DECREASE size
```

### Move to next song
```text
IF current exists AND current.next exists:
    current = current.next
RETURN current song
```

### Move to previous song
```text
IF current exists AND current.previous exists:
    current = current.previous
RETURN current song
```

## 4. Time and space complexity
Let n be the number of songs.

| Operation | Doubly Linked List | Array |
|---|---:|---:|
| Append at end | O(1), tail pointer stored | O(1) amortized |
| Search by ID | O(n) | O(n) |
| Delete by known node/index | O(1) for linked node | O(n) due to shifting |
| Next / previous navigation | O(1) | O(1) with current index |
| Access arbitrary index | O(n) | O(1) |

Space:
- Doubly Linked List: O(n), with two link references per node.
- Array: O(n), with an indexed backing array.

Important fairness note: deleting by ID in this app includes the search step, so the total operation is O(n) for both structures. The O(1) linked-list deletion applies after the node has already been located.

## 5. Performance comparison plan
Run repeated tests with 100, 1,000 and 10,000 in-memory song records. Measure:
1. Append all records.
2. Search for a record near the end.
3. Delete a record after locating it.
4. Compare results using Python's `time.perf_counter()`.

Use the same input records for both implementations. Run each test several times and report the average. Timing depends on hardware and Python version, so do not invent results; record the actual measurements from the computer used for the demonstration.

## 6. Suggested demonstration
1. Add at least 5 audio tracks.
2. Play one track.
3. Click Next and Previous to demonstrate bidirectional navigation.
4. Delete a track and show the updated playlist.
5. Explain how `previous` and `next` references are updated.
6. Open the Data Structures page and explain the complexity comparison.

## 7. Limitations of this prototype
- Playlist metadata is held in memory and resets when the Flask server restarts.
- Audio files are stored locally in `uploads/`.
- Supabase integration is not included in this starter version.
- This is an educational prototype, not a production streaming service.
