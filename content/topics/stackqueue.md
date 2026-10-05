# Stack, queue, deque & ngăn xếp đơn điệu

## 1. Ý nghĩa

**Ngăn xếp (stack)** giống chồng đĩa: đặt vào trên cùng, lấy ra cũng từ trên cùng (*vào sau ra trước* — LIFO). **Hàng đợi (queue)** giống xếp hàng mua vé: vào cuối hàng, ra ở đầu hàng (*vào trước ra trước* — FIFO). **Deque** là hàng đợi hai đầu: thêm/bớt được ở cả hai phía.

Ba cấu trúc này đơn giản nhưng là "động cơ" của nhiều thuật toán: BFS dùng **queue**, DFS khử đệ quy dùng **stack**, kiểm tra **dãy ngoặc** dùng stack, và kỹ thuật **ngăn xếp đơn điệu** giải trong O(n) những bài tưởng như phải O(n²): *"phần tử gần nhất bên phải lớn hơn"*, *"hình chữ nhật lớn nhất trong biểu đồ cột"*.

## 2. Kiến thức cốt lõi

| Cấu trúc | C++ | Thêm | Lấy / xem | Xóa |
|---|---|---|---|---|
| Stack | `stack<int> st;` hoặc `vector<int>` | `st.push(x)` | `st.top()` | `st.pop()` |
| Queue | `queue<int> q;` | `q.push(x)` | `q.front()` | `q.pop()` |
| Deque | `deque<int> d;` | `push_front / push_back` | `front() / back()` | `pop_front / pop_back` |

Mọi thao tác đều **O(1)**. Luôn kiểm tra `empty()` trước khi `top()/front()/pop()`.

**Ngăn xếp đơn điệu.** Bài: với mỗi i, tìm phần tử gần nhất bên phải lớn hơn a[i].
- Duyệt i từ trái sang phải, stack chứa các chỉ số **đang chờ đáp án**, giá trị **giảm dần** từ đáy lên đỉnh.
- Gặp a[i]: chừng nào đỉnh có giá trị **nhỏ hơn** a[i] thì a[i] chính là đáp án của đỉnh → ghi đáp án, pop.
- Push i vào stack.
- Mỗi chỉ số vào stack 1 lần, ra tối đa 1 lần → tổng **O(n)** dù có vòng while lồng trong for.

[[SIM:monostack]]

**Deque cửa sổ trượt (min/max trên mọi đoạn độ dài k).** Deque chứa chỉ số với giá trị tăng dần; bỏ ở đầu các chỉ số đã ra khỏi cửa sổ, bỏ ở cuối các chỉ số có giá trị ≥ phần tử mới. Phần tử đầu deque luôn là min của cửa sổ → O(n).

## 3. Dấu hiệu nhận biết trong đề

- "phần tử **gần nhất** bên trái/phải **lớn hơn / nhỏ hơn**", "người cao hơn **đầu tiên**", "tòa nhà nhìn thấy được" → **ngăn xếp đơn điệu**.
- "**dãy ngoặc** đúng", "biểu thức", "xóa cặp ký tự kề nhau giống nhau" → **stack**.
- "hình chữ nhật lớn nhất trong **biểu đồ cột (histogram)**" → stack đơn điệu tìm biên trái/phải.
- "min/max của mọi đoạn **liên tiếp độ dài k**" → **deque**.
- "xử lý theo **thứ tự đến**", "loang theo lớp", "đường đi ngắn nhất không trọng số" → **queue** (BFS).

## 4. Độ phức tạp: so sánh với cách trâu

| Bài | Cách trâu | Stack / deque |
|---|---|---|
| Phần tử lớn hơn gần nhất bên phải | quét sang phải từ mỗi i: O(n²) | O(n) |
| Min mọi cửa sổ độ dài k | O(n·k) | O(n) |
| Hình chữ nhật lớn nhất histogram | O(n²) | O(n) |
| Kiểm tra dãy ngoặc | xóa cặp "()" lặp lại: O(n²) | O(n) |

Với n = 10⁶: O(n²) = 10¹² phép tính (hàng giờ), O(n) = 10⁶ (tức thì).

## 5. Mô phỏng tương tác

Kiểm tra dãy ngoặc bằng stack: mở ngoặc thì push, đóng ngoặc thì đỉnh phải là ngoặc mở **cùng loại**.

[[SIM:brackets]]

## 6. Code C++ mẫu

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n), ans(n, -1);
    for (auto &x : a) cin >> x;
    vector<int> st;                       // chỉ số, giá trị giảm dần từ đáy lên đỉnh
    for (int i = 0; i < n; i++) {
        while (!st.empty() && a[st.back()] < a[i]) {
            ans[st.back()] = a[i];        // a[i] là phần tử lớn hơn gần nhất của đỉnh
            st.pop_back();
        }
        st.push_back(i);
    }
    for (int i = 0; i < n; i++) cout << ans[i] << ' ';
    cout << '\n';
    return 0;
}
```

## 7. Lỗi hay gặp

- Gọi `st.top()` / `st.back()` khi stack **rỗng** → RE. Luôn kiểm tra `!st.empty()` trước.
- Lưu **giá trị** thay vì **chỉ số** trong stack, đến lúc cần vị trí hoặc khoảng cách thì không có.
- Nhầm `<` với `<=` khi có giá trị bằng nhau: đọc kỹ đề hỏi "lớn hơn" hay "lớn hơn hoặc bằng".
- Dãy ngoặc: quên kiểm tra stack còn **dư** ngoặc mở ở cuối.
- Dùng `std::stack` rồi muốn duyệt các phần tử bên trong: không duyệt được, nên dùng `vector`.

## 8. Bài tập

Chưa có bài tập riêng cho chủ đề này. Hãy tải đề có dạng "phần tử gần nhất lớn hơn" lên trang [Tạo đề từ PDF/ảnh](upload.html) để luyện.

[[PROBLEMS]]
