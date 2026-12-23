import time
import random
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

from models import Order, combined_key
from sorting import (
    merge_sort, quick_sort, heap_sort, tim_sort,
    bubble_sort, insertion_sort, selection_sort
)
from knapsack import knapsack_dp
from scheduling import moore_hodgson_schedule
from huffman import huffman_encode, huffman_decode, encode_to_bytes, decode_from_bytes

st.set_page_config(page_title="Smart Order Processing System", layout="wide")
st.title("Smart Order Processing & Distribution System")

# --- Helper: Greedy Knapsack for comparison ---
def knapsack_greedy(orders, capacity):
    ranked = sorted(orders, key=lambda o: o.profit / o.resource if o.resource > 0 else 0, reverse=True)
    selected, total_p, total_r = [], 0, 0
    for o in ranked:
        if total_r + o.resource <= capacity:
            selected.append(o)
            total_r += o.resource
            total_p += o.profit
    return selected, total_p, total_r

def orders_to_df(orders):
    return pd.DataFrame([{
        "ID": o.id, "Arrival": o.arrival, "Priority": o.priority,
        "ProcessingTime": o.processing_time, "Deadline": o.deadline,
        "Resource": o.resource, "Profit": o.profit, "Destination": o.destination
    } for o in orders])

def generate_random_orders(n):
    dests = ["Tehran", "Shiraz", "Isfahan", "Mashhad", "Tabriz"]
    orders = []
    for i in range(1, n + 1):
        pt = random.randint(1, 6)
        orders.append(Order(
            id=f"ORD-{i:03d}", arrival=random.randint(0, 10),
            priority=random.randint(1, 5), processing_time=pt,
            deadline=random.randint(pt + 2, 25), resource=random.randint(1, 8),
            profit=random.randint(10, 60), destination=random.choice(dests)
        ))
    return orders

# --- Sidebar: Data Source ---
st.sidebar.header("Data Input")
source = st.sidebar.radio("Choose input method:", ["Generate Random Orders", "Upload orders.csv"])

if source == "Upload orders.csv":
    uploaded = st.sidebar.file_uploader("Upload CSV", type=["csv"])
    if uploaded:
        df_in = pd.read_csv(uploaded)
        st.session_state["orders"] = [
            Order(
                id=str(r["ID"]), arrival=int(r["Arrival"]), priority=int(r["Priority"]),
                processing_time=int(r["ProcessingTime"]), deadline=int(r["Deadline"]),
                resource=int(r["Resource"]), profit=int(r["Profit"]), destination=str(r["Destination"])
            ) for _, r in df_in.iterrows()
        ]
else:
    n_gen = st.sidebar.slider("Number of orders", 5, 100, 20)
    if st.sidebar.button("Generate New Data") or "orders" not in st.session_state:
        st.session_state["orders"] = generate_random_orders(n_gen)

if "orders" not in st.session_state or not st.session_state["orders"]:
    st.warning("Please upload a CSV file or generate random orders from the sidebar.")
    st.stop()

orders = st.session_state["orders"]
capacity = st.sidebar.slider("Resource Capacity (W)", 5, 150, 25)

# --- Tabs ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Sorting", "2. Order Selection (Knapsack)", "3. Scheduling", "4. Compression (Huffman)", "5. Benchmark"
])
# ==================== TAB 1: SORTING ====================
with tab1:
    col1, col2 = st.columns(2)
    criterion = col1.selectbox("Sort Criterion", [
        "Combined (Priority -> Deadline -> Arrival)",
        "Priority (High to Low)", "Deadline (Earliest)", "Arrival Time", "Processing Time", "Profit (High to Low)"
    ])

    algo_map = {
        "Merge Sort (Phase 1)": merge_sort,
        "Quick Sort (Phase 1)": quick_sort,
        "Heap Sort (Phase 1)": heap_sort,
        "Timsort Manual (Phase 1)": tim_sort,
        "Bubble Sort (Phase 1 - O(n^2))": bubble_sort,
        "Insertion Sort (Phase 1 - O(n^2))": insertion_sort,
        "Selection Sort (Phase 1 - O(n^2))": selection_sort,
        "Built-in Timsort (Phase 2)": sorted,
    }
    algo = col2.selectbox("Algorithm", list(algo_map.keys()))

    key_map = {
        "Combined (Priority -> Deadline -> Arrival)": combined_key,
        "Priority (High to Low)": lambda o: -o.priority,
        "Deadline (Earliest)": lambda o: o.deadline,
        "Arrival Time": lambda o: o.arrival,
        "Processing Time": lambda o: o.processing_time,
        "Profit (High to Low)": lambda o: -o.profit,
    }
    key_fn = key_map[criterion]

    t0 = time.perf_counter()
    sorted_orders = algo_map[algo](orders[:], key=key_fn)
    dt = (time.perf_counter() - t0) * 1000

    st.caption(f"Execution time: {dt:.3f} ms | Total orders: {len(sorted_orders)}")
    st.dataframe(orders_to_df(sorted_orders), use_container_width=True)

# ==================== TAB 2: KNAPSACK ====================
with tab2:
    dp_sel, dp_profit, dp_res = knapsack_dp(orders, capacity)
    gr_sel, gr_profit, gr_res = knapsack_greedy(orders, capacity)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("DP Optimal Profit", dp_profit)
    c2.metric("DP Resource Used", f"{dp_res} / {capacity}")
    c3.metric("Greedy Profit", gr_profit, delta=gr_profit - dp_profit)
    c4.metric("Greedy Resource Used", f"{gr_res} / {capacity}")

    st.subheader(f"Selected Orders by DP ({len(dp_sel)} orders)")
    st.dataframe(orders_to_df(dp_sel), use_container_width=True)

