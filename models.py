from dataclasses import dataclass

@dataclass
class Order:
    id: str
    arrival: int
    priority: int          # 1 to 5 (5 = highest)
    processing_time: int
    deadline: int
    resource: int
    profit: int
    destination: str

# کلید مرتب‌سازی ترکیبی: اولویت بیشتر (-priority)، مهلت نزدیک‌تر (deadline)، ورود زودتر (arrival)
def combined_key(order: Order):
    return (-order.priority, order.deadline, order.arrival)