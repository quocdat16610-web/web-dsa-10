# Cây Fenwick (BIT) — cập nhật & tổng đoạn O(log n)

## 1. Ý nghĩa

Prefix sum trả lời tổng đoạn trong O(1), nhưng chỉ khi dãy **không đổi**. Nếu đề cho xen kẽ *"đổi a[i] thành x"* và *"tính tổng [l, r]"*, mỗi lần đổi phải dựng lại prefix O(n) → quá chậm.

**Cây Fenwick** (Binary Indexed Tree — BIT) là một mảng `bit[1..n]` mà **cả hai** thao tác đều **O(log n)**:
- `update(i, v)`: cộng v vào a[i].
- `query(i)`: tổng a[1] + … + a[i]. Tổng đoạn [l, r] = query(r) − query(l − 1).

Code chỉ khoảng 10 dòng, rất đáng học cho các bài "vừa sửa vừa hỏi" và bài **đếm cặp nghịch thế**.

## 2. Kiến thức cốt lõi

Ký hiệu `lowbit(i) = i & -i` là giá trị của bit 1 thấp nhất của i (ví dụ lowbit(12) = lowbit(1100₂) = 4).

- `bit[i]` lưu tổng của đoạn **dài lowbit(i)** kết thúc tại i: a[i − lowbit(i) + 1 .. i].
- **query(i)**: cộng `bit[i]`, rồi nhảy `i -= lowbit(i)` (bỏ bit 1 thấp nhất), lặp tới khi i = 0. Mỗi bước bỏ 1 bit → tối đa log n bước.
- **update(i, v)**: cộng v vào `bit[i]`, rồi nhảy `i += lowbit(i)` tới khi i > n. Đó là các ô có đoạn quản lý **chứa** i.
- Fenwick đánh chỉ số **từ 1** (với i = 0 thì lowbit = 0, vòng lặp không bao giờ dừng).

[[SIM:fenwick]]

**Đếm cặp nghịch thế** (i < j, a[i] > a[j]): duyệt j từ trái sang phải, số nghịch thế mới = số phần tử **đã thêm** có giá trị > a[j] = (đã thêm) − query(a[j]); rồi update(a[j], 1). Giá trị lớn thì **nén tọa độ** (sort + lower_bound) trước. O(n log n).

## 3. Dấu hiệu nhận biết trong đề

- Truy vấn **hai loại** xen kẽ: "loại 1: thay đổi / cộng thêm vào phần tử", "loại 2: tính tổng đoạn".
- "đếm số cặp **(i < j) mà a[i] > a[j]**" (nghịch thế), "số phần tử đứng trước nhỏ hơn".
- Giống bài prefix sum nhưng dãy **thay đổi giữa chừng**.
- n, q tới 2·10⁵ – 10⁶ → cần O(log n) mỗi thao tác.
- Cần min/max đoạn có cập nhật → Fenwick không hợp, phải dùng **cây phân đoạn (segment tree)**.

## 4. Độ phức tạp: so sánh với cách trâu

| Cách | Cập nhật | Tổng đoạn | n, q = 2·10⁵ |
|---|---|---|---|
| Mảng thường | O(1) | O(n) | 4·10¹⁰ → TLE |
| Prefix sum, dựng lại khi sửa | O(n) | O(1) | 4·10¹⁰ → TLE |
| **Fenwick** | O(log n) | O(log n) | ~ 7·10⁶ → tức thì |
| Đếm nghịch thế bằng 2 vòng for | — | O(n²) | 2·10¹⁰ → TLE |
| Nghịch thế bằng Fenwick | — | O(n log n) | ~ 4·10⁶ |

## 5. Mô phỏng tương tác

Nhìn các ô `bit[i]` được đi qua khi cập nhật (đi lên) và khi hỏi tổng (đi xuống) ở mô phỏng phía trên: mỗi thao tác chỉ chạm khoảng log₂ n ô.

> [!NOTE]
> Bảng dưới đây cho thấy đoạn mà mỗi `bit[i]` quản lý với n = 8:
>
> | i | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
> |---|---|---|---|---|---|---|---|---|
> | lowbit(i) | 1 | 2 | 1 | 4 | 1 | 2 | 1 | 8 |
> | đoạn quản lý | [1,1] | [1,2] | [3,3] | [1,4] | [5,5] | [5,6] | [7,7] | [1,8] |

## 6. Code C++ mẫu

```cpp
#include <bits/stdc++.h>
using namespace std;

int n;
vector<long long> bit;

void update(int i, long long v) {         // a[i] += v
    for (; i <= n; i += i & -i) bit[i] += v;
}

long long query(int i) {                  // a[1] + ... + a[i]
    long long s = 0;
    for (; i > 0; i -= i & -i) s += bit[i];
    return s;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int q;
    cin >> n >> q;
    bit.assign(n + 1, 0);
    vector<long long> a(n + 1);
    for (int i = 1; i <= n; i++) { cin >> a[i]; update(i, a[i]); }
    while (q--) {
        int t;
        cin >> t;
        if (t == 1) {                     // gán a[i] = x
            int i; long long x;
            cin >> i >> x;
            update(i, x - a[i]);          // cộng phần chênh lệch
            a[i] = x;
        } else {                          // tổng [l, r]
            int l, r;
            cin >> l >> r;
            cout << query(r) - query(l - 1) << '\n';
        }
    }
    return 0;
}
```

## 7. Lỗi hay gặp

- Gọi `update(0, …)` hoặc dùng chỉ số từ 0 → vòng lặp vô hạn (0 & −0 = 0).
- Thao tác "gán" mà cộng thẳng x thay vì cộng **chênh lệch** `x − a[i]`, và quên cập nhật lại `a[i]`.
- Kích thước `bit` thiếu 1 ô (cần n + 1).
- Đếm nghịch thế với giá trị tới 10⁹ mà không **nén tọa độ** → mảng quá lớn.
- Tổng vượt int → dùng long long.

## 8. Bài tập

Chưa có bài tập riêng cho chủ đề này. Hãy tải đề dạng "vừa cập nhật vừa hỏi tổng" hoặc "đếm nghịch thế" lên trang [Tạo đề từ PDF/ảnh](upload.html) để luyện.

[[PROBLEMS]]
