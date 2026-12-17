"""Repeatable micro-benchmark for SONORA playlist data structures.

Each operation is measured REPEATS times and the median is written to CSV.
All Song instances are synthetic; no audio files are required.
"""
import csv
import statistics
import time
from pathlib import Path

from models import Song
from structures import DoublyLinkedPlaylist, ArrayPlaylist

SIZES = (1000, 5000, 10000)
REPEATS = 5
SAMPLES_PER_SEARCH_REMOVE = 100
OUT = Path(__file__).resolve().parent / "benchmarks"
OUT.mkdir(exist_ok=True)


def measure_median(operation, repeats=REPEATS):
    """Return median elapsed seconds across independent operation runs."""
    measurements = []
    for _ in range(repeats):
        start = time.perf_counter()
        operation()
        measurements.append(time.perf_counter() - start)
    return statistics.median(measurements)


def build_structure(structure_class, songs):
    structure = structure_class()
    for song in songs:
        structure.append(song)
    return structure


def run_benchmarks():
    rows = []
    for size in SIZES:
        songs = [
            Song(i, f"Track {i}", f"Artist {i % 100}", f"{i}.mp3")
            for i in range(size)
        ]
        sample_step = max(1, size // SAMPLES_PER_SEARCH_REMOVE)
        search_terms = [f"Track {i}" for i in range(0, size, sample_step)]
        remove_ids = list(range(0, size, sample_step))

        for implementation, structure_class in (
            ("Doubly Linked List", DoublyLinkedPlaylist),
            ("Python List", ArrayPlaylist),
        ):
            append_seconds = measure_median(
                lambda: build_structure(structure_class, songs)
            )

            search_structure = build_structure(structure_class, songs)
            search_seconds = measure_median(
                lambda: [search_structure.search(term) for term in search_terms]
            )

            def remove_sample():
                # A fresh structure is required for each repetition.
                target = build_structure(structure_class, songs)
                for song_id in remove_ids:
                    target.remove(song_id)

            remove_seconds = measure_median(remove_sample)

            traversal_structure = build_structure(structure_class, songs)
            traversal_seconds = measure_median(
                lambda: sum(1 for _ in traversal_structure.traverse())
            )

            rows.append({
                "size": size,
                "implementation": implementation,
                "repeats": REPEATS,
                "search_remove_sample_count": len(remove_ids),
                "append_seconds": append_seconds,
                "search_seconds": search_seconds,
                "remove_seconds": remove_seconds,
                "traversal_seconds": traversal_seconds,
            })

    csv_path = OUT / "results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    create_graph(rows)
    return rows


def create_graph(rows):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed; CSV generated, graph skipped.")
        return

    metrics = (
        ("append_seconds", "Append"),
        ("search_seconds", "Search (sampled)"),
        ("remove_seconds", "Remove (sampled)"),
        ("traversal_seconds", "Full traversal"),
    )
    figure, axes = plt.subplots(2, 2, figsize=(11, 7))
    for axis, (key, title) in zip(axes.flat, metrics):
        for implementation in ("Doubly Linked List", "Python List"):
            subset = [
                row for row in rows
                if row["implementation"] == implementation
            ]
            axis.plot(
                [row["size"] for row in subset],
                [row[key] for row in subset],
                marker="o",
                label=implementation,
            )
        axis.set_title(title)
        axis.set_xlabel("Number of songs")
        axis.set_ylabel("Median seconds")
        axis.grid(True, alpha=0.25)
        axis.legend()

    figure.suptitle("SONORA – Playlist Structure Benchmark (median of 5 runs)")
    figure.tight_layout()
    figure.savefig(OUT / "performance_graph.png", dpi=160)
    plt.close(figure)


if __name__ == "__main__":
    results = run_benchmarks()
    for result in results:
        print(result)
