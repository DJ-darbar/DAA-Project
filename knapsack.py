import time
from models import Order
from sorting import merge_sort


def knapsack_dp(orders, capacity):
    n = len(orders)
    # جدول DP با ابعاد (n+1) x (capacity+1)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w = orders[i - 1].resource
        p = orders[i - 1].profit
        for c in range(capacity + 1):
            if w <= c:
                dp[i][c] = max(dp[i - 1][c], dp[i - 1][c - w] + p)
            else:
                dp[i][c] = dp[i - 1][c]

    # بازسازی مسیر تصمیم‌گیری (Backtracking)
    selected = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            selected.append(orders[i - 1])
            c -= orders[i - 1].resource

    selected.reverse()
    total_profit = dp[n][capacity]
    total_resource = sum(o.resource for o in selected)
    return selected, total_profit, total_resource


def knapsack_dp_with_steps(orders, capacity):
    """حل کوله‌پشتی 0/1 همراه با ثبت جدول DP و مراحل بازسازی تصمیم‌گیری."""
    n = len(orders)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w = orders[i - 1].resource
        p = orders[i - 1].profit
        for c in range(capacity + 1):
            if w <= c:
                dp[i][c] = max(dp[i - 1][c], dp[i - 1][c - w] + p)
            else:
                dp[i][c] = dp[i - 1][c]

    selected = []
    steps = []
    c = capacity
    for i in range(n, 0, -1):
        order = orders[i - 1]
        if dp[i][c] != dp[i - 1][c]:
            steps.append({
                "step_index": i,
                "order_id": order.id,
                "resource": order.resource,
                "profit": order.profit,
                "capacity_before": c,
                "capacity_after": c - order.resource,
                "decision": "TAKE",
                "dp_value": dp[i][c],
            })
            selected.append(order)
            c -= order.resource
        else:
            steps.append({
                "step_index": i,
                "order_id": order.id,
                "resource": order.resource,
                "profit": order.profit,
                "capacity_before": c,
                "capacity_after": c,
                "decision": "SKIP",
                "dp_value": dp[i][c],
            })

    selected.reverse()
    steps.reverse()
    total_profit = dp[n][capacity]
    total_resource = sum(o.resource for o in selected)
    return selected, total_profit, total_resource, dp, steps


def knapsack_greedy(orders, capacity):
    """روش حریصانه بر اساس نسبت سود به منبع با استفاده از merge_sort دستی."""
    def ratio_key(order: Order):
        # سفارش با منبع صفر و سود مثبت بالاترین اولویت را می‌گیرد
        if order.resource == 0:
            return (0, -order.profit)
        return (1, -(order.profit / order.resource))

    ranked = merge_sort(orders, key=ratio_key)
    selected = []
    total_profit = 0
    total_resource = 0
    for order in ranked:
        if total_resource + order.resource <= capacity:
            selected.append(order)
            total_resource += order.resource
            total_profit += order.profit
    return selected, total_profit, total_resource


def find_greedy_counterexample():
    """مثال نقض قطعی که نشان می‌دهد روش حریصانه نسبت سود/منبع همیشه بهینه نیست."""
    # ظرفیت W=50:
    # A: w=10, p=60 (ratio=6.0)
    # B: w=25, p=125 (ratio=5.0)
    # C: w=25, p=125 (ratio=5.0)
    # حریصانه ابتدا A را انتخاب می‌کند (60)، سپس فقط یکی از B یا C جا می‌شود -> سود 185 (مصرف 35)
    # DP بهینه B و C را انتخاب می‌کند -> سود 250 (مصرف 50)
    counter_orders = [
        Order("CE-A", 0, 1, 1, 10, 10, 60, "Tehran"),
        Order("CE-B", 0, 1, 1, 10, 25, 125, "Shiraz"),
        Order("CE-C", 0, 1, 1, 10, 25, 125, "Isfahan"),
    ]
    capacity = 50
    dp_res = knapsack_dp(counter_orders, capacity)
    greedy_res = knapsack_greedy(counter_orders, capacity)
    assert greedy_res[1] < dp_res[1], "Expected greedy profit to be strictly less than DP profit!"
    return counter_orders, capacity, dp_res, greedy_res


def benchmark_knapsack_capacities(orders, capacities):
    """ارزیابی عملکرد DP و حریصانه در ظرفیت‌های مختلف."""
    results = []
    for cap in capacities:
        t0 = time.perf_counter()
        dp_sel, dp_profit, dp_res = knapsack_dp(orders, cap)
        dp_ms = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        gr_sel, gr_profit, gr_res = knapsack_greedy(orders, cap)
        gr_ms = (time.perf_counter() - t0) * 1000

        results.append({
            "capacity": cap,
            "dp_selected_count": len(dp_sel),
            "dp_profit": dp_profit,
            "dp_resource": dp_res,
            "dp_time_ms": round(dp_ms, 4),
            "greedy_selected_count": len(gr_sel),
            "greedy_profit": gr_profit,
            "greedy_resource": gr_res,
            "greedy_time_ms": round(gr_ms, 4),
            "profit_gap": dp_profit - gr_profit,
        })
    return results


if __name__ == "__main__":
    pdf_orders = [
        Order("A", 0, 1, 1, 10, 2, 12, "Tehran"),
        Order("B", 0, 1, 1, 10, 3, 18, "Shiraz"),
        Order("C", 0, 1, 1, 10, 4, 25, "Isfahan"),
        Order("D", 0, 1, 1, 10, 5, 30, "Mashhad"),
        Order("E", 0, 1, 1, 10, 1, 7, "Tabriz"),
        Order("F", 0, 1, 1, 10, 3, 20, "Tehran"),
    ]
    sel, prof, res, _, steps = knapsack_dp_with_steps(pdf_orders, 8)
    print("PDF Example (W=8) DP:", [o.id for o in sel], f"profit={prof}, resource={res}")
    print("Backtracking steps:")
    for s in steps:
        print(f"  [{s['decision']}] {s['order_id']} (w={s['resource']}, p={s['profit']}) cap: {s['capacity_before']}->{s['capacity_after']}, dp={s['dp_value']}")

    ce_orders, ce_cap, ce_dp, ce_gr = find_greedy_counterexample()
    print(f"\nGreedy Counterexample (W={ce_cap}):")
    print("  DP    :", [o.id for o in ce_dp[0]], f"profit={ce_dp[1]}, resource={ce_dp[2]}")
    print("  Greedy:", [o.id for o in ce_gr[0]], f"profit={ce_gr[1]}, resource={ce_gr[2]}")
    print("\nCapacity sweep on PDF example:")
    for row in benchmark_knapsack_capacities(pdf_orders, [4, 6, 8, 10, 12, 15]):
        print(" ", row)