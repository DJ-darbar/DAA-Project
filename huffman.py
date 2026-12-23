import struct

MAGIC_BYTES = b"HUFF"
FORMAT_VERSION = 1
HEADER_FIXED_SIZE = 8  # 4B magic + 1B version + 1B padding + 2B symbol count


class HuffmanNode:
    def __init__(self, char=None, freq=0, left=None, right=None):
        self.char = char
        self.freq = freq
        self.left = left
        self.right = right


class MinHeap:
    """پیاده‌سازی دستی Min-Heap برای ساخت درخت هافمن"""
    def __init__(self):
        self.data = []

    def push(self, node: HuffmanNode):
        self.data.append(node)
        self._sift_up(len(self.data) - 1)

    def pop(self) -> HuffmanNode:
        if not self.data:
            return None
        self._swap(0, len(self.data) - 1)
        min_node = self.data.pop()
        self._sift_down(0)
        return min_node

    def __len__(self):
        return len(self.data)

    def _sift_up(self, idx):
        parent = (idx - 1) // 2
        while idx > 0 and self.data[idx].freq < self.data[parent].freq:
            self._swap(idx, parent)
            idx = parent
            parent = (idx - 1) // 2

    def _sift_down(self, idx):
        n = len(self.data)
        while True:
            smallest = idx
            left, right = 2 * idx + 1, 2 * idx + 2
            if left < n and self.data[left].freq < self.data[smallest].freq:
                smallest = left
            if right < n and self.data[right].freq < self.data[smallest].freq:
                smallest = right
            if smallest == idx:
                break
            self._swap(idx, smallest)
            idx = smallest

    def _swap(self, i, j):
        self.data[i], self.data[j] = self.data[j], self.data[i]


def _serialize_freq_table(freq: dict) -> bytes:
    """بسته‌بندی فشرده جدول فراوانی به باینری (UTF-8 + uint32)."""
    if not freq:
        return b""
    chunks = []
    for ch, f in sorted(freq.items(), key=lambda item: item[0]):
        ch_bytes = ch.encode("utf-8")
        if len(ch_bytes) > 255:
            raise ValueError("Encoded symbol length exceeds 255 bytes.")
        chunks.append(struct.pack(">BI", len(ch_bytes), f) + ch_bytes)
    return b"".join(chunks)


def _deserialize_freq_table(data: bytes, offset: int, num_symbols: int):
    """بازخوانی جدول فراوانی باینری و برگرداندن (freq, next_offset)."""
    freq = {}
    pos = offset
    total_len = len(data)
    for _ in range(num_symbols):
        if pos + 5 > total_len:
            raise ValueError("Corrupted Huffman header: truncated frequency entry.")
        ch_len, count = struct.unpack_from(">BI", data, pos)
        pos += 5
        if ch_len == 0 or pos + ch_len > total_len:
            raise ValueError("Corrupted Huffman header: invalid symbol byte length.")
        if count <= 0:
            raise ValueError("Corrupted Huffman header: frequency must be positive.")
        try:
            ch = data[pos:pos + ch_len].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Corrupted Huffman header: invalid UTF-8 symbol.") from exc
        pos += ch_len
        freq[ch] = count
    return freq, pos


def build_tree_from_freq(freq: dict):
    """ساخت قطعی درخت و کدهای هافمن از روی جدول فراوانی."""
    if not freq:
        return {}, None

    heap = MinHeap()
    for ch, f in sorted(freq.items(), key=lambda item: item[0]):
        heap.push(HuffmanNode(char=ch, freq=f))

    # حالت خاص: فقط یک کاراکتر یکتا در متن
    if len(heap) == 1:
        only_node = heap.pop()
        root = HuffmanNode(freq=only_node.freq, left=only_node)
        return {only_node.char: "0"}, root

    while len(heap) > 1:
        left = heap.pop()
        right = heap.pop()
        merged = HuffmanNode(freq=left.freq + right.freq, left=left, right=right)
        heap.push(merged)

    root = heap.pop()
    codes = {}

    def _generate_codes(node, current_code):
        if node is None:
            return
        if node.char is not None:
            codes[node.char] = current_code
            return
        _generate_codes(node.left, current_code + "0")
        _generate_codes(node.right, current_code + "1")

    _generate_codes(root, "")
    return codes, root


def build_huffman_codes(text: str):
    if not text:
        return {}, None, {}

    # ۱. محاسبه فراوانی هر کاراکتر
    freq = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1

    # ۲. ساخت درخت و کدهای دودویی با ترتیب قطعی
    codes, root = build_tree_from_freq(freq)
    return codes, root, freq


def _pack_bits(encoded_bits: str):
    """تبدیل رشته بیت‌های '0'/'1' به بایت واقعی همراه با تعداد بیت‌های padding."""
    if not encoded_bits:
        return b"", 0
    padding = (8 - (len(encoded_bits) % 8)) % 8
    padded_bits = encoded_bits + ("0" * padding)
    payload = bytearray(len(padded_bits) // 8)
    for i in range(0, len(padded_bits), 8):
        payload[i // 8] = int(padded_bits[i:i + 8], 2)
    return bytes(payload), padding


def _unpack_bits(payload: bytes, padding: int) -> str:
    """تبدیل بایت‌های بسته‌بندی‌شده به رشته بیت‌های '0'/'1' پس از حذف padding."""
    if not (0 <= padding <= 7):
        raise ValueError(f"Invalid padding bit count: {padding}.")
    if not payload:
        if padding != 0:
            raise ValueError("Invalid non-zero padding for empty payload.")
        return ""
    bits = "".join(f"{byte:08b}" for byte in payload)
    if padding:
        if padding > len(bits):
            raise ValueError("Padding exceeds available bitstream length.")
        bits = bits[:-padding]
    return bits


def huffman_encode(text: str):
    codes, root, freq = build_huffman_codes(text)
    encoded_bits = "".join(codes[ch] for ch in text)

    # محاسبه دقیق حجم اولیه بر اساس بایت‌های واقعی UTF-8
    original_bytes = len(text.encode("utf-8"))
    original_bits = original_bytes * 8
    compressed_data_bits = len(encoded_bits)

    # سربار واقعی جدول فراوانی (برای رشته خالی صفر است)
    header_payload = _serialize_freq_table(freq)
    overhead_bits = len(header_payload) * 8 if freq else 0
    total_compressed_bits = compressed_data_bits + overhead_bits

    reduction_without_overhead = (
        ((original_bits - compressed_data_bits) / original_bits * 100)
        if original_bits else 0.0
    )
    reduction_with_overhead = (
        ((original_bits - total_compressed_bits) / original_bits * 100)
        if original_bits else 0.0
    )

    stats = {
        "original_bytes": original_bytes,
        "original_bits": original_bits,
        "compressed_data_bits": compressed_data_bits,
        "overhead_bits": overhead_bits,
        "total_compressed_bits": total_compressed_bits,
        "reduction_without_overhead_pct": round(reduction_without_overhead, 2),
        "reduction_with_overhead_pct": round(reduction_with_overhead, 2),
    }
    return encoded_bits, root, codes, stats


def huffman_decode(encoded_bits: str, root: HuffmanNode) -> str:
    if not encoded_bits:
        return ""
    if root is None:
        raise ValueError("Cannot decode non-empty bitstream with an empty Huffman tree.")

    decoded = []
    node = root
    for idx, bit in enumerate(encoded_bits):
        if bit == "0":
            node = node.left
        elif bit == "1":
            node = node.right
        else:
            raise ValueError(f"Invalid bit character {bit!r} at index {idx}; expected '0' or '1'.")

        if node is None:
            raise ValueError(f"Invalid bitstream path at index {idx}.")

        if node.char is not None:
            decoded.append(node.char)
            node = root

    if node is not root:
        raise ValueError("Incomplete or truncated Huffman bitstream.")

    return "".join(decoded)


def encode_to_bytes(text: str) -> bytes:
    """فشرده‌سازی کامل متن به بایت واقعی .huff همراه با هدر خودکفا."""
    codes, _, freq = build_huffman_codes(text)
    if not text:
        return struct.pack(">4sBBH", MAGIC_BYTES, FORMAT_VERSION, 0, 0)

    encoded_bits = "".join(codes[ch] for ch in text)
    payload, padding = _pack_bits(encoded_bits)
    freq_bytes = _serialize_freq_table(freq)
    header = struct.pack(">4sBBH", MAGIC_BYTES, FORMAT_VERSION, padding, len(freq))
    return header + freq_bytes + payload


def decode_from_bytes(data: bytes) -> str:
    """بازسازی دقیق متن UTF-8 از بایت‌های فایل باینری .huff."""
    if len(data) < HEADER_FIXED_SIZE:
        raise ValueError("Invalid .huff data: file is shorter than header size.")

    magic, version, padding, num_symbols = struct.unpack_from(">4sBBH", data, 0)
    if magic != MAGIC_BYTES:
        raise ValueError("Invalid .huff data: bad magic signature.")
    if version != FORMAT_VERSION:
        raise ValueError(f"Unsupported .huff format version: {version}.")

    if num_symbols == 0:
        if padding != 0 or len(data) != HEADER_FIXED_SIZE:
            raise ValueError("Corrupted empty .huff data.")
        return ""

    freq, payload_offset = _deserialize_freq_table(data, HEADER_FIXED_SIZE, num_symbols)
    payload = data[payload_offset:]
    encoded_bits = _unpack_bits(payload, padding)
    _, root = build_tree_from_freq(freq)
    return huffman_decode(encoded_bits, root)


def save_huff_binary(filepath: str, text: str) -> bytes:
    """ذخیره متن به صورت فایل باینری واقعی .huff و برگرداندن بایت‌های نوشته‌شده."""
    binary_data = encode_to_bytes(text)
    with open(filepath, "wb") as f:
        f.write(binary_data)
    return binary_data


def load_huff_binary(filepath: str) -> str:
    """خواندن و رمزگشایی فایل باینری .huff به متن اصلی UTF-8."""
    with open(filepath, "rb") as f:
        data = f.read()
    return decode_from_bytes(data)