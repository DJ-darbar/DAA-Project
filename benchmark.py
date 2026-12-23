import csv
import os
import random
import string
import time
import matplotlib.pyplot as plt

from models import Order, combined_key
from sorting import merge_sort, quick_sort
from knapsack import knapsack_dp, knapsack_greedy, benchmark_knapsack_capacities
from scheduling import moore_hodgson_schedule, compare_scheduling_methods
from huffman import huffman_encode, encode_to_bytes
from phase2_builtin import (
    builtin_sort,
    builtin_knapsack,
    builtin_moore_hodgson,
    builtin_compress,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def generate_orders(n, mode="random"):
    orders = [
        Order(
            id=f"ORD-{i}",
            arrival=random.randint(0, n),
            priority=random.randint(1, 5),
            processing_time=random.randint(1, 20),
            deadline=random.randint(5, 100),
            resource=random.randint(1, 15),
            profit=random.randint(10, 100),
            destination=random.choice(["Tehran", "Shiraz", "Isfahan", "Mashhad"]),
        )
        for i in range(n)
    ]
    if mode == "sorted":
        orders.sort(key=combined_key)
    elif mode == "reversed":
        orders.sort(key=combined_key, reverse=True)
    return orders


def benchmark_sorting(rows):
    sizes = [100, 1000, 10000, 50000, 100000]
    modes = ["random", "sorted", "reversed"]

    for mode in modes:
        times_merge, times_quick, times_builtin = [], [], []
        print(f"\n--- Benchmarking Sorting ({mode}) ---")
        for n in sizes:
            data = generate_orders(n, mode=mode)

            t0 = time.perf_counter()
            merge_sort(data[:], key=combined_key)
            t_merge = time.perf_counter() - t0

            t0 = time.perf_counter()
            quick_sort(data[:], key=combined_key)
            t_quick = time.perf_counter() - t0

            t0 = time.perf_counter()
            builtin_sort(data[:], key=combined_key)
            t_builtin = time.perf_counter() - t0

            times_merge.append(t_merge)
            times_quick.append(t_quick)
            times_builtin.append(t_builtin)
            print(f"n={n:<6} | Merge: {t_merge:.4f}s | Quick: {t_quick:.4f}s | Built-in: {t_builtin:.4f}s")

            rows.append({
                "part": "sorting",
                "case": mode,
                "size": n,
                "phase1_algo": "merge_sort",
                "phase1_ms": round(t_merge * 1000, 3),
                "phase2_algo": "builtin_sort",
                "phase2_ms": round(t_builtin * 1000, 3),
                "extra": f"quick_ms={round(t_quick * 1000, 3)}",
            })

        plt.figure(figsize=(8, 5))
        plt.plot(sizes, times_merge, marker="o", label="Merge Sort (Phase 1)")
        plt.plot(sizes, times_quick, marker="s", label="Quick Sort (Phase 1)")
        plt.plot(sizes, times_builtin, marker="^", label="Built-in Timsort (Phase 2)")
        plt.title(f"Sorting Performance Comparison ({mode} data)")
        plt.xlabel("Number of Orders (n)")
        plt.ylabel("Execution Time (seconds)")
        plt.legend()
        plt.grid(True)
        plt.savefig(os.path.join(BASE_DIR, f"sorting_benchmark_{mode}.png"), dpi=150)
        plt.close()


def benchmark_knapsack(rows):
    print("\n--- Benchmarking Knapsack (Phase 1 DP vs Phase 2 SciPy MILP) ---")
    configs = [(20, 30), (50, 50), (100, 80), (200, 100)]
    for n, cap in configs:
        data = generate_orders(n, mode="random")

        t0 = time.perf_counter()
        _, dp_p, dp_r = knapsack_dp(data, cap)
        t_dp = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        _, milp_p, milp_r = builtin_knapsack(data, cap)
        t_milp = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        _, gr_p, gr_r = knapsack_greedy(data, cap)
        t_gr = (time.perf_counter() - t0) * 1000

        assert dp_p == milp_p, f"DP ({dp_p}) != MILP ({milp_p}) for n={n}, cap={cap}"
        print(f"n={n:<4} cap={cap:<3} | DP: {t_dp:.2f}ms (p={dp_p}) | MILP: {t_milp:.2f}ms (p={milp_p}) | Greedy: {t_gr:.2f}ms (p={gr_p})")
        rows.append({
            "part": "knapsack",
            "case": f"cap={cap}",
            "size": n,
            "phase1_algo": "knapsack_dp",
            "phase1_ms": round(t_dp, 3),
            "phase2_algo": "scipy_milp",
            "phase2_ms": round(t_milp, 3),
            "extra": f"profit={dp_p};greedy_profit={gr_p};greedy_ms={round(t_gr, 3)}",
        })

    # Capacity sweep on 30 orders
    sample_30 = generate_orders(30, mode="random")
    cap_results = benchmark_knapsack_capacities(sample_30, [10, 25, 50, 100, 150])
    print("\n--- Knapsack Capacity Sweep (n=30) ---")
    for r in cap_results:
        print(f"cap={r['capacity']:<3} | DP profit={r['dp_profit']:<4} ({r['dp_time_ms']:.2f}ms) | Greedy profit={r['greedy_profit']:<4} ({r['greedy_time_ms']:.2f}ms) | gap={r['profit_gap']}")


def benchmark_scheduling(rows):
    print("\n--- Benchmarking Scheduling (Phase 1 MaxHeap vs Phase 2 heapq) ---")
    sizes = [100, 1000, 5000, 10000]
    for n in sizes:
        data = generate_orders(n, mode="random")

        t0 = time.perf_counter()
        _, ont1, late1 = moore_hodgson_schedule(data, sort_func=merge_sort)
        t_p1 = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        ont2, late2 = builtin_moore_hodgson(data)
        t_p2 = (time.perf_counter() - t0) * 1000

        assert len(ont1) == len(ont2), f"On-time count mismatch for n={n}"
        print(f"n={n:<6} | Phase1 (merge+MaxHeap): {t_p1:.2f}ms | Phase2 (sorted+heapq): {t_p2:.2f}ms | on_time={len(ont1)}")
        rows.append({
            "part": "scheduling",
            "case": "moore_hodgson",
            "size": n,
            "phase1_algo": "manual_maxheap",
            "phase1_ms": round(t_p1, 3),
            "phase2_algo": "heapq",
            "phase2_ms": round(t_p2, 3),
            "extra": f"on_time={len(ont1)};late={len(late1)}",
        })

    # Also compare FIFO, EDF, Moore-Hodgson on orders.csv if available
    orders_csv = os.path.join(BASE_DIR, "orders.csv")
    if os.path.exists(orders_csv):
        with open(orders_csv, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            orders = [
                Order(
                    id=r["ID"], arrival=int(r["Arrival"]), priority=int(r["Priority"]),
                    processing_time=int(r["ProcessingTime"]), deadline=int(r["Deadline"]),
                    resource=int(r["Resource"]), profit=int(r["Profit"]), destination=r["Destination"]
                )
                for r in reader
            ]
        print("\n--- Scheduling Comparison on orders.csv (all 20 orders) ---")
        for row in compare_scheduling_methods(orders):
            print(f"{row['method']:14s} | on_time={row['on_time_count']} | late={row['late_count']} | makespan={row['makespan']}")


def run_huffman_experiments(rows):
    print("\n--- Huffman Distribution Experiments (Binary .huff vs zlib) ---")
    skewed_text = ("A" * 500) + ("B" * 200) + ("C" * 100) + ("D" * 50) + ("E" * 20)
    uniform_text = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(1000))
    persian_text = ("سلام دنیا! سفارش شماره ۱ با اولویت بالا ارسال شد.\n") * 20
    single_char_text = "A" * 500
    orders_report = (
        "Total Orders: 20\n"
        "Selected Orders: 6\n"
        "On-Time Orders: 5\n"
        "Late Orders: 1\n"
        "Total Profit: 216\n"
        "Total Resource Used: 20/20\n"
        "Processing Order: ORD-016 -> ORD-007 -> ORD-019 -> ORD-002 -> ORD-001 -> ORD-018\n"
    )

    datasets = [
        ("skewed_repetitive", skewed_text),
        ("uniform_random_1000", uniform_text),
        ("persian_utf8_x20", persian_text),
        ("single_char_500", single_char_text),
        ("orders_csv_report", orders_report),
    ]

    for label, text in datasets:
        t0 = time.perf_counter()
        _, _, _, stats = huffman_encode(text)
        binary_huff = encode_to_bytes(text)
        t_p1 = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        zlib_bytes, _, _ = builtin_compress(text)
        t_p2 = (time.perf_counter() - t0) * 1000

        orig_b = stats["original_bytes"]
        huff_b = len(binary_huff)
        zlib_b = len(zlib_bytes)
        huff_red = ((orig_b - huff_b) / orig_b * 100) if orig_b else 0.0
        zlib_red = ((orig_b - zlib_b) / orig_b * 100) if orig_b else 0.0

        print(
            f"{label:20s} | orig={orig_b:<4}B | payload={stats['compressed_data_bits']:<4}b "
            f"| .huff={huff_b:<4}B ({huff_red:+6.2f}%) | zlib={zlib_b:<4}B ({zlib_red:+6.2f}%) "
            f"| P1={t_p1:.2f}ms P2={t_p2:.2f}ms"
        )
        rows.append({
            "part": "huffman",
            "case": label,
            "size": orig_b,
            "phase1_algo": "huffman_binary",
            "phase1_ms": round(t_p1, 3),
            "phase2_algo": "zlib",
            "phase2_ms": round(t_p2, 3),
            "extra": f"payload_bits={stats['compressed_data_bits']};huff_bytes={huff_b};huff_red_pct={round(huff_red, 2)};zlib_bytes={zlib_b};zlib_red_pct={round(zlib_red, 2)}",
        })


def save_summary_csv(rows):
    out_csv = os.path.join(BASE_DIR, "phase1_vs_phase2_benchmark.csv")
    fieldnames = ["part", "case", "size", "phase1_algo", "phase1_ms", "phase2_algo", "phase2_ms", "extra"]
    with open(out_csv, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved benchmark summary CSV to: {out_csv}")


if __name__ == "__main__":
    random.seed(42)
    summary_rows = []
    benchmark_sorting(summary_rows)
    benchmark_knapsack(summary_rows)
    benchmark_scheduling(summary_rows)
    run_huffman_experiments(summary_rows)
    save_summary_csv(summary_rows)