#include <algorithm>
#include <cctype>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

struct Order {
    std::string id;
    int arrival = 0;
    int priority = 0;        // 1 to 5 (5 = highest)
    int processingTime = 0;
    int deadline = 0;
    int resource = 0;
    int profit = 0;
    std::string destination;
};

// ==================== Helpers ====================
static std::string stripCR(std::string s) {
    while (!s.empty() && (s.back() == '\r' || s.back() == '\n')) {
        s.pop_back();
    }
    return s;
}

static bool isBlankLine(const std::string& s) {
    for (unsigned char ch : s) {
        if (!std::isspace(ch)) {
            return false;
        }
    }
    return true;
}

// Combined key: higher priority, then earlier deadline, then earlier arrival
static bool combinedCompare(const Order& a, const Order& b) {
    if (a.priority != b.priority) return a.priority > b.priority;
    if (a.deadline != b.deadline) return a.deadline < b.deadline;
    return a.arrival < b.arrival;
}

// ==================== CSV Loader ====================
static std::vector<Order> loadOrdersFromCSV(const std::string& filepath) {
    std::vector<Order> orders;
    std::ifstream file(filepath);
    if (!file.is_open()) {
        std::cerr << "Error: Could not open CSV file: " << filepath << '\n';
        return orders;
    }

    std::string line;
    bool headerSkipped = false;
    int lineNumber = 0;

    while (std::getline(file, line)) {
        ++lineNumber;
        line = stripCR(line);
        if (isBlankLine(line)) {
            continue;
        }
        if (!headerSkipped) {
            headerSkipped = true;
            continue;
        }

        std::stringstream ss(line);
        std::vector<std::string> cols;
        std::string cell;
        while (std::getline(ss, cell, ',')) {
            cols.push_back(stripCR(cell));
        }

        if (cols.size() < 8) {
            std::cerr << "Warning: Skipping malformed row at line " << lineNumber
                      << " (expected 8 columns, got " << cols.size() << ").\n";
            continue;
        }

        try {
            Order o;
            o.id = cols[0];
            o.arrival = std::stoi(cols[1]);
            o.priority = std::stoi(cols[2]);
            o.processingTime = std::stoi(cols[3]);
            o.deadline = std::stoi(cols[4]);
            o.resource = std::stoi(cols[5]);
            o.profit = std::stoi(cols[6]);
            o.destination = cols[7];
            orders.push_back(std::move(o));
        } catch (const std::exception& e) {
            std::cerr << "Warning: Skipping invalid numeric row at line " << lineNumber
                      << " (" << e.what() << ").\n";
        }
    }

    return orders;
}

// ==================== 1. Manual Stable Merge Sort ====================
template <typename T, typename Compare>
static void mergeArrays(std::vector<T>& arr, int left, int mid, int right, Compare comp) {
    std::vector<T> L(arr.begin() + left, arr.begin() + mid + 1);
    std::vector<T> R(arr.begin() + mid + 1, arr.begin() + right + 1);

    std::size_t i = 0;
    std::size_t j = 0;
    int k = left;

    while (i < L.size() && j < R.size()) {
        // Stable comparison: prefer left element when L[i] and R[j] are equivalent
        if (!comp(R[j], L[i])) {
            arr[k++] = std::move(L[i++]);
        } else {
            arr[k++] = std::move(R[j++]);
        }
    }
    while (i < L.size()) {
        arr[k++] = std::move(L[i++]);
    }
    while (j < R.size()) {
        arr[k++] = std::move(R[j++]);
    }
}

template <typename T, typename Compare>
static void mergeSortHelper(std::vector<T>& arr, int left, int right, Compare comp) {
    if (left >= right) return;
    int mid = left + (right - left) / 2;
    mergeSortHelper(arr, left, mid, comp);
    mergeSortHelper(arr, mid + 1, right, comp);
    mergeArrays(arr, left, mid, right, comp);
}

template <typename T, typename Compare>
static void mergeSort(std::vector<T>& arr, Compare comp) {
    if (arr.size() <= 1) return;
    mergeSortHelper(arr, 0, static_cast<int>(arr.size()) - 1, comp);
}

// ==================== 2. 0/1 Knapsack DP ====================
struct KnapsackResult {
    std::vector<Order> selected;
    int totalProfit = 0;
    int totalResource = 0;
};

