# Đường đi ngắn nhất có trọng số — Dijkstra

## 1. Ý nghĩa

BFS tìm đường ít **bước** nhất, nhưng ngoài đời các con đường **dài ngắn khác nhau**: đường A→B dài 2 km, A→C dài 7 km. Đường đi qua nhiều đoạn ngắn có thể tốt hơn một đoạn dài. Khi cạnh có **trọng số không âm** khác nhau, ta dùng **Dijkstra**.

Ý tưởng: giống loang BFS nhưng luôn mở rộng đỉnh **gần nguồn nhất** trước. Đỉnh gần nhất trong số chưa chốt thì khoảng cách của nó đã **chắc chắn đúng** (vì mọi đường khác đều phải đi qua một đỉnh xa hơn, mà trọng số không âm nên không thể ngắn hơn).

## 2. Kiến thức cốt lõi

- `dist[v]` = khoảng cách ngắn nhất **tạm thời** từ nguồn s tới v. Ban đầu `dist[s] = 0`, các đỉnh khác = ∞.
- Hàng đợi ưu tiên `pq` chứa các cặp (dist, đỉnh), luôn lấy ra cặp có dist **nhỏ nhất**.
- Lặp: lấy (d, u) nhỏ nhất. Nếu `d > dist[u]` thì đây là bản ghi **cũ** → bỏ qua. Ngược lại, **nới lỏng** mọi cạnh (u, v, w): nếu `dist[u] + w < dist[v]` thì cập nhật `dist[v]` và đẩy (dist[v], v) vào pq.
- Độ phức tạp **O((n + m) log n)**.
- Trọng số **âm** → Dijkstra sai (dùng Bellman-Ford). Mọi cạnh cùng trọng số → BFS là đủ, nhanh hơn.

[[SIM:dijkstra]]

**Truy vết đường đi:** lưu `trace[v] = u` mỗi khi cập nhật dist[v] qua u. Đi ngược từ đích theo trace về nguồn rồi đảo lại.

## 3. Dấu hiệu nhận biết trong đề

- Đồ thị / bản đồ có **độ dài, thời gian, chi phí** trên mỗi con đường, hỏi **ngắn nhất / rẻ nhất / nhanh nhất**.
- "n thành phố, m con đường hai chiều, con đường i dài wᵢ".
- Lưới mà mỗi ô có **chi phí đi vào khác nhau** → Dijkstra trên lưới.
- Cạnh chỉ có trọng số **0 hoặc 1** → BFS 0-1 dùng deque (nhanh hơn Dijkstra).
- Mọi cạnh cùng độ dài → dùng BFS, không cần Dijkstra.

## 4. Độ phức tạp: so sánh với cách trâu

| Cách | Độ phức tạp | n = 10⁵, m = 2·10⁵ |
|---|---|---|
| Thử mọi đường đi (quay lui) | hàm mũ | không thể |
| Dijkstra "mảng" (tìm min bằng vòng for) | O(n²) | 10¹⁰ → TLE |
| Floyd (mọi cặp đỉnh) | O(n³) | chỉ dùng khi n ≤ 400 |
| **Dijkstra + priority_queue** | O((n + m) log n) | ~ 5·10⁶ → tức thì |

## 5. Mô phỏng tương tác

Bản đồ lưới có chi phí: đi vào mỗi ô tốn số ghi trên ô. So sánh với BFS (đếm bước) để thấy vì sao cần Dijkstra.

[[SIM:gridcost]]

## 6. Code C++ mẫu

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<vector<pair<int, long long>>> adj(n + 1);
    for (int i = 0; i < m; i++) {
        int u, v;
        long long w;
        cin >> u >> v >> w;
        adj[u].push_back({v, w});
        adj[v].push_back({u, w});         // đường hai chiều
    }
    const long long INF = LLONG_MAX / 4;
    vector<long long> dist(n + 1, INF);
    // greater<> để lấy dist NHỎ nhất trước (mặc định priority_queue lấy lớn nhất)
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<pair<long long, int>>> pq;
    dist[1] = 0;
    pq.push({0, 1});
    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        if (d > dist[u]) continue;        // bản ghi cũ, u đã được chốt với dist nhỏ hơn
        for (auto [v, w] : adj[u])
            if (dist[u] + w < dist[v]) {
                dist[v] = dist[u] + w;
                pq.push({dist[v], v});
            }
    }
    cout << (dist[n] == INF ? -1 : dist[n]) << '\n';
    return 0;
}
```

## 7. Lỗi hay gặp

- Dùng `priority_queue` mặc định (lấy **lớn nhất**) → sai. Cần `greater<>` hoặc đẩy `-dist`.
- Thiếu dòng `if (d > dist[u]) continue;` → vẫn đúng nhưng có thể chậm gấp nhiều lần.
- `INF` quá nhỏ (ví dụ 1e9 khi đường dài tới 10¹⁴) hoặc `INF + w` bị tràn số.
- Dùng `int` cho dist khi tổng độ dài vượt 2·10⁹.
- Đồ thị vô hướng nhưng chỉ thêm cạnh một chiều.
- Áp dụng cho đồ thị có trọng số âm.

## 8. Bài tập

Chưa có bài tập riêng cho chủ đề này. Hãy tải đề dạng "đường đi ngắn nhất có trọng số" lên trang [Tạo đề từ PDF/ảnh](upload.html) để luyện.

[[PROBLEMS]]
