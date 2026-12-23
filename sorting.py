import random

# ==================== 1. Merge Sort ====================
def merge_sort(arr, key=lambda x: x):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = merge_sort(arr[:mid], key)
    right = merge_sort(arr[mid:], key)
    return _merge(left, right, key)

def _merge(left, right, key):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


# ==================== 2. Quick Sort (Randomized Pivot) ====================
def quick_sort(arr, key=lambda x: x):
    if len(arr) <= 1:
        return arr
    pivot = key(arr[random.randint(0, len(arr) - 1)])
    less = [x for x in arr if key(x) < pivot]
    equal = [x for x in arr if key(x) == pivot]
    greater = [x for x in arr if key(x) > pivot]
    return quick_sort(less, key) + equal + quick_sort(greater, key)


# ==================== 3. Heap Sort ====================
def _heapify(arr, n, i, key):
    largest = i
    left = 2 * i + 1
    right = 2 * i + 2
    if left < n and key(arr[left]) > key(arr[largest]):
        largest = left
    if right < n and key(arr[right]) > key(arr[largest]):
        largest = right
    if largest != i:
        arr[i], arr[largest] = arr[largest], arr[i]
        _heapify(arr, n, largest, key)

def heap_sort(arr, key=lambda x: x):
    res = arr[:]
    n = len(res)
    for i in range(n // 2 - 1, -1, -1):
        _heapify(res, n, i, key)
    for i in range(n - 1, 0, -1):
        res[0], res[i] = res[i], res[0]
        _heapify(res, i, 0, key)
    return res


# ==================== 4. Timsort (Manual) ====================
def _insertion_sort_slice(arr, left, right, key):
    for i in range(left + 1, right + 1):
        temp = arr[i]
        temp_key = key(temp)
        j = i - 1
        while j >= left and key(arr[j]) > temp_key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = temp

def _merge_inplace(arr, l, m, r, key):
    left = arr[l:m + 1]
    right = arr[m + 1:r + 1]
    i = j = 0
    k = l
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            arr[k] = left[i]
            i += 1
        else:
            arr[k] = right[j]
            j += 1
        k += 1
    while i < len(left):
        arr[k] = left[i]
        i += 1
        k += 1
    while j < len(right):
        arr[k] = right[j]
        j += 1
        k += 1

def tim_sort(arr, key=lambda x: x, min_run=32):
    res = arr[:]
    n = len(res)
    for start in range(0, n, min_run):
        end = min(start + min_run - 1, n - 1)
        _insertion_sort_slice(res, start, end, key)

    size = min_run
    while size < n:
        for left in range(0, n, 2 * size):
            mid = min(n - 1, left + size - 1)
            right = min(left + 2 * size - 1, n - 1)
            if mid < right:
                _merge_inplace(res, left, mid, right, key)
        size *= 2
    return res


# ==================== 5. Bubble Sort ====================
def bubble_sort(arr, key=lambda x: x):
    res = arr[:]
    n = len(res)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if key(res[j]) > key(res[j + 1]):
                res[j], res[j + 1] = res[j + 1], res[j]
                swapped = True
        if not swapped:
            break
    return res


# ==================== 6. Insertion Sort ====================
def insertion_sort(arr, key=lambda x: x):
    res = arr[:]
    for i in range(1, len(res)):
        temp = res[i]
        temp_key = key(temp)
        j = i - 1
        while j >= 0 and key(res[j]) > temp_key:
            res[j + 1] = res[j]
            j -= 1
        res[j + 1] = temp
    return res


# ==================== 7. Selection Sort ====================
def selection_sort(arr, key=lambda x: x):
    res = arr[:]
    n = len(res)
    for i in range(n):
        min_idx = i
        for j in range(i + 1, n):
            if key(res[j]) < key(res[min_idx]):
                min_idx = j
        res[i], res[min_idx] = res[min_idx], res[i]
    return res