static KnapsackResult knapsackDP(const std::vector<Order>& orders, int capacity) {
    KnapsackResult res;
    if (orders.empty() || capacity <= 0) {
        return res;
    }

    int n = static_cast<int>(orders.size());
    std::vector<std::vector<int>> dp(n + 1, std::vector<int>(capacity + 1, 0));

    for (int i = 1; i <= n; ++i) {
        int w = orders[i - 1].resource;
        int p = orders[i - 1].profit;
        for (int c = 0; c <= capacity; ++c) {
            if (w <= c) {
                dp[i][c] = std::max(dp[i - 1][c], dp[i - 1][c - w] + p);
            } else {
                dp[i][c] = dp[i - 1][c];
            }
        }
    }

    int c = capacity;
    for (int i = n; i >= 1; --i) {
        if (dp[i][c] != dp[i - 1][c]) {
            res.selected.push_back(orders[i - 1]);
            res.totalResource += orders[i - 1].resource;
            c -= orders[i - 1].resource;
        }
    }

    std::reverse(res.selected.begin(), res.selected.end());
    res.totalProfit = dp[n][capacity];
    return res;
}

// ==================== 3. Manual Max-Heap + Moore-Hodgson ====================
class OrderMaxHeap {
private:
    std::vector<Order> data;

    void siftUp(std::size_t idx) {
        while (idx > 0) {
            std::size_t parent = (idx - 1) / 2;
            if (data[idx].processingTime > data[parent].processingTime) {
                std::swap(data[idx], data[parent]);
                idx = parent;
            } else {
                break;
            }
        }
    }

    void siftDown(std::size_t idx) {
        std::size_t n = data.size();
        while (true) {
            std::size_t largest = idx;
            std::size_t left = 2 * idx + 1;
            std::size_t right = 2 * idx + 2;
            if (left < n && data[left].processingTime > data[largest].processingTime) {
                largest = left;
            }
            if (right < n && data[right].processingTime > data[largest].processingTime) {
                largest = right;
            }
            if (largest == idx) break;
            std::swap(data[idx], data[largest]);
            idx = largest;
        }
    }

public:
    bool empty() const { return data.empty(); }

    void push(const Order& o) {
        data.push_back(o);
        siftUp(data.size() - 1);
    }

    Order pop() {
        if (data.empty()) {
            throw std::runtime_error("OrderMaxHeap::pop() called on an empty heap.");
        }
        Order top = data.front();
        data.front() = data.back();
        data.pop_back();
        if (!data.empty()) {
            siftDown(0);
        }
        return top;
    }

    std::vector<Order> items() const { return data; }
};

struct ScheduleItem {
    std::string orderId;
    int startTime = 0;
    int endTime = 0;
    std::string status;
};

struct ScheduleResult {
    std::vector<ScheduleItem> schedule;
    std::vector<Order> onTime;
    std::vector<Order> late;
};

static ScheduleResult mooreHodgsonSchedule(std::vector<Order> orders) {
    ScheduleResult res;
    if (orders.empty()) return res;

    // Sort by earliest deadline first (EDF)
    mergeSort(orders, [](const Order& a, const Order& b) {
        return a.deadline < b.deadline;
    });

    OrderMaxHeap maxHeap;
    int currentTime = 0;

    for (const auto& order : orders) {
        maxHeap.push(order);
        currentTime += order.processingTime;
        if (currentTime > order.deadline) {
            Order longest = maxHeap.pop();
            currentTime -= longest.processingTime;
            res.late.push_back(longest);
        }
    }

    res.onTime = maxHeap.items();
    mergeSort(res.onTime, [](const Order& a, const Order& b) {
        return a.deadline < b.deadline;
    });

    int t = 0;
    for (const auto& o : res.onTime) {
        res.schedule.push_back({o.id, t, t + o.processingTime, "On-Time"});
        t += o.processingTime;
    }
    for (const auto& o : res.late) {
        res.schedule.push_back({o.id, t, t + o.processingTime, "Late"});
        t += o.processingTime;
    }

    return res;
}

// ==================== 4. Manual Min-Heap + Huffman Coding ====================
struct HuffmanNode {
    char ch = '\0';
    int freq = 0;
    HuffmanNode* left = nullptr;
    HuffmanNode* right = nullptr;

