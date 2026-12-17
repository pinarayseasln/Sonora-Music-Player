# SONORA — Data Structure & Complexity Analysis

## 1. Implemented data structures

SONORA maintains two synchronized in-memory representations of the persistent song collection.

- **DoublyLinkedPlaylist** is implemented manually with `Node` objects. Each node stores a `Song`, a `prev` pointer, and a `next` pointer. The playlist tracks `head`, `tail`, `current`, and `size`.
- **ArrayPlaylist** is the reference implementation backed by Python's built-in list. It implements append, search, remove, traversal, and collection retrieval.

The Flask application loads SQLite song records into both structures at startup. Adding or deleting a song updates SQLite and both in-memory structures.

## 2. Algorithms

- **Append (linked list):** Create a node, connect it after `tail`, update `tail`, and increment `size`. The empty-list case initializes `head`, `tail`, and `current`.
- **Search:** Scan songs in order and compare the case-folded query against title and artist.
- **Remove (linked list):** Find the node by ID, reconnect its neighbors, update `head` or `tail` when needed, update `current` if the removed node was current, decrement `size`, and detach the removed node.
- **Next / Previous:** Follow one pointer and wrap to `head` or `tail` at the boundary.
- **Traversal:** Start at `head` and follow `next` until the end.
- **Array remove:** Find the matching ID and remove that list element; subsequent elements may need to shift.

## 3. Big-O complexity comparison

Let *n* be the number of songs.

| Operation | Doubly Linked List | Python List | Explanation |
|---|---:|---:|---|
| Append | O(1) | O(1) amortized | Linked list has a tail pointer; Python list append is amortized constant time. |
| Search by title/artist | O(n) | O(n) | Both implementations scan sequentially. |
| Remove by ID | O(n) | O(n) | Locating the song is linear; linked-list unlinking is O(1), while list removal may shift elements. |
| Traverse all songs | O(n) | O(n) | Every song is visited once. |
| Next / Previous | O(1) | Not implemented in ArrayPlaylist | The linked list follows adjacent node pointers. |
| Set current by ID | O(n) | Not implemented in ArrayPlaylist | The linked list first locates the target node. |
| Retrieve collection | O(n) | O(n) | Both produce a collection of song references. |

**Important distinction:** The linked list does not make ID-based deletion O(1) in this implementation. Finding the node is still O(n). Only unlinking an already located node is O(1).

## 4. Benchmark methodology

Run `python benchmark.py` from the project root. The script uses synthetic `Song` objects, so it does not need audio files.

The benchmark tests collection sizes of **1,000, 5,000, and 10,000 songs** and measures:

- Append of the full collection.
- A repeatable sample of title searches (approximately 100 targets).
- Removal of the same sampled IDs from a freshly built structure.
- Full traversal of the collection.

Each measured operation is run **five times**. The median elapsed time from `time.perf_counter()` is recorded. Median values reduce the influence of a single unusually slow or fast run.

Outputs:

- `benchmarks/results.csv` — raw median timings in seconds, including repeat and sample-count metadata.
- `benchmarks/performance_graph.png` — four-panel graph comparing the two implementations.

Search and removal are sampled workloads rather than searches/removals of every item. The sample size is approximately 100 for each collection size. Append and traversal process the full collection.

## 5. Interpreting results

The Python list may be faster in practice for scans because it is implemented in optimized native code and stores references contiguously. The linked list has additional node and pointer overhead. However, the linked list provides direct next/previous navigation and constant-time unlinking once a node is found.

Benchmark timings depend on the CPU, Python version, operating system, and background system load. They should be interpreted as measurements from the machine on which the script is run, not as universal performance guarantees. For a presentation, use the CSV and graph generated on the same computer and environment.
