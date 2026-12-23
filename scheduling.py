class MaxHeap:
    """پیاده‌سازی دستی Max-Heap برای مرحله ۱"""
    def __init__(self):
        self.data = []

    def push(self, item):
        # item = (processing_time, order)
        self.data.append(item)
        self._sift_up(len(self.data) - 1)

    def pop(self):
        if not self.data:
            return None
        self._swap(0, len(self.data) - 1)
        max_item = self.data.pop()
        self._sift_down(0)
        return max_item

    def _sift_up(self, idx):
        parent = (idx - 1) // 2
        while idx > 0 and self.data[idx][0] > self.data[parent][0]:
            self._swap(idx, parent)
            idx = parent
            parent = (idx - 1) // 2

    def _sift_down(self, idx):
        n = len(self.data)
        while True:
            largest = idx
            left, right = 2 * idx + 1, 2 * idx + 2
            if left < n and self.data[left][0] > self.data[largest][0]:
                largest = left
            if right < n and self.data[right][0] > self.data[largest][0]:
                largest = right
            if largest == idx:
                break
            self._swap(idx, largest)
            idx = largest

    def _swap(self, i, j):
        self.data[i], self.data[j] = self.data[j], self.data[i]


def moore_hodgson_schedule(orders, sort_func):
    # ۱. مرتب‌سازی بر اساس نزدیک‌ترین مهلت تحویل (EDF)
    sorted_orders = sort_func(orders, key=lambda o: o.deadline)
    
    heap = MaxHeap()
    current_time = 0
    late_orders = []

    for order in sorted_orders:
        heap.push((order.processing_time, order))
        current_time += order.processing_time
        
        if current_time > order.deadline:
            # حذف طولانی‌ترین سفارش برای آزاد کردن بیشترین زمان
            longest_time, removed_order = heap.pop()
            current_time -= longest_time
            late_orders.append(removed_order)

    # سفارش‌های باقی‌مانده در Heap به ترتیب Deadline اجرا می‌شوند
    on_time_orders = sort_func([item[1] for item in heap.data], key=lambda o: o.deadline)
    
    # محاسبه زمان شروع و پایان
    schedule = []
    t = 0
    for o in on_time_orders:
        schedule.append((o.id, t, t + o.processing_time, "On-Time"))
        t += o.processing_time
    for o in late_orders:
        schedule.append((o.id, t, t + o.processing_time, "Late"))
        t += o.processing_time

    return schedule, on_time_orders, late_orders