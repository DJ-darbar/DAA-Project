import os
import csv
import random
from models import Order, combined_key
from sorting import merge_sort
from knapsack import knapsack_dp
from scheduling import moore_hodgson_schedule
from huffman import huffman_encode, huffman_decode, save_huff_binary, load_huff_binary


def create_sample_csv(filepath: str, n: int = 20):
    """Automatically create a sample orders.csv file if it does not exist."""
    headers = ["ID", "Arrival", "Priority", "ProcessingTime", "Deadline", "Resource", "Profit", "Destination"]
    destinations = ["Tehran", "Shiraz", "Isfahan", "Mashhad", "Tabriz"]

    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for i in range(1, n + 1):
            proc_time = random.randint(1, 6)
            writer.writerow([
                f"ORD-{i:03d}",
                random.randint(0, 10),
                random.randint(1, 5),
                proc_time,
                random.randint(proc_time + 2, 25),
                random.randint(1, 8),
                random.randint(10, 60),
                random.choice(destinations)
            ])


def load_orders_from_csv(filepath: str):
    orders = []
    with open(filepath, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            orders.append(Order(
                id=row["ID"],
                arrival=int(row["Arrival"]),
                priority=int(row["Priority"]),
                processing_time=int(row["ProcessingTime"]),
                deadline=int(row["Deadline"]),
                resource=int(row["Resource"]),
                profit=int(row["Profit"]),
                destination=row["Destination"]
            ))
    return orders


def run_integrated_system(csv_path: str, resource_capacity: int):
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # 1. Load orders from file
    orders = load_orders_from_csv(csv_path)

    # 2. Combined sorting (Phase 1)
    sorted_orders = merge_sort(orders, key=combined_key)

    # 3. Optimal order selection under resource constraints (Knapsack DP)
    selected_orders, total_profit, total_resource = knapsack_dp(sorted_orders, resource_capacity)

    # 4. Schedule selected orders (Moore-Hodgson)
    schedule, on_time, late = moore_hodgson_schedule(selected_orders, sort_func=merge_sort)

    # 5. Prepare report text for compression
    order_sequence_str = " -> ".join(item[0] for item in schedule)
    report_text = (
        f"Total Orders: {len(orders)}\n"
        f"Selected Orders: {len(selected_orders)}\n"
        f"On-Time Orders: {len(on_time)}\n"
        f"Late Orders: {len(late)}\n"
        f"Total Profit: {total_profit}\n"
        f"Total Resource Used: {total_resource}/{resource_capacity}\n"
        f"Processing Order: {order_sequence_str}\n"
    )

    # 6. Huffman compression and in-memory decoding verification
    encoded_bits, root, _, comp_stats = huffman_encode(report_text)
    decoded_text = huffman_decode(encoded_bits, root)
    assert decoded_text == report_text, "Error reconstructing the compressed text!"

    # Save real self-contained binary .huff file next to main.py
    output_path = os.path.join(base_dir, "compressed_report.huff")
    binary_data = save_huff_binary(output_path, report_text)

    # Verify round-trip decoding directly from the saved binary file
    round_trip_text = load_huff_binary(output_path)
    assert round_trip_text == report_text, "Error reconstructing text from binary .huff file!"

    original_bytes = comp_stats["original_bytes"]
    file_bytes = len(binary_data)
    file_reduction_pct = ((original_bytes - file_bytes) / original_bytes * 100) if original_bytes else 0.0

    # Print full final report
    print("=" * 55)
    print("      Final Report - Smart Order Processing System")
    print("=" * 55)
    print(report_text)
    print(f"Size before compression (UTF-8): {original_bytes} bytes ({comp_stats['original_bits']} bits)")
    print(f"Compressed bitstream (without header): {comp_stats['compressed_data_bits']} bits ({comp_stats['reduction_without_overhead_pct']}% reduction)")
    print(f"Actual .huff file size on disk (with header): {file_bytes} bytes ({file_bytes * 8} bits, {file_reduction_pct:.2f}% vs original)")
    print("Round-trip binary decode verified: OK")
    print(f"Compressed file saved to: {output_path}")
    print("=" * 55)


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_file = os.path.join(base_dir, "orders.csv")

    if not os.path.exists(csv_file):
        create_sample_csv(csv_file, n=20)
        print(f"Sample file created at: {csv_file}")

    run_integrated_system(csv_file, resource_capacity=20)