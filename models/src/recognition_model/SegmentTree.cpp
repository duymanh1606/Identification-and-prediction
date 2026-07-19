#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <vector>
#include <algorithm>

namespace py = pybind11;

// Cấu trúc lưu trữ Sự kiện (cạnh trái/phải của hình chữ nhật)
struct Event {
    long long x;
    long long y1, y2;
    int type; // 1: Mở hộp (cạnh trái), -1: Đóng hộp (cạnh phải)

    // Sắp xếp các sự kiện theo trục X tăng dần
    bool operator<(const Event& other) const {
        return x < other.x;
    }
};

class SegmentTree {
private:
    int n;
    std::vector<int> cnt;       // Số lượng hộp đang che phủ đoạn này
    std::vector<long long> len; // Tổng độ dài Y đang được che phủ
    const std::vector<long long>& y_vals;

    void update(int node, int l, int r, int ql, int qr, int val) {
        // Nằm ngoài khoảng
        if (l > qr || r < ql) return;
        
        // Nằm hoàn toàn trong khoảng
        if (ql <= l && r <= qr) {
            cnt[node] += val;
        } else {
            // Cắt đôi cây để duyệt tiếp
            int mid = l + (r - l) / 2;
            update(node * 2, l, mid, ql, qr, val);
            update(node * 2 + 1, mid + 1, r, ql, qr, val);
        }

        // Cập nhật lại len[node] dựa trên cnt
        if (cnt[node] > 0) {
            // Nếu có ít nhất 1 hộp phủ lên, độ dài phủ bằng toàn bộ khoảng Y này
            len[node] = y_vals[r + 1] - y_vals[l];
        } else {
            // Nếu không bị phủ trực tiếp, lấy tổng từ 2 nút con
            if (l == r) {
                len[node] = 0; // Nút lá không có con
            } else {
                len[node] = len[node * 2] + len[node * 2 + 1];
            }
        }
    }

public:
    SegmentTree(int n, const std::vector<long long>& y_vals) : n(n), y_vals(y_vals) {
        cnt.assign(4 * n + 1, 0);
        len.assign(4 * n + 1, 0);
    }

    void update(int ql, int qr, int val) {
        if (ql > qr) return;
        update(1, 0, n - 1, ql, qr, val);
    }

    // Lấy tổng độ dài Y đang được che phủ trên toàn bộ cây
    long long get_covered_length() {
        return len[1];
    }
};

// Hàm chính để Python gọi
long long calculate_total_area(const std::vector<std::vector<long long>>& boxes) {
    if (boxes.empty()) return 0;

    std::vector<long long> y_vals;
    std::vector<Event> events;

    // 1. Chuyển hộp thành Sự kiện và thu thập tất cả tọa độ Y
    for (const auto& box : boxes) {
        long long x1 = box[0], y1 = box[1], x2 = box[2], y2 = box[3];
        
        // Bỏ qua các hộp không hợp lệ
        if (x1 >= x2 || y1 >= y2) continue; 
        
        y_vals.push_back(y1);
        y_vals.push_back(y2);
        
        // Thêm 2 cạnh dọc của hộp
        events.push_back({x1, y1, y2, 1});  // Cạnh trái
        events.push_back({x2, y1, y2, -1}); // Cạnh phải
    }

    // 2. Sắp xếp và nén tọa độ Y (loại bỏ trùng lặp)
    std::sort(y_vals.begin(), y_vals.end());
    y_vals.erase(std::unique(y_vals.begin(), y_vals.end()), y_vals.end());

    // 3. Sắp xếp các sự kiện quét theo X
    std::sort(events.begin(), events.end());

    if (y_vals.size() < 2) return 0;

    // Segment Tree quản lý (số lượng tọa độ Y) - 1 khoảng Y
    SegmentTree tree(y_vals.size() - 1, y_vals);
    
    long long total_area = 0;
    long long prev_x = events[0].x;

    // 4. Đường quét chạy từ trái sang phải
    for (const auto& ev : events) {
        // Diện tích = (X_hiện_tại - X_trước) * (tổng độ dài Y đang được phủ)
        total_area += (ev.x - prev_x) * tree.get_covered_length();

        // Tìm chỉ số của y1, y2 trong mảng y_vals đã nén
        auto it1 = std::lower_bound(y_vals.begin(), y_vals.end(), ev.y1);
        auto it2 = std::lower_bound(y_vals.begin(), y_vals.end(), ev.y2);
        int ql = std::distance(y_vals.begin(), it1);
        int qr = std::distance(y_vals.begin(), it2) - 1; // Khoảng cập nhật là [ql, qr]

        // Cập nhật trạng thái che phủ trên cây
        tree.update(ql, qr, ev.type);
        
        // Cập nhật X_trước
        prev_x = ev.x;
    }

    return total_area;
}

// --- KHỐI EXPORT SANG PYTHON BẰNG PYBIND11 ---
PYBIND11_MODULE(box_area_module, m) {
    m.doc() = "Module tinh tong dien tich cua cac hop (Union of Rectangles)";

    m.def("calculate_total_area", &calculate_total_area, 
          "Tinh tong dien tich cua tap hop cac hinh chu nhat (bao gom phan giao nhau)",
          py::arg("boxes"));
}