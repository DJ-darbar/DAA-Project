# DAA Order Optimization & Compression System

A **university Design and Analysis of Algorithms (DAA)** course project implementing an end-to-end Smart Order Processing and Distribution System in Python. The project solves four core algorithmic problems from scratch (**Phase 1**, without built-in sorting or compression libraries) and compares them against Python standard and scientific library equivalents (**Phase 2**).

## Problem Statement

An e-commerce fulfillment center receives a large stream of customer orders that must be organized, selected under limited processing capacity, scheduled to minimize late deliveries, and stored/transmitted compactly. Each order is modeled with 8 fields:

- `ID` — unique order identifier
- `Arrival` — order arrival time
- `Priority` — priority level from `1` to `5` (`5` = highest)
- `ProcessingTime` — fixed, non-preemptive processing duration
- `Deadline` — latest allowed completion time
- `Resource` — non-negative integer resource units required
- `Profit` — non-negative integer profit earned if selected
- `Destination` — shipping destination

The system is required to fulfill five parts across two implementation phases:

1. **Part 1 — Multi-Criteria Order Management & Sorting:** Sort orders by arrival time, priority, earliest deadline, processing time, profit, and a combined priority key (`Priority` descending → `Deadline` ascending → `Arrival` ascending). Implement at least three sorting algorithms manually without built-in sorting functions, and benchmark them across sizes `100`, `1,000`, `10,000`, `50,000`, and `100,000` on random, sorted, and reversed inputs.
2. **Part 2 — Resource-Constrained Order Selection (0/1 Knapsack):** Given a total resource capacity `W`, select each order at most once to maximize total profit without exceeding `W`. Report the selected orders, total profit, resource usage, and decision/backtracking steps. Evaluate different capacities, implement a greedy heuristic based on `profit / resource`, compare it with the optimal solution, and provide a counterexample showing why the greedy heuristic is not always optimal.
3. **Part 3 — Single-Machine Deadline Scheduling (Moore-Hodgson):** Starting at time `0` with one non-preemptive machine, maximize the number of on-time orders (`C_i <= Deadline_i`). Display the execution sequence, start/end times, and late orders; analyze correctness and time complexity; and compare the optimal algorithm against at least two simple baselines (FIFO and EDF).
4. **Part 4 — Order Report Compression (Huffman Coding):** Compute character frequencies, build a binary Huffman tree manually, assign prefix-free binary codes, encode to a bit sequence, and decode losslessly back to the exact original UTF-8 text. Measure original vs. compressed size (both without and with reconstruction header overhead), test across different frequency distributions, and analyze when Huffman coding fails to reduce file size.
5. **Part 5 — Integrated System & UI:** Connect all modules into a unified pipeline that reads orders from a CSV file, sorts and selects orders, generates a schedule, saves the report in compressed binary format, and presents summary metrics via both a CLI (`main.py`) and an interactive web dashboard (`app.py`).
6. **Phase 1 vs. Phase 2 Comparison:** Re-implement all four algorithmic components using standard/scientific Python libraries (`sorted`, `scipy.optimize.milp`, `heapq`, `zlib`) and empirically compare execution times against the manual Phase 1 implementations.

## Modules Overview

- **`models.py`**: Defines the `Order` dataclass (all 8 fields) and `combined_key` (`(-priority, deadline, arrival)`).
- **`sorting.py`**: Manual implementations of 7 sorting algorithms — Merge Sort, Randomized 3-way Quick Sort, Heap Sort, Hybrid Insertion/Merge Sort (`tim_sort`), Bubble Sort, Insertion Sort, and Selection Sort.
- **`knapsack.py`**: Exact 0/1 Knapsack using Dynamic Programming (`knapsack_dp`), step-by-step DP table and backtracking trace (`knapsack_dp_with_steps`), manual `merge_sort`-based greedy heuristic (`knapsack_greedy`), verified counterexample generator (`find_greedy_counterexample`), and capacity sweep helper (`benchmark_knapsack_capacities`).
- **`scheduling.py`**: Single-machine scheduling to maximize on-time orders using a manual `MaxHeap` implementation of Moore-Hodgson (`moore_hodgson_schedule`), alongside baseline `fifo_schedule`, `edf_schedule`, and `compare_scheduling_methods`.
- **`huffman.py`**: Manual `MinHeap` Huffman encoder/decoder with accurate UTF-8 byte accounting, input validation (`ValueError` on invalid or truncated bitstreams), and a self-contained binary `.huff` format (`b"HUFF"` magic header + version + padding + binary UTF-8 frequency table + packed payload bytes). *(Note: The 2 `sorted()` calls inside `huffman.py` are strictly for deterministic key ordering when serializing/deserializing the binary frequency table header — not for sorting orders.)*
- **`phase2_builtin.py`**: Phase 2 library equivalents using Python `sorted()` (Timsort), `scipy.optimize.milp`, `heapq`, and `zlib`.
- **`benchmark.py`**: Reproducible (`random.seed(42)`) benchmark suite covering all four parts (Phase 1 vs. Phase 2), Huffman frequency-distribution experiments, PNG sorting plots, and `phase1_vs_phase2_benchmark.csv` export.
- **`main.py`**: Command-line entry point running the integrated pipeline on `orders.csv`, saving the real binary `compressed_report.huff`, and verifying round-trip decoding from disk.
- **`app.py`**: Interactive 5-tab Streamlit web application for sorting, knapsack selection, Gantt-chart scheduling, binary Huffman compression download, and benchmarking.

## Project Structure

```text
DAA-Project/
├── models.py
├── sorting.py
├── knapsack.py
├── scheduling.py
├── huffman.py
├── phase2_builtin.py
├── benchmark.py
├── main.py
├── app.py
├── orders.csv
├── compressed_report.huff
├── phase1_vs_phase2_benchmark.csv
├── sorting_benchmark_random.png
├── sorting_benchmark_sorted.png
├── sorting_benchmark_reversed.png
├── REPORT.md
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
