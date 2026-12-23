import heapq
import zlib
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from models import combined_key

def builtin_sort(orders, key=combined_key):
    """استفاده از Timsort داخلی پایتون"""
    return sorted(orders, key=key)

def builtin_knapsack(orders, capacity):
    """حل مسئله کوله‌پشتی 0/1 با استفاده از SciPy MILP"""
    n = len(orders)
    if n == 0:
        return [], 0, 0

    # milp کمینه‌سازی انجام می‌دهد، پس سودها را منفی می‌کنیم
    c = np.array([-o.profit for o in orders], dtype=float)
    weights = np.array([[o.resource for o in orders]], dtype=float)
    constraints = LinearConstraint(weights, -np.inf, capacity)
    integrality = np.ones(n)  # متغیرهای صحیح
    bounds = Bounds(0, 1)     # متغیرهای دودویی (0 یا 1)

    res = milp(c=c, constraints=constraints, integrality=integrality, bounds=bounds)
    selected = [orders[i] for i in range(n) if res.x[i] > 0.5]
    total_profit = sum(o.profit for o in selected)
    total_resource = sum(o.resource for o in selected)
    return selected, total_profit, total_resource

def builtin_moore_hodgson(orders):
    """زمان‌بندی Moore-Hodgson با استفاده از sorted و heapq داخلی"""
    sorted_orders = sorted(orders, key=lambda o: o.deadline)
    max_heap = []  # heapq در پایتون Min-Heap است، پس زمان پردازش را منفی می‌کنیم
    current_time = 0
    late_orders = []

    for idx, order in enumerate(sorted_orders):
        # idx برای جلوگیری از مقایسه اشیا Order در صورت تساوی زمان پردازش
        heapq.heappush(max_heap, (-order.processing_time, idx, order))
        current_time += order.processing_time
        if current_time > order.deadline:
            neg_time, _, removed = heapq.heappop(max_heap)
            current_time += neg_time
            late_orders.append(removed)

    on_time_orders = sorted([item[2] for item in max_heap], key=lambda o: o.deadline)
    return on_time_orders, late_orders

def builtin_compress(text: str):
    """فشرده‌سازی با کتابخانه zlib (الگوریتم Deflate)"""
    raw_bytes = text.encode("utf-8")
    compressed_bytes = zlib.compress(raw_bytes)
    return compressed_bytes, len(raw_bytes) * 8, len(compressed_bytes) * 8