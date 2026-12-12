from collections import deque
from statistics import median
from time import perf_counter
import heapq
import random

from app.algorithms.fifo_queue import FIFOQueue
from app.algorithms.hash_map import HashMap
from app.algorithms.min_heap import MinHeap
from app.algorithms.segment_tree import SegmentTree
from app.algorithms.sorting import merge_sort, quick_sort


REPETITIONS = 3
INPUT_SIZES = (100, 1000, 5000)


def measure(operation):
    """Return median execution time and the last result."""
    timings = []
    result = None

    for _ in range(REPETITIONS):
        start = perf_counter()
        result = operation()
        elapsed = perf_counter() - start
        timings.append(elapsed * 1000)

    return median(timings), result


def print_result(category, size, algorithm, elapsed):
    print(
        f"{category:<12} "
        f"n={size:<6} "
        f"{algorithm:<22} "
        f"{elapsed:>10.3f} ms"
    )


def benchmark_sorting(size):
    rng = random.Random(42 + size)
    values = rng.sample(range(size * 10), size)
    expected = sorted(values)

    implementations = [
        ("Merge Sort", lambda: merge_sort(values)),
        ("Quick Sort", lambda: quick_sort(values)),
        ("Python sorted", lambda: sorted(values)),
    ]

    for name, operation in implementations:
        elapsed, result = measure(operation)

        if result != expected:
            raise AssertionError(f"{name} produced incorrect output")

        print_result("Sorting", size, name, elapsed)


def benchmark_heap(size):
    rng = random.Random(100 + size)
    values = [rng.randint(0, size * 10) for _ in range(size)]

    def custom_heap():
        heap = MinHeap()

        for value in values:
            heap.push(value)

        return [heap.pop() for _ in range(size)]

    def builtin_heap():
        heap = values.copy()
        heapq.heapify(heap)

        return [heapq.heappop(heap) for _ in range(size)]

    expected = sorted(values)

    for name, operation in [
        ("Custom Min Heap", custom_heap),
        ("Python heapq", builtin_heap),
    ]:
        elapsed, result = measure(operation)

        if result != expected:
            raise AssertionError(f"{name} produced incorrect output")

        print_result("Heap", size, name, elapsed)


def benchmark_hash_map(size):
    keys = list(range(size))

    def custom_hash_map():
        mapping = HashMap[int, int]()

        for key in keys:
            mapping.put(key, key * 2)

        return [mapping.get(key) for key in keys]

    def builtin_dict():
        mapping = {key: key * 2 for key in keys}
        return [mapping.get(key) for key in keys]

    expected = [key * 2 for key in keys]

    for name, operation in [
        ("Custom Hash Map", custom_hash_map),
        ("Python dict", builtin_dict),
    ]:
        elapsed, result = measure(operation)

        if result != expected:
            raise AssertionError(f"{name} produced incorrect output")

        print_result("Hash Map", size, name, elapsed)


def benchmark_queue(size):
    values = list(range(size))

    def custom_queue():
        queue = FIFOQueue[int]()

        for value in values:
            queue.enqueue(value)

        result = []

        while not queue.is_empty():
            result.append(queue.dequeue())

        return result

    def builtin_queue():
        queue = deque(values)
        result = []

        while queue:
            result.append(queue.popleft())

        return result

    for name, operation in [
        ("Custom FIFO Queue", custom_queue),
        ("Python deque", builtin_queue),
    ]:
        elapsed, result = measure(operation)

        if result != values:
            raise AssertionError(f"{name} produced incorrect output")

        print_result("Queue", size, name, elapsed)


def benchmark_segment_tree(size):
    rng = random.Random(200 + size)
    values = [rng.randint(0, 20) for _ in range(size)]

    queries = []

    for _ in range(200):
        left = rng.randint(0, size)
        right = rng.randint(left, size)
        queries.append((left, right))

    def segment_tree_queries():
        tree = SegmentTree(values)

        return [
            tree.query(left, right)
            for left, right in queries
        ]

    def list_queries():
        return [
            sum(values[left:right])
            for left, right in queries
        ]

    expected = list_queries()

    for name, operation in [
        ("Custom Segment Tree", segment_tree_queries),
        ("Repeated list sums", list_queries),
    ]:
        elapsed, result = measure(operation)

        if result != expected:
            raise AssertionError(f"{name} produced incorrect output")

        print_result("Segment Tree", size, name, elapsed)


def run_benchmarks():
    print("=" * 78)
    print("PARKEASY - DSA PERFORMANCE BENCHMARKS")
    print(f"Repetitions: {REPETITIONS}")
    print("=" * 78)

    for size in INPUT_SIZES:
        print(f"\nINPUT SIZE: {size}")
        print("-" * 78)

        benchmark_sorting(size)
        benchmark_heap(size)
        benchmark_hash_map(size)
        benchmark_queue(size)
        benchmark_segment_tree(size)

    print("\nAll benchmark correctness checks passed.")


if __name__ == "__main__":
    run_benchmarks()