    HuffmanNode(char c, int f) : ch(c), freq(f) {}
    HuffmanNode(int f, HuffmanNode* l, HuffmanNode* r) : ch('\0'), freq(f), left(l), right(r) {}
};

static void freeHuffmanTree(HuffmanNode* node) {
    if (!node) return;
    freeHuffmanTree(node->left);
    freeHuffmanTree(node->right);
    delete node;
}

class HuffmanMinHeap {
private:
    std::vector<HuffmanNode*> data;

    void siftUp(std::size_t idx) {
        while (idx > 0) {
            std::size_t parent = (idx - 1) / 2;
            if (data[idx]->freq < data[parent]->freq) {
                std::swap(data[idx], data[parent]);
                idx = parent;
            } else {
                break;
            }
        }
    }

    void siftDown(std::size_t idx) {
        std::size_t n = data.size();
        while (true) {
            std::size_t smallest = idx;
            std::size_t left = 2 * idx + 1;
            std::size_t right = 2 * idx + 2;
            if (left < n && data[left]->freq < data[smallest]->freq) {
                smallest = left;
            }
            if (right < n && data[right]->freq < data[smallest]->freq) {
                smallest = right;
            }
            if (smallest == idx) break;
            std::swap(data[idx], data[smallest]);
            idx = smallest;
        }
    }

public:
    bool empty() const { return data.empty(); }
    std::size_t size() const { return data.size(); }

    void push(HuffmanNode* node) {
        data.push_back(node);
        siftUp(data.size() - 1);
    }

    HuffmanNode* pop() {
        if (data.empty()) {
            throw std::runtime_error("HuffmanMinHeap::pop() called on an empty heap.");
        }
        HuffmanNode* top = data.front();
        data.front() = data.back();
        data.pop_back();
        if (!data.empty()) {
            siftDown(0);
        }
        return top;
    }
};

static void generateHuffmanCodes(HuffmanNode* node, const std::string& prefix, std::map<char, std::string>& codes) {
    if (!node) return;
    if (!node->left && !node->right) {
        codes[node->ch] = prefix.empty() ? "0" : prefix;
        return;
    }
    generateHuffmanCodes(node->left, prefix + "0", codes);
    generateHuffmanCodes(node->right, prefix + "1", codes);
}

static HuffmanNode* buildHuffmanTree(const std::string& text) {
    if (text.empty()) {
        return nullptr;
    }

    std::map<char, int> freq;
    for (char ch : text) {
        ++freq[ch];
    }

    HuffmanMinHeap heap;
    for (const auto& kv : freq) {
        heap.push(new HuffmanNode(kv.first, kv.second));
    }

    if (heap.size() == 1) {
        return heap.pop();
    }

    while (heap.size() > 1) {
        HuffmanNode* left = heap.pop();
        HuffmanNode* right = heap.pop();
        heap.push(new HuffmanNode(left->freq + right->freq, left, right));
    }

    return heap.pop();
}

static std::string huffmanEncode(const std::string& text, const std::map<char, std::string>& codes) {
    std::string bits;
    for (char ch : text) {
        auto it = codes.find(ch);
        if (it == codes.end()) {
            throw std::runtime_error("Character missing from Huffman code table.");
        }
        bits += it->second;
    }
    return bits;
}

static std::string huffmanDecode(const std::string& bits, HuffmanNode* root) {
    if (bits.empty()) {
        return "";
    }
    if (!root) {
        throw std::runtime_error("Cannot decode non-empty bitstream with null Huffman root.");
    }
    // Single unique character tree
    if (!root->left && !root->right) {
        for (char b : bits) {
            if (b != '0' && b != '1') {
                throw std::runtime_error("Invalid bit character in Huffman bitstream.");
            }
        }
        return std::string(bits.size(), root->ch);
    }

    std::string decoded;
    HuffmanNode* curr = root;
    for (char b : bits) {
        if (b == '0') {
            curr = curr->left;
        } else if (b == '1') {
            curr = curr->right;
        } else {
            throw std::runtime_error("Invalid bit character in Huffman bitstream.");
        }

        if (!curr) {
            throw std::runtime_error("Invalid Huffman bitstream path (null node reached).");
        }

        if (!curr->left && !curr->right) {
            decoded.push_back(curr->ch);
            curr = root;
        }
    }

    if (curr != root) {
        throw std::runtime_error("Incomplete or truncated Huffman bitstream.");
    }
    return decoded;
}

