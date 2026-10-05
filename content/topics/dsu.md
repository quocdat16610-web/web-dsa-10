# DSU — Disjoint Set Union (Union-Find)

## 1. Ý nghĩa

Tưởng tượng mỗi học sinh ban đầu là một nhóm riêng. Lần lượt có thông báo *"A và B là bạn"* thì hai nhóm của A và B **gộp lại**. Xen kẽ là câu hỏi *"C và D có cùng nhóm không?"*. Nếu mỗi lần hỏi lại chạy BFS/DFS thì quá chậm.

**DSU** quản lý các nhóm rời nhau với hai thao tác gần như **O(1)**:
- `find(x)`: tìm **đại diện** (gốc) của nhóm chứa x.
- `unite(a, b)`: gộp nhóm của a và nhóm của b.

Hai phần tử cùng nhóm ⇔ cùng đại diện.

## 2. Kiến thức cốt lõi

Mỗi nhóm là một **cây**, gốc là đại diện. Lưu `parent[x]` = cha của x; gốc có `parent[x] = x`.

- **find(x)**: đi theo `parent` tới gốc. **Nén đường đi (path compression)**: trong lúc đi, nối thẳng các đỉnh lên gần gốc → lần sau đi rất nhanh.
- **unite(a, b)**: tìm gốc ra = find(a), rb = find(b). Nếu khác nhau thì cho gốc **nhóm nhỏ** làm con của gốc **nhóm lớn** (**gộp theo kích thước**) → cây luôn thấp.
- Dùng cả hai kỹ thuật thì mỗi thao tác ≈ O(α(n)), với α(n) ≤ 4 cho mọi n thực tế, coi như O(1).

[[SIM:dsu]]

**Ứng dụng kinh điển:**
- Đếm số **thành phần liên thông** khi thêm dần cạnh: mỗi lần `unite` thành công thì số nhóm giảm 1.
- **Phát hiện chu trình** trong đồ thị vô hướng: thêm cạnh (u, v) mà find(u) == find(v) → tạo chu trình.
- **Cây khung nhỏ nhất (Kruskal)**: sort cạnh theo trọng số tăng dần, nhận cạnh nếu nối hai nhóm khác nhau.

## 3. Dấu hiệu nhận biết trong đề

- Các thao tác **nối / kết bạn / xây đường** xen kẽ với câu hỏi **"có cùng nhóm / có đi được tới nhau không"**.
- "đếm số nhóm / số vùng **sau mỗi** lần nối".
- "bạn của bạn cũng là bạn" (tính bắc cầu) → gộp nhóm.
- "chọn các cạnh có **tổng chi phí nhỏ nhất** để mọi đỉnh liên thông" → Kruskal + DSU.
- Chỉ **thêm** cạnh, không xóa. (Nếu có **xóa** cạnh thì DSU thường không dùng trực tiếp được; mẹo: xử lý ngược thời gian thành thêm cạnh.)

## 4. Độ phức tạp: so sánh với cách trâu

| Cách | Mỗi lần nối | Mỗi câu hỏi | n, q = 2·10⁵ |
|---|---|---|---|
| BFS lại sau mỗi câu hỏi | O(1) | O(n + m) | ~ 8·10¹⁰ → TLE |
| Gán nhãn nhóm, nối thì đổi nhãn cả nhóm | O(n) | O(1) | ~ 4·10¹⁰ → TLE |
| DSU (nén đường + gộp theo kích thước) | ≈ O(1) | ≈ O(1) | ~ 10⁶ → tức thì |

## 5. Mô phỏng tương tác

Kruskal: sắp các cạnh theo trọng số, lần lượt nhận cạnh nếu nó nối hai nhóm khác nhau.

[[SIM:kruskal]]

## 6. Code C++ mẫu

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> parent, sz;

int findRoot(int x) {
    while (parent[x] != x) {
        parent[x] = parent[parent[x]];    // nén đường đi (nhảy lên ông)
        x = parent[x];
    }
    return x;
}

bool unite(int a, int b) {
    a = findRoot(a);
    b = findRoot(b);
    if (a == b) return false;             // đã cùng nhóm
    if (sz[a] < sz[b]) swap(a, b);        // gộp nhóm nhỏ vào nhóm lớn
    parent[b] = a;
    sz[a] += sz[b];
    return true;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    parent.resize(n + 1);
    sz.assign(n + 1, 1);
    for (int i = 1; i <= n; i++) parent[i] = i;
    int groups = n;
    while (q--) {
        int t, u, v;
        cin >> t >> u >> v;
        if (t == 1) { if (unite(u, v)) groups--; }
        else cout << (findRoot(u) == findRoot(v) ? "YES" : "NO") << '\n';
    }
    cout << groups << '\n';
    return 0;
}
```

## 7. Lỗi hay gặp

- Quên khởi tạo `parent[i] = i` → find chạy vô hạn hoặc sai.
- Gộp **phần tử** thay vì gộp **gốc**: viết `parent[a] = b` mà không find trước.
- Không nén đường đi và không gộp theo kích thước → cây thành "đường thẳng" dài n, mỗi find O(n) → TLE.
- Viết find đệ quy trên cây rất sâu (trước khi nén) → tràn stack. Dùng vòng while như mẫu.
- So sánh `parent[u] == parent[v]` thay vì `find(u) == find(v)`.

## 8. Bài tập

Chưa có bài tập riêng cho chủ đề này. Hãy tải đề dạng "nối và hỏi liên thông" lên trang [Tạo đề từ PDF/ảnh](upload.html) để luyện.

[[PROBLEMS]]