# ==================== TAB 3: SCHEDULING ====================
with tab3:
    schedule, on_time, late = moore_hodgson_schedule(dp_sel, sort_func=merge_sort)

    c1, c2, c3 = st.columns(3)
    c1.metric("Selected Orders", len(dp_sel))
    c2.metric("On-Time Orders", len(on_time))
    c3.metric("Late Orders", len(late))

    # Gantt Chart
    if schedule:
        fig, ax = plt.subplots(figsize=(9, max(3, len(schedule) * 0.4)))
        for idx, (oid, start_t, end_t, status) in enumerate(schedule):
            color = "#2ecc71" if status == "On-Time" else "#e74c3c"
            ax.barh(oid, end_t - start_t, left=start_t, color=color, edgecolor="black")
            ax.text(start_t + (end_t - start_t) / 2, idx, f"{start_t}-{end_t}", va="center", ha="center", color="white", fontsize=8)
        ax.set_xlabel("Time")
        ax.set_title("Order Processing Schedule (Green = On-Time, Red = Late)")
        ax.invert_yaxis()
        st.pyplot(fig)

    sched_df = pd.DataFrame(schedule, columns=["Order ID", "Start Time", "End Time", "Status"])
    st.dataframe(sched_df, use_container_width=True)

# ==================== TAB 4: HUFFMAN ====================
with tab4:
    seq_str = " -> ".join(item[0] for item in schedule)
    default_report = (
        f"Total Orders: {len(orders)}\nSelected Orders: {len(dp_sel)}\n"
        f"On-Time: {len(on_time)}\nLate: {len(late)}\n"
        f"Total Profit: {dp_profit}\nResource Used: {dp_res}/{capacity}\n"
        f"Order Sequence: {seq_str}"
    )
    text_input = st.text_area("Text to Compress (Report or Custom String)", value=default_report, height=150)

    if text_input:
        encoded, root, codes, stats = huffman_encode(text_input)
        decoded = huffman_decode(encoded, root)
        binary_huff = encode_to_bytes(text_input)
        decoded_binary = decode_from_bytes(binary_huff)

        if decoded == text_input and decoded_binary == text_input:
            st.success("Decoding verified: Original text matches both bitstream and binary .huff output.")
        else:
            st.error("Decode mismatch!")

        orig_bytes = stats["original_bytes"]
        file_bytes = len(binary_huff)
        file_reduction_pct = round(((orig_bytes - file_bytes) / orig_bytes * 100), 2) if orig_bytes else 0.0

        c1, c2, c3 = st.columns(3)
        c1.metric("Original Size (UTF-8)", f"{orig_bytes} B ({stats['original_bits']} bits)")
        c2.metric("Compressed (No Header)", f"{stats['compressed_data_bits']} bits", f"{stats['reduction_without_overhead_pct']}%")
        c3.metric("Binary .huff File (With Header)", f"{file_bytes} B ({file_bytes * 8} bits)", f"{file_reduction_pct}%")

        st.download_button(
            "Download Binary .huff File",
            data=binary_huff,
            file_name="compressed_report.huff",
            mime="application/octet-stream",
        )
        with st.expander("View Huffman Codes Table"):
            st.dataframe(pd.DataFrame(list(codes.items()), columns=["Character", "Binary Code"]), use_container_width=True)
# ==================== TAB 5: BENCHMARK ====================
with tab5:
    st.write("Compare Phase 1 (Manual) vs Phase 2 (Built-in Timsort)")
    mode = st.selectbox("Data Distribution", ["random", "sorted", "reversed"])
    include_n2 = st.checkbox("Include O(n^2) algorithms (Bubble, Insertion, Selection) - slower!", value=False)

    if st.button("Run Sorting Benchmark"):
        sizes = [100, 500, 1000, 2000] if include_n2 else [100, 1000, 5000, 10000]
        algos = {
            "Merge Sort": merge_sort,
            "Quick Sort": quick_sort,
            "Heap Sort": heap_sort,
            "Timsort (Manual)": tim_sort,
            "Built-in Timsort (Phase 2)": sorted,
        }
        if include_n2:
            algos["Bubble Sort"] = bubble_sort
            algos["Insertion Sort"] = insertion_sort
            algos["Selection Sort"] = selection_sort

        results = {name: [] for name in algos}
        progress = st.progress(0)

        for idx, n in enumerate(sizes):
            data = generate_random_orders(n)
            if mode == "sorted":
                data.sort(key=combined_key)
            elif mode == "reversed":
                data.sort(key=combined_key, reverse=True)

            for name, fn in algos.items():
                t0 = time.perf_counter()
                fn(data[:], key=combined_key)
                results[name].append(time.perf_counter() - t0)
            progress.progress((idx + 1) / len(sizes))

        fig, ax = plt.subplots(figsize=(9, 5))
        for name, times in results.items():
            ax.plot(sizes, times, marker="o", label=name)
        ax.set_xlabel("Number of Orders (n)")
        ax.set_ylabel("Time (seconds)")
        ax.set_title(f"Sorting Benchmark ({mode})")
        ax.legend()
        ax.grid(True)
        st.pyplot(fig)