// ==================== Main Pipeline ====================
int main(int argc, char* argv[]) {
    std::string csvPath = (argc >= 2) ? argv[1] : "orders.csv";
    int resourceCapacity = (argc >= 3) ? std::stoi(argv[2]) : 20;

    std::vector<Order> orders = loadOrdersFromCSV(csvPath);
    if (orders.empty()) {
        std::cerr << "Error: No valid orders loaded from " << csvPath << '\n';
        return 1;
    }

    // 1. Combined manual stable Merge Sort
    mergeSort(orders, combinedCompare);

    // 2. 0/1 Knapsack DP
    KnapsackResult kRes = knapsackDP(orders, resourceCapacity);

    // 3. Moore-Hodgson scheduling with manual Max-Heap
    ScheduleResult sRes = mooreHodgsonSchedule(kRes.selected);

    // 4. Build final report text
    std::ostringstream seqStream;
    for (std::size_t i = 0; i < sRes.schedule.size(); ++i) {
        if (i > 0) seqStream << " -> ";
        seqStream << sRes.schedule[i].orderId;
    }

    std::ostringstream reportStream;
    reportStream << "Total Orders: " << orders.size() << '\n'
                 << "Selected Orders: " << kRes.selected.size() << '\n'
                 << "On-Time Orders: " << sRes.onTime.size() << '\n'
                 << "Late Orders: " << sRes.late.size() << '\n'
                 << "Total Profit: " << kRes.totalProfit << '\n'
                 << "Total Resource Used: " << kRes.totalResource << '/' << resourceCapacity << '\n'
                 << "Processing Order: " << seqStream.str() << '\n';
    std::string reportText = reportStream.str();

    // 5. Huffman encoding & explicit runtime decode verification
    HuffmanNode* root = nullptr;
    std::string encodedBits;
    bool decodeOk = true;
    try {
        if (!reportText.empty()) {
            root = buildHuffmanTree(reportText);
            std::map<char, std::string> codes;
            generateHuffmanCodes(root, "", codes);
            encodedBits = huffmanEncode(reportText, codes);
            std::string decoded = huffmanDecode(encodedBits, root);
            if (decoded != reportText) {
                decodeOk = false;
            }
        }
    } catch (const std::exception& e) {
        std::cerr << "Huffman error: " << e.what() << '\n';
        freeHuffmanTree(root);
        return 1;
    }
    freeHuffmanTree(root);

    if (!decodeOk) {
        std::cerr << "Decode verification FAILED: reconstructed text does not match original report.\n";
        return 1;
    }

    // Write ASCII bitstring to compressed_report_cpp.txt so it does not overwrite
    // the Python pipeline's self-contained binary compressed_report.huff file.
    const std::string outputPath = "compressed_report_cpp.txt";
    std::ofstream outFile(outputPath);
    if (!outFile.is_open()) {
        std::cerr << "Error: Could not write output file: " << outputPath << '\n';
        return 1;
    }
    outFile << encodedBits;
    outFile.close();

    std::size_t originalBits = reportText.size() * 8;
    std::size_t compressedBits = encodedBits.size();
    double reductionPct = originalBits > 0
        ? (static_cast<double>(static_cast<long long>(originalBits) - static_cast<long long>(compressedBits)) / static_cast<double>(originalBits)) * 100.0
        : 0.0;

    std::cout << "=======================================================\n";
    std::cout << "   Final Report - Smart Order Processing System (C++)\n";
    std::cout << "=======================================================\n";
    std::cout << reportText;
    std::cout << "Size before compression (UTF-8 bytes): " << reportText.size()
              << " bytes (" << originalBits << " bits)\n";
    std::cout << "Encoded bitstream length (payload only): " << compressedBits
              << " bits (" << std::fixed << std::setprecision(2) << reductionPct << "% reduction)\n";
    std::cout << "Decode verification: PASS\n";
    std::cout << "ASCII bitstring saved to: " << outputPath
              << " (plain '0'/'1' text; does not overwrite binary compressed_report.huff)\n";
    std::cout << "=======================================================\n";

    return 0;
}
