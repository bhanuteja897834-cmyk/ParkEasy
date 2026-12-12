from typing import Callable, TypeVar, Any


T = TypeVar("T")


def merge_sort(
    items: list[T],
    key: Callable[[T], Any] | None = None,
    reverse: bool = False,
) -> list[T]:
    """Stable Merge Sort implementation."""

    if len(items) <= 1:
        return items.copy()

    get_key = key if key is not None else lambda item: item

    mid = len(items) // 2

    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)

    result: list[T] = []
    i = j = 0

    def comes_before(a: T, b: T) -> bool:
        if reverse:
            return get_key(a) >= get_key(b)
        return get_key(a) <= get_key(b)

    while i < len(left) and j < len(right):
        if comes_before(left[i], right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    result.extend(left[i:])
    result.extend(right[j:])

    return result


def quick_sort(
    items: list[T],
    key: Callable[[T], Any] | None = None,
    reverse: bool = False,
) -> list[T]:
    """Iterative Quick Sort using a stack and Lomuto partitioning."""

    arr = items.copy()

    if len(arr) <= 1:
        return arr

    get_key = key if key is not None else lambda item: item

    def partition(low: int, high: int) -> int:
        pivot = get_key(arr[high])
        i = low - 1

        for j in range(low, high):
            if (
                get_key(arr[j]) >= pivot
                if reverse
                else get_key(arr[j]) <= pivot
            ):
                i += 1
                arr[i], arr[j] = arr[j], arr[i]

        arr[i + 1], arr[high] = arr[high], arr[i + 1]
        return i + 1

    stack = [(0, len(arr) - 1)]

    while stack:
        low, high = stack.pop()

        if low >= high:
            continue

        pivot_index = partition(low, high)

        # Process the smaller partition first to limit stack growth.
        left = (low, pivot_index - 1)
        right = (pivot_index + 1, high)

        left_size = left[1] - left[0]
        right_size = right[1] - right[0]

        if left_size > right_size:
            if left[0] < left[1]:
                stack.append(left)
            if right[0] < right[1]:
                stack.append(right)
        else:
            if right[0] < right[1]:
                stack.append(right)
            if left[0] < left[1]:
                stack.append(left)

    return arr
