# Nhận diện dạng bài: dấu hiệu → thuật toán

## 1. Ý nghĩa

Trong phòng thi, phần khó nhất thường **không phải là code** mà là trả lời câu hỏi: *"Bài này dùng thuật toán gì?"*. Người giỏi không đoán mò. Họ đọc đề để tìm **dấu hiệu** (những cụm từ, những giới hạn đặc trưng), rồi ghép dấu hiệu với thuật toán đã học.

Chủ đề này gom lại toàn bộ các dấu hiệu của cả khóa học vào **một bảng tra**, kèm **lý do** vì sao dấu hiệu đó dẫn tới thuật toán đó. Ở mục 5 có công cụ để bạn **dán một đề bất kỳ** và xem máy nhận ra những dấu hiệu gì.

> [!TIP]
> Quy trình 4 bước khi đọc đề: **(1)** đọc giới hạn n → biết độ phức tạp cần đạt. **(2)** tìm cụm từ khóa → các ứng viên thuật toán. **(3)** kiểm tra tính chất (đơn điệu? cộng dồn được? chỉ đi một chiều?). **(4)** viết trâu lấy subtask nhỏ trước, rồi mới tối ưu.

## 2. Kiến thức cốt lõi

**Bước 1 — Đọc giới hạn, suy ra độ phức tạp.** Máy chấm làm được khoảng **10⁸ phép tính đơn giản mỗi giây**. Thay n lớn nhất vào độ phức tạp, nếu ra quá 10⁸ thì cách đó sẽ TLE.

| Giới hạn lớn nhất | Độ phức tạp tối đa | Thuật toán thường gặp |
|---|---|---|
| n ≤ 10–11 | O(n!) | thử mọi hoán vị, quay lui |
| n ≤ 20 | O(2ⁿ · n) | duyệt tập con, QHĐ bitmask |
| n ≤ 500 | O(n³) | 3 vòng for, QHĐ đoạn, Floyd |
| n ≤ 5000 | O(n²) | 2 vòng for, QHĐ 2 chiều (LCS, cái túi) |
| n ≤ 10⁵ – 10⁶ | O(n log n) / O(n) | sort, nhị phân, prefix sum, two pointers, BFS, Dijkstra, DSU, Fenwick |
| n ≤ 10⁷ – 10⁸ | O(n) | một vòng for, sàng, mảng đếm |
| n ≤ 10⁹ – 10¹⁸ | O(√n), O(log n), O(1) | công thức, duyệt ước tới √n, lũy thừa nhanh, nhị phân |

**Bước 2 — Ghép cụm từ khóa với thuật toán.** Bảng đầy đủ ở mục 3 (lấy từ chính kho dữ liệu mà website dùng để phân tích đề tải lên).

**Bước 3 — Kiểm tra tính chất.** Cùng một cụm từ có thể dẫn tới nhiều thuật toán, nên cần kiểm tra thêm:
- Dãy **toàn số dương**? → cửa sổ trượt dùng được. Có **số âm**? → phải dùng prefix + map.
- Hàm kiểm tra **đơn điệu** (x được thì x+1 cũng được)? → nhị phân kết quả.
- Chỉ đi **phải / xuống**? → QHĐ lưới. Đi **4 hướng**? → BFS.
- Cạnh **cùng độ dài**? → BFS. Cạnh **khác độ dài**? → Dijkstra.
- Có **thay đổi** phần tử giữa các truy vấn? → không dùng prefix tĩnh được, cần Fenwick.

## 3. Dấu hiệu nhận biết trong đề

Bảng dưới đây được tạo tự động từ kho dấu hiệu của website. Mỗi thẻ gồm dấu hiệu, thuật toán, độ phức tạp và lý do.

[[SIM:patterns]]

## 4. Độ phức tạp: so sánh với cách trâu

| Dạng bài | Cách trâu | Cách tối ưu | Với n = 2·10⁵ |
|---|---|---|---|
| Tổng đoạn, q truy vấn | O(n·q) | prefix sum O(n + q) | 4·10¹⁰ → 4·10⁵ |
| Đếm đoạn tổng = K | O(n²) | prefix + map O(n log n) | 2·10¹⁰ → 3,6·10⁶ |
| Đoạn dài nhất tổng ≤ S | O(n²) | two pointers O(n) | 2·10¹⁰ → 4·10⁵ |
| Phần tử lớn hơn gần nhất | O(n²) | ngăn xếp đơn điệu O(n) | 2·10¹⁰ → 4·10⁵ |
| Nối & hỏi liên thông | BFS mỗi lần O(q·(n+m)) | DSU ≈ O(q) | 10¹⁰ → 2·10⁵ |

## 5. Mô phỏng tương tác

Dán một đề bài (hoặc chỉ vài câu quan trọng) vào ô dưới đây. Website sẽ tìm dấu hiệu, đọc giới hạn và gợi ý thuật toán cùng lý do. Đây cũng là bộ phân tích được dùng khi bạn **tải đề lên mà không bật AI**.

[[SIM:recognize]]

## 6. Code C++ mẫu

Khung "trâu" luôn nên viết đầu tiên: đúng với n nhỏ, dùng để lấy subtask và đối chiếu lời giải tối ưu.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    // Cách trâu: thử mọi đoạn [l, r] — O(n²), chắc chắn đúng
    long long best = LLONG_MIN;
    for (int l = 0; l < n; l++) {
        long long s = 0;
        for (int r = l; r < n; r++) {
            s += a[r];
            best = max(best, s);
        }
    }
    cout << best << '\n';
    return 0;
}
```

## 7. Lỗi hay gặp

- **Nhảy vào code ngay** khi chưa đọc giới hạn: viết O(n²) cho n = 10⁵ rồi mới phát hiện TLE.
- **Chỉ nhìn một từ khóa**: "đường đi ngắn nhất" nhưng cạnh có trọng số → BFS sai, phải Dijkstra.
- **Bỏ qua số âm**: dùng cửa sổ trượt cho dãy có số âm.
- **Quên subtask**: không nghĩ ra cách tối ưu thì vẫn phải nộp cách trâu để lấy điểm subtask nhỏ.
- **Không kiểm tra tham lam**: luôn thử phá tiêu chí tham lam bằng ví dụ nhỏ trước khi nộp.

## 8. Bài tập

Mỗi bài tập trên website đều có khung **Phân tích & gợi ý** dưới đề: tab *Dấu hiệu nhận biết* trích đúng câu trong đề, tab *Thuật toán & lý do* giải thích vì sao. Hãy luyện đoán thuật toán trước khi mở tab. Tải đề thi thật lên ở trang [Tạo đề từ PDF/ảnh](upload.html) để luyện thêm.

[[PROBLEMS]]
