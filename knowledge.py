# -*- coding: utf-8 -*-
"""
Kho kiến thức "dấu hiệu nhận biết -> thuật toán" dùng chung cho:
  - phân tích đề tự động khi tải đề lên mà không có AI (importer.py),
  - khung "Phân tích & gợi ý" của mọi bài (kể cả 40 bài có sẵn),
  - trang chủ đề "Nhận diện dạng bài" (web đọc qua /api/knowledge).
Mỗi mẫu (PATTERNS) gồm: regex trên đề đã bỏ dấu + viết thường, thuật toán, lý do, độ phức tạp,
gợi ý theo 3 cấp, lỗi hay gặp, và khung code C++ có mốc [BƯỚC n] để tạo hướng dẫn từng bước.
"""
import re
import unicodedata

# ------------------------------------------------------------------ chuẩn hóa văn bản

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
SUB = str.maketrans("ᵢⱼₖₙₘ₀₁₂₃₄₅₆₇₈₉", "ijknm0123456789")


def unaccent_char(c):
    if c in "đĐ":
        return "d"
    d = unicodedata.normalize("NFD", c)
    return (d[0] if d else c).lower()


def norm(text):
    """Bỏ dấu + viết thường, GIỮ NGUYÊN độ dài để vị trí khớp được với văn bản gốc."""
    return "".join(unaccent_char(c) if len(unaccent_char(c)) == 1 else c for c in text)


# ------------------------------------------------------------------ bảng giới hạn n -> độ phức tạp

LIMITS = [
    {"max": 11, "cx": "O(n!)", "algo": "Thử mọi hoán vị (next_permutation) / quay lui",
     "why": "n ≤ 11 thì n! ≤ 4·10⁷ — thử hết mọi thứ tự vẫn kịp."},
    {"max": 22, "cx": "O(2ⁿ · n)", "algo": "Duyệt mọi tập con / QHĐ bitmask",
     "why": "n ≤ 20 thì 2ⁿ ≈ 10⁶ — mỗi tập con xử lý O(n) vẫn kịp 1 giây."},
    {"max": 500, "cx": "O(n³)", "algo": "3 vòng lặp lồng nhau, QHĐ đoạn, Floyd",
     "why": "n ≤ 500 thì n³ ≈ 1,25·10⁸ — vừa đủ 1 giây."},
    {"max": 5000, "cx": "O(n²)", "algo": "2 vòng for, QHĐ 2 chiều (LCS, LIS O(n²), cái túi)",
     "why": "n ≤ 5000 thì n² = 2,5·10⁷ — thoải mái."},
    {"max": 1000000, "cx": "O(n log n) hoặc O(n)", "algo": "Sort, nhị phân, prefix sum, two pointers, BFS, Dijkstra, DSU",
     "why": "n tới 10⁵–10⁶ thì O(n²) ≈ 10¹⁰–10¹² sẽ TLE; cần mỗi phần tử chỉ tốn log n hoặc O(1)."},
    {"max": 100000000, "cx": "O(n)", "algo": "Một vòng for duy nhất, sàng nguyên tố, mảng đếm",
     "why": "n tới 10⁷–10⁸: chỉ đủ thời gian duyệt mỗi phần tử một lần với thao tác rất nhẹ."},
    {"max": 10 ** 30, "cx": "O(√n), O(log n) hoặc O(1)", "algo": "Công thức toán, duyệt ước tới √n, lũy thừa nhanh, nhị phân",
     "why": "n tới 10⁹–10¹⁸ thì KHÔNG được duyệt từng số; phải dùng công thức, √n hoặc log n."},
]

# ------------------------------------------------------------------ khung code theo dạng bài

T_HEAD = """#include <bits/stdc++.h>
using namespace std;
"""

TEMPLATES = {
"prefix": r"""// [BƯỚC 1] Khung chương trình & đọc dãy
// > Đọc n, q và dãy a (đánh chỉ số từ 1 cho dễ dùng prefix).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> a(n + 1);
    for (int i = 1; i <= n; i++) cin >> a[i];
    // [BƯỚC 2] Dựng mảng cộng dồn
    // > p[i] = a[1] + ... + a[i]; p[0] = 0. Dựng một lần O(n).
    vector<long long> p(n + 1, 0);
    for (int i = 1; i <= n; i++) p[i] = p[i - 1] + a[i];
    // [BƯỚC 3] Trả lời mỗi truy vấn O(1)
    // > Tổng đoạn [l, r] = p[r] - p[l - 1].
    while (q--) {
        int l, r;
        cin >> l >> r;
        cout << p[r] - p[l - 1] << '\n';
    }
    return 0;
}
""",
"diff": r"""// [BƯỚC 1] Đọc dữ liệu
// > Đọc n phần tử ban đầu và m thao tác "cộng x vào đoạn [l, r]".
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<long long> a(n + 2, 0), d(n + 2, 0);
    for (int i = 1; i <= n; i++) cin >> a[i];
    // [BƯỚC 2] Ghi thao tác vào mảng hiệu
    // > Mỗi thao tác chỉ sửa 2 ô: d[l] += x (bắt đầu cộng), d[r + 1] -= x (hết cộng).
    while (m--) {
        int l, r;
        long long x;
        cin >> l >> r >> x;
        d[l] += x;
        d[r + 1] -= x;
    }
    // [BƯỚC 3] Cộng dồn mảng hiệu để ra giá trị cuối
    // > add là tổng các thao tác đang "có hiệu lực" tại vị trí i.
    long long add = 0;
    for (int i = 1; i <= n; i++) {
        add += d[i];
        cout << a[i] + add << ' ';
    }
    cout << '\n';
    return 0;
}
""",
"prefix2d": r"""// [BƯỚC 1] Đọc bảng
// > Đánh chỉ số từ 1 để hàng 0 / cột 0 của S bằng 0.
#include <bits/stdc++.h>
using namespace std;

long long S[1005][1005];

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, q;
    cin >> n >> m >> q;
    // [BƯỚC 2] Dựng prefix 2D
    // > S[i][j] = tổng hình chữ nhật (1,1)-(i,j) = a + trên + trái - chéo (bị cộng 2 lần).
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= m; j++) {
            long long x;
            cin >> x;
            S[i][j] = x + S[i - 1][j] + S[i][j - 1] - S[i - 1][j - 1];
        }
    // [BƯỚC 3] Trả lời truy vấn hình chữ nhật
    // > Bao hàm – loại trừ: lấy hình lớn, bỏ dải trên, bỏ dải trái, cộng lại góc bị bỏ 2 lần.
    while (q--) {
        int x1, y1, x2, y2;
        cin >> x1 >> y1 >> x2 >> y2;
        cout << S[x2][y2] - S[x1 - 1][y2] - S[x2][y1 - 1] + S[x1 - 1][y1 - 1] << '\n';
    }
    return 0;
}
""",
"prefix_map": r"""// [BƯỚC 1] Đọc dữ liệu
// > Bài đếm số đoạn con có tổng đúng bằng K (có thể có số âm).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long K;
    cin >> n >> K;
    // [BƯỚC 2] Chuẩn bị map đếm tổng tiền tố
    // > cnt[s] = số tiền tố đã gặp có tổng s. Tiền tố rỗng có tổng 0 nên cnt[0] = 1.
    map<long long, long long> cnt;
    cnt[0] = 1;
    long long p = 0, ans = 0;
    // [BƯỚC 3] Duyệt, đếm các vị trí bắt đầu hợp lệ
    // > Đoạn (l, r] có tổng K ⇔ p[l] = p[r] − K. Tra map trước rồi mới thêm p[r].
    for (int i = 0; i < n; i++) {
        long long x;
        cin >> x;
        p += x;
        ans += cnt[p - K];
        cnt[p]++;
    }
    cout << ans << '\n';
    return 0;
}
""",
"lower_bound": r"""// [BƯỚC 1] Đọc và sắp xếp
// > Nhị phân chỉ dùng được trên dãy đã sắp xếp.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    sort(a.begin(), a.end());
    // [BƯỚC 2] Trả lời truy vấn bằng lower_bound / upper_bound
    // > lower_bound(x) = vị trí đầu tiên ≥ x; upper_bound(y) = vị trí đầu tiên > y.
    while (q--) {
        long long x, y;
        cin >> x >> y;
        auto L = lower_bound(a.begin(), a.end(), x);
        auto R = upper_bound(a.begin(), a.end(), y);
        cout << (R - L) << '\n';
    }
    return 0;
}
""",
"bs_answer": r"""// [BƯỚC 1] Viết hàm kiểm tra ok(x)
// > ok(x) trả lời "đáp án x có làm được không?". Nó phải ĐƠN ĐIỆU: x làm được thì x lớn hơn cũng làm được.
#include <bits/stdc++.h>
using namespace std;

int n;
long long k;
vector<long long> a;

bool ok(long long x) {
    long long need = 0;                 // ví dụ: số máy cần nếu mỗi máy chịu tối đa x
    for (long long v : a) need += (v + x - 1) / x;
    return need <= k;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    cin >> n >> k;
    a.resize(n);
    for (auto &v : a) cin >> v;
    // [BƯỚC 2] Nhị phân trên đáp án
    // > lo luôn "không được", hi luôn "được". Thu hẹp tới khi hi = lo + 1, đáp án là hi.
    long long lo = 0, hi = 2000000000LL;
    while (hi - lo > 1) {
        long long mid = lo + (hi - lo) / 2;
        if (ok(mid)) hi = mid;
        else lo = mid;
    }
    // [BƯỚC 3] In đáp án
    // > hi là giá trị NHỎ NHẤT làm được.
    cout << hi << '\n';
    return 0;
}
""",
"window": r"""// [BƯỚC 1] Đọc dữ liệu
// > Bài tìm đoạn con liên tiếp dài nhất thỏa điều kiện (ví dụ tổng ≤ S, mọi số dương).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long S;
    cin >> n >> S;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    // [BƯỚC 2] Cửa sổ trượt hai con trỏ
    // > r tiến từng bước đưa a[r] vào; khi vi phạm thì l tiến để bỏ a[l] ra. Mỗi phần tử vào/ra 1 lần → O(n).
    int l = 0, best = 0;
    long long sum = 0;
    for (int r = 0; r < n; r++) {
        sum += a[r];
        while (sum > S) {
            sum -= a[l];
            l++;
        }
        // [BƯỚC 3] Cập nhật đáp án
        // > Cửa sổ [l, r] hiện hợp lệ, độ dài r - l + 1.
        best = max(best, r - l + 1);
    }
    cout << best << '\n';
    return 0;
}
""",
"pair_sum": r"""// [BƯỚC 1] Đọc và sắp xếp
// > Đếm số cặp i < j có a[i] + a[j] = X.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long X;
    cin >> n >> X;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    // [BƯỚC 2] Dùng map đếm các số đã gặp
    // > Với mỗi a[j], số cặp mới = số lần (X − a[j]) đã xuất hiện phía trước.
    map<long long, long long> cnt;
    long long ans = 0;
    for (int j = 0; j < n; j++) {
        ans += cnt[X - a[j]];
        cnt[a[j]]++;
    }
    // [BƯỚC 3] In kết quả
    // > Số cặp có thể tới n²/2 ≈ 2·10¹⁰ → phải dùng long long.
    cout << ans << '\n';
    return 0;
}
""",
"sieve": r"""// [BƯỚC 1] Khai báo mảng sàng
// > isPrime[i] = true nếu i nguyên tố. Khai báo toàn cục cho mảng lớn.
#include <bits/stdc++.h>
using namespace std;

const int MAXV = 10000000;
vector<bool> isPrime(MAXV + 1, true);

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // [BƯỚC 2] Sàng Eratosthenes
    // > Với mỗi i nguyên tố, gạch các bội i·i, i·i + i, ... Độ phức tạp O(n log log n).
    isPrime[0] = isPrime[1] = false;
    for (long long i = 2; i * i <= n; i++)
        if (isPrime[i])
            for (long long j = i * i; j <= n; j += i) isPrime[j] = false;
    // [BƯỚC 3] Dùng kết quả sàng
    // > Ví dụ: đếm số nguyên tố ≤ n.
    int cnt = 0;
    for (int i = 2; i <= n; i++)
        if (isPrime[i]) cnt++;
    cout << cnt << '\n';
    return 0;
}
""",
"gcd": r"""// [BƯỚC 1] Đọc dữ liệu
// > ƯCLN của cả dãy = gộp dần: g = gcd(g, a[i]).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // [BƯỚC 2] Gộp ƯCLN và BCNN
    // > lcm(a, b) = a / gcd(a, b) * b — chia TRƯỚC khi nhân để tránh tràn số.
    long long g = 0, l = 1;
    for (int i = 0; i < n; i++) {
        long long x;
        cin >> x;
        g = __gcd(g, x);
        l = l / __gcd(l, x) * x;
    }
    // [BƯỚC 3] In kết quả
    cout << g << ' ' << l << '\n';
    return 0;
}
""",
"divisors": r"""// [BƯỚC 1] Đọc n
// > n có thể tới 10¹² nên dùng long long.
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    // [BƯỚC 2] Duyệt ước tới căn n
    // > Ước đi theo cặp (d, n / d); một trong hai luôn ≤ √n.
    long long cnt = 0, sum = 0;
    for (long long d = 1; d * d <= n; d++) {
        if (n % d == 0) {
            cnt += (d == n / d) ? 1 : 2;
            sum += d;
            if (d != n / d) sum += n / d;
        }
    }
    // [BƯỚC 3] In kết quả
    cout << cnt << ' ' << sum << '\n';
    return 0;
}
""",
"modpow": r"""// [BƯỚC 1] Hàm lũy thừa nhanh
// > a^b = (a^(b/2))² (nhân thêm a nếu b lẻ) → O(log b). Luôn lấy % MOD sau mỗi phép nhân.
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007LL;

long long power(long long a, long long b) {
    long long r = 1;
    a %= MOD;
    while (b > 0) {
        if (b & 1) r = r * a % MOD;
        a = a * a % MOD;
        b >>= 1;
    }
    return r;
}

int main() {
    // [BƯỚC 2] Đọc và in
    // > Kết quả đã nằm trong [0, MOD).
    long long a, b;
    cin >> a >> b;
    cout << power(a, b) << '\n';
    return 0;
}
""",
"greedy_interval": r"""// [BƯỚC 1] Đọc các đoạn
// > Chọn nhiều đoạn không giao nhau nhất.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<pair<long long, long long>> seg(n);       // lưu (kết thúc, bắt đầu)
    for (auto &s : seg) cin >> s.second >> s.first;
    // [BƯỚC 2] Sắp xếp theo thời điểm kết thúc tăng dần
    // > Tham lam: đoạn kết thúc sớm nhất chừa nhiều chỗ nhất cho các đoạn sau.
    sort(seg.begin(), seg.end());
    // [BƯỚC 3] Duyệt và chọn
    // > Nhận đoạn nếu nó bắt đầu sau khi đoạn đã chọn gần nhất kết thúc.
    long long lastEnd = LLONG_MIN;
    int cnt = 0;
    for (auto &s : seg) {
        if (s.second >= lastEnd) {
            cnt++;
            lastEnd = s.first;
        }
    }
    cout << cnt << '\n';
    return 0;
}
""",
"kadane": r"""// [BƯỚC 1] Đọc dãy
// > Tìm đoạn con liên tiếp có tổng lớn nhất (có số âm).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // [BƯỚC 2] QHĐ Kadane
    // > cur = tổng lớn nhất của đoạn KẾT THÚC tại i: hoặc nối tiếp đoạn trước, hoặc bắt đầu lại từ a[i].
    long long cur = 0, best = LLONG_MIN;
    for (int i = 0; i < n; i++) {
        long long x;
        cin >> x;
        cur = max(cur + x, x);
        best = max(best, cur);
    }
    // [BƯỚC 3] In đáp án
    // > best khởi tạo LLONG_MIN (không phải 0) vì có thể mọi số đều âm.
    cout << best << '\n';
    return 0;
}
""",
"dp_count": r"""// [BƯỚC 1] Định nghĩa trạng thái
// > f[i] = số cách đi tới bậc i (mỗi lần bước 1 hoặc 2 bậc). Đếm cách → nhớ % MOD.
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007LL;

int main() {
    int n;
    cin >> n;
    vector<long long> f(n + 2, 0);
    // [BƯỚC 2] Cơ sở QHĐ
    // > Có 1 cách đứng ở bậc 0 (không làm gì).
    f[0] = 1;
    // [BƯỚC 3] Công thức truy hồi
    // > Tới bậc i từ bậc i − 1 hoặc i − 2: cộng số cách của hai trạng thái trước.
    for (int i = 1; i <= n; i++) {
        f[i] = f[i - 1];
        if (i >= 2) f[i] = (f[i] + f[i - 2]) % MOD;
    }
    cout << f[n] << '\n';
    return 0;
}
""",
"knapsack": r"""// [BƯỚC 1] Đọc đồ vật
// > Cái túi 0/1: mỗi món lấy hoặc không, tổng khối lượng ≤ W, tổng giá trị lớn nhất.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, W;
    cin >> n >> W;
    vector<int> w(n);
    vector<long long> v(n);
    for (int i = 0; i < n; i++) cin >> w[i] >> v[i];
    // [BƯỚC 2] Mảng QHĐ theo sức chứa
    // > dp[c] = giá trị lớn nhất với tổng khối lượng ≤ c.
    vector<long long> dp(W + 1, 0);
    // [BƯỚC 3] Duyệt từng món, sức chứa đi NGƯỢC
    // > Đi ngược để mỗi món chỉ được dùng 1 lần.
    for (int i = 0; i < n; i++)
        for (int c = W; c >= w[i]; c--)
            dp[c] = max(dp[c], dp[c - w[i]] + v[i]);
    cout << dp[W] << '\n';
    return 0;
}
""",
"lis": r"""// [BƯỚC 1] Đọc dãy
// > Dãy con tăng dài nhất (không cần liên tiếp).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    // [BƯỚC 2] Mảng tails
    // > tails[k] = phần tử cuối NHỎ NHẤT của một dãy con tăng độ dài k + 1.
    vector<long long> tails;
    // [BƯỚC 3] Đặt từng phần tử bằng lower_bound
    // > Thay phần tử đầu tiên ≥ x (tăng ngặt); nếu không có thì nối dài thêm. O(n log n).
    for (long long x : a) {
        auto it = lower_bound(tails.begin(), tails.end(), x);
        if (it == tails.end()) tails.push_back(x);
        else *it = x;
    }
    cout << tails.size() << '\n';
    return 0;
}
""",
"lcs": r"""// [BƯỚC 1] Đọc hai xâu
// > Xâu con chung dài nhất (không cần liên tiếp).
#include <bits/stdc++.h>
using namespace std;

int main() {
    string s, t;
    cin >> s >> t;
    int n = s.size(), m = t.size();
    // [BƯỚC 2] Bảng QHĐ
    // > f[i][j] = LCS của s[0..i) và t[0..j).
    vector<vector<int>> f(n + 1, vector<int>(m + 1, 0));
    // [BƯỚC 3] Công thức
    // > Ký tự bằng nhau thì nối thêm 1, khác thì bỏ bớt 1 ký tự ở một trong hai xâu.
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= m; j++) {
            if (s[i - 1] == t[j - 1]) f[i][j] = f[i - 1][j - 1] + 1;
            else f[i][j] = max(f[i - 1][j], f[i][j - 1]);
        }
    cout << f[n][m] << '\n';
    return 0;
}
""",
"grid_dp": r"""// [BƯỚC 1] Đọc lưới
// > Chỉ được đi sang phải hoặc xuống dưới → QHĐ theo thứ tự hàng, cột.
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007LL;

int main() {
    int n, m;
    cin >> n >> m;
    vector<string> g(n);
    for (auto &r : g) cin >> r;
    // [BƯỚC 2] Trạng thái và cơ sở
    // > f[i][j] = số đường đi từ (0,0) tới (i,j). Ô bị chặn có f = 0.
    vector<vector<long long>> f(n, vector<long long>(m, 0));
    if (g[0][0] == '.') f[0][0] = 1;
    // [BƯỚC 3] Truy hồi
    // > Tới (i,j) từ ô trên hoặc ô trái.
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) {
            if (g[i][j] == '#' || (i == 0 && j == 0)) continue;
            long long v = 0;
            if (i > 0) v += f[i - 1][j];
            if (j > 0) v += f[i][j - 1];
            f[i][j] = v % MOD;
        }
    cout << f[n - 1][m - 1] << '\n';
    return 0;
}
""",
"bfs_grid": r"""// [BƯỚC 1] Đọc lưới và tìm ô xuất phát
// > Đường đi ngắn nhất trên lưới, mỗi bước cost 1 → BFS.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<string> g(n);
    for (auto &r : g) cin >> r;
    int sx = 0, sy = 0, tx = n - 1, ty = m - 1;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) {
            if (g[i][j] == 'S') sx = i, sy = j;
            if (g[i][j] == 'T') tx = i, ty = j;
        }
    // [BƯỚC 2] Khởi tạo hàng đợi và mảng khoảng cách
    // > dist = -1 nghĩa là chưa thăm. Ô xuất phát dist = 0.
    vector<vector<int>> dist(n, vector<int>(m, -1));
    queue<pair<int, int>> q;
    dist[sx][sy] = 0;
    q.push({sx, sy});
    int dx[4] = {-1, 1, 0, 0}, dy[4] = {0, 0, -1, 1};
    // [BƯỚC 3] Loang BFS
    // > Lấy ô đầu hàng đợi, thử 4 hướng; ô hợp lệ chưa thăm thì dist = dist cũ + 1.
    while (!q.empty()) {
        auto [x, y] = q.front();
        q.pop();
        for (int k = 0; k < 4; k++) {
            int nx = x + dx[k], ny = y + dy[k];
            if (nx < 0 || ny < 0 || nx >= n || ny >= m) continue;
            if (g[nx][ny] == '#' || dist[nx][ny] != -1) continue;
            dist[nx][ny] = dist[x][y] + 1;
            q.push({nx, ny});
        }
    }
    cout << dist[tx][ty] << '\n';
    return 0;
}
""",
"components": r"""// [BƯỚC 1] Đọc lưới
// > Đếm số vùng (thành phần liên thông) các ô '.' kề cạnh.
#include <bits/stdc++.h>
using namespace std;

int n, m;
vector<string> g;
vector<vector<bool>> vis;

int main() {
    cin >> n >> m;
    g.resize(n);
    for (auto &r : g) cin >> r;
    vis.assign(n, vector<bool>(m, false));
    int dx[4] = {-1, 1, 0, 0}, dy[4] = {0, 0, -1, 1};
    int regions = 0;
    // [BƯỚC 2] Gặp ô chưa thăm thì mở vùng mới
    // > Mỗi lần bắt đầu loang từ một ô chưa thăm là thêm một vùng.
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) {
            if (g[i][j] != '.' || vis[i][j]) continue;
            regions++;
            // [BƯỚC 3] Loang bằng hàng đợi (tránh đệ quy quá sâu)
            // > Đánh dấu cả vùng để không đếm lại.
            queue<pair<int, int>> q;
            q.push({i, j});
            vis[i][j] = true;
            while (!q.empty()) {
                auto [x, y] = q.front();
                q.pop();
                for (int k = 0; k < 4; k++) {
                    int nx = x + dx[k], ny = y + dy[k];
                    if (nx >= 0 && ny >= 0 && nx < n && ny < m && g[nx][ny] == '.' && !vis[nx][ny]) {
                        vis[nx][ny] = true;
                        q.push({nx, ny});
                    }
                }
            }
        }
    cout << regions << '\n';
    return 0;
}
""",
"dijkstra": r"""// [BƯỚC 1] Đọc đồ thị có trọng số
// > Danh sách kề adj[u] = các cặp (v, w). Trọng số không âm.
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
        adj[v].push_back({u, w});
    }
    // [BƯỚC 2] Khởi tạo khoảng cách và hàng đợi ưu tiên
    // > dist = vô cùng, dist[1] = 0. priority_queue lấy đỉnh có dist NHỎ NHẤT trước.
    const long long INF = LLONG_MAX / 4;
    vector<long long> dist(n + 1, INF);
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<pair<long long, int>>> pq;
    dist[1] = 0;
    pq.push({0, 1});
    // [BƯỚC 3] Lặp: chốt đỉnh gần nhất, nới lỏng các cạnh
    // > Bỏ qua bản ghi cũ (d > dist[u]). Nếu đi qua u ngắn hơn thì cập nhật dist[v].
    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        if (d > dist[u]) continue;
        for (auto [v, w] : adj[u]) {
            if (dist[u] + w < dist[v]) {
                dist[v] = dist[u] + w;
                pq.push({dist[v], v});
            }
        }
    }
    cout << (dist[n] == INF ? -1 : dist[n]) << '\n';
    return 0;
}
""",
"dsu": r"""// [BƯỚC 1] Cài đặt DSU
// > parent[x] = cha của x; gốc là đại diện của nhóm. Nén đường đi + gộp theo kích thước.
#include <bits/stdc++.h>
using namespace std;

vector<int> parent, sz;

int findRoot(int x) {
    while (parent[x] != x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
    }
    return x;
}

bool unite(int a, int b) {
    a = findRoot(a);
    b = findRoot(b);
    if (a == b) return false;
    if (sz[a] < sz[b]) swap(a, b);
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
    // [BƯỚC 2] Xử lý truy vấn nối / hỏi
    // > Loại 1: nối u, v. Loại 2: hỏi u, v có cùng nhóm không (cùng gốc).
    while (q--) {
        int t, u, v;
        cin >> t >> u >> v;
        if (t == 1) unite(u, v);
        else cout << (findRoot(u) == findRoot(v) ? "YES" : "NO") << '\n';
    }
    return 0;
}
""",
"bitmask": r"""// [BƯỚC 1] Đọc dữ liệu
// > n nhỏ (≤ 20): duyệt mọi tập con bằng số nguyên mask từ 0 tới 2^n − 1.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long S;
    cin >> n >> S;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    // [BƯỚC 2] Duyệt mọi tập con
    // > Bit i của mask bằng 1 nghĩa là chọn a[i].
    int cnt = 0;
    for (int mask = 0; mask < (1 << n); mask++) {
        long long sum = 0;
        for (int i = 0; i < n; i++)
            if (mask >> i & 1) sum += a[i];
        // [BƯỚC 3] Kiểm tra điều kiện
        // > Ví dụ: đếm tập con có tổng đúng bằng S.
        if (sum == S) cnt++;
    }
    cout << cnt << '\n';
    return 0;
}
""",
"palindrome": r"""// [BƯỚC 1] Đọc xâu
// > Tìm xâu con đối xứng dài nhất bằng cách "nở" từ tâm.
#include <bits/stdc++.h>
using namespace std;

int main() {
    string s;
    cin >> s;
    int n = s.size(), best = 0;
    // [BƯỚC 2] Thử mọi tâm (2n − 1 tâm: ký tự hoặc khe giữa 2 ký tự)
    // > Tâm lẻ (c, c) và tâm chẵn (c, c + 1).
    for (int c = 0; c < n; c++) {
        for (int t = 0; t < 2; t++) {
            int l = c, r = c + t;
            // [BƯỚC 3] Nở hai phía khi còn bằng nhau
            // > Mỗi tâm nở tối đa n/2 bước → tổng O(n²), đủ cho n ≤ 5000.
            while (l >= 0 && r < n && s[l] == s[r]) {
                l--;
                r++;
            }
            best = max(best, r - l - 1);
        }
    }
    cout << best << '\n';
    return 0;
}
""",
"freq": r"""// [BƯỚC 1] Đọc xâu
// > Đếm tần suất ký tự bằng mảng 26 ô (nhanh hơn map).
#include <bits/stdc++.h>
using namespace std;

int main() {
    string s;
    cin >> s;
    // [BƯỚC 2] Đếm
    // > cnt[c - 'a'] tăng mỗi lần gặp ký tự c.
    int cnt[26] = {0};
    for (char c : s) cnt[c - 'a']++;
    // [BƯỚC 3] Dùng bảng tần suất
    // > Ví dụ: in số ký tự khác nhau và ký tự xuất hiện nhiều nhất.
    int distinct = 0, best = 0;
    for (int i = 0; i < 26; i++) {
        if (cnt[i] > 0) distinct++;
        if (cnt[i] > cnt[best]) best = i;
    }
    cout << distinct << ' ' << char('a' + best) << '\n';
    return 0;
}
""",
"mono_stack": r"""// [BƯỚC 1] Đọc dãy
// > Với mỗi i, tìm phần tử GẦN NHẤT bên phải lớn hơn a[i] (không có thì in -1).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n), ans(n, -1);
    for (auto &x : a) cin >> x;
    // [BƯỚC 2] Ngăn xếp đơn điệu chứa chỉ số "đang chờ đáp án"
    // > Giá trị trong stack giảm dần từ đáy lên đỉnh.
    vector<int> st;
    // [BƯỚC 3] Gặp phần tử lớn hơn đỉnh thì đỉnh đã có đáp án
    // > Mỗi chỉ số vào và ra stack đúng 1 lần → O(n).
    for (int i = 0; i < n; i++) {
        while (!st.empty() && a[st.back()] < a[i]) {
            ans[st.back()] = a[i];
            st.pop_back();
        }
        st.push_back(i);
    }
    for (int i = 0; i < n; i++) cout << ans[i] << ' ';
    cout << '\n';
    return 0;
}
""",
"fenwick": r"""// [BƯỚC 1] Cài đặt cây Fenwick (BIT)
// > bit[i] quản lý đoạn có độ dài = bit thấp nhất của i (i & -i). Cập nhật và hỏi tổng tiền tố O(log n).
#include <bits/stdc++.h>
using namespace std;

int n;
vector<long long> bit;

void update(int i, long long v) {
    for (; i <= n; i += i & -i) bit[i] += v;
}

long long query(int i) {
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
    // [BƯỚC 2] Nạp dãy ban đầu
    // > Coi như cập nhật từng phần tử: cộng a[i] vào vị trí i.
    vector<long long> a(n + 1);
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
        update(i, a[i]);
    }
    // [BƯỚC 3] Xử lý truy vấn
    // > Loại 1 i x: gán a[i] = x (cộng thêm phần chênh lệch). Loại 2 l r: tổng = query(r) − query(l − 1).
    while (q--) {
        int t;
        cin >> t;
        if (t == 1) {
            int i;
            long long x;
            cin >> i >> x;
            update(i, x - a[i]);
            a[i] = x;
        } else {
            int l, r;
            cin >> l >> r;
            cout << query(r) - query(l - 1) << '\n';
        }
    }
    return 0;
}
""",
"brute": r"""// [BƯỚC 1] Khung chương trình & đọc dữ liệu
// > Đọc đúng thứ tự trong mục "Dữ liệu vào" của đề.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    // [BƯỚC 2] Cách trâu: thử mọi khả năng
    // > Viết cách đơn giản nhất chắc chắn đúng để lấy subtask nhỏ và để đối chiếu.
    long long ans = 0;
    for (int i = 0; i < n; i++)
        for (int j = i; j < n; j++) {
            ans = max(ans, a[i] + a[j]);
        }
    // [BƯỚC 3] In kết quả
    // > Sau khi đúng với test nhỏ, mới tối ưu theo gợi ý thuật toán.
    cout << ans << '\n';
    return 0;
}
""",
}

# ------------------------------------------------------------------ mẫu dấu hiệu (regex trên văn bản đã BỎ DẤU, viết thường)

PATTERNS = [
    {"id": "prefix", "topic": "prefix", "w": 3, "template": "prefix",
     "re": [r"tong (cac phan tu |cua cac phan tu )?(tu|trong doan|tren doan|doan)", r"truy van.{0,60}tong", r"tong.{0,40}\[ ?l ?, ?r ?\]", r"tong.{0,30}a ?\[? ?l"],
     "sign": "Hỏi TỔNG một đoạn [l, r] rất nhiều lần (nhiều truy vấn)",
     "algo": "Mảng cộng dồn (prefix sum)", "cx": "O(n + q)",
     "reason": "Tính tổng mỗi đoạn bằng vòng for tốn O(n) cho một truy vấn → O(n·q) quá chậm. Prefix sum dựng một lần O(n), sau đó mỗi truy vấn chỉ là một phép trừ p[r] − p[l−1].",
     "hints": ["Nếu biết tổng của mọi tiền tố a[1..i] thì tổng đoạn [l, r] liên quan gì tới hai tiền tố?",
               "Đặt p[i] = a[1] + … + a[i]. Tổng [l, r] = p[r] − p[l − 1].",
               "Dựng p bằng một vòng for, mỗi truy vấn in p[r] − p[l − 1]; dùng long long."],
     "pitfalls": ["Lệch chỉ số: viết p[r] − p[l] sẽ thiếu a[l].", "Tổng có thể vượt 2·10⁹ → dùng long long.", "Quên đọc/ghi nhanh khi q lớn."]},
    {"id": "diff", "topic": "prefix", "w": 3, "template": "diff",
     "re": [r"(cong|tang|giam|tru) (them )?.{0,25}(vao|cho) (moi|tat ca|cac) .{0,30}(tu|trong doan|thuoc doan)", r"moi (lan|thao tac).{0,60}(tu vi tri|doan|tu cay|tu o) .{0,20}den", r"tuoi .{0,40}tu .{0,20}den"],
     "sign": "Nhiều thao tác CỘNG/TRỪ một giá trị cho cả đoạn [l, r], hỏi kết quả ở cuối",
     "algo": "Mảng hiệu (difference array)", "cx": "O(n + m)",
     "reason": "Cộng từng phần tử của đoạn tốn O(n) mỗi thao tác. Mảng hiệu chỉ sửa 2 ô d[l], d[r+1] mỗi thao tác, cuối cùng cộng dồn 1 lần.",
     "hints": ["Thay vì cộng x vào từng ô, có cách nào chỉ \"đánh dấu\" chỗ bắt đầu và chỗ kết thúc?",
               "d[l] += x; d[r + 1] −= x. Cộng dồn d sẽ ra lượng tăng tại mỗi vị trí.",
               "Mảng d cỡ n + 2; cuối cùng chạy add += d[i] và cộng add vào a[i]."],
     "pitfalls": ["Trừ ở d[r] thay vì d[r + 1].", "Mảng d thiếu ô n + 1 → tràn mảng.", "Tràn int khi cộng nhiều lần."]},
    {"id": "prefix2d", "topic": "prefix", "w": 3, "template": "prefix2d",
     "re": [r"tong .{0,40}hinh chu nhat", r"hinh chu nhat con .{0,40}(goc|tu o)", r"(bang|ma tran|luoi).{0,80}truy van.{0,80}(x1|goc tren)"],
     "sign": "Hỏi tổng các ô trong một HÌNH CHỮ NHẬT con của bảng, nhiều lần",
     "algo": "Prefix sum 2 chiều", "cx": "O(n·m + q)",
     "reason": "Mỗi truy vấn cộng từng ô tốn O(n·m). Prefix 2D trả lời mỗi hình chữ nhật bằng 4 ô theo bao hàm – loại trừ.",
     "hints": ["S[i][j] là tổng hình chữ nhật từ (1,1) tới (i,j).", "S[i][j] = a[i][j] + S[i−1][j] + S[i][j−1] − S[i−1][j−1].",
               "Đáp án = S[x2][y2] − S[x1−1][y2] − S[x2][y1−1] + S[x1−1][y1−1]."],
     "pitfalls": ["Quên cộng lại góc S[x1−1][y1−1].", "Đánh chỉ số từ 0 làm x1 − 1 = −1.", "Bảng lớn khai báo trong main → tràn stack."]},
    {"id": "prefix_map", "topic": "prefix", "w": 4, "template": "prefix_map",
     "re": [r"(dem|bao nhieu|so luong) .{0,40}(doan con|day con lien tiep|doan lien tiep).{0,60}tong (bang|dung bang|=|chia het)", r"tong (bang|dung bang) k.{0,40}(doan|lien tiep)"],
     "sign": "ĐẾM số đoạn con liên tiếp có tổng đúng bằng K (hoặc chia hết cho K)",
     "algo": "Prefix sum + map (đếm tổng tiền tố đã gặp)", "cx": "O(n log n)",
     "reason": "Thử mọi cặp (l, r) là O(n²). Đoạn (l, r] có tổng K ⇔ p[l] = p[r] − K, nên chỉ cần đếm xem giá trị p[r] − K đã xuất hiện bao nhiêu lần.",
     "hints": ["Viết tổng đoạn dưới dạng hiệu hai tổng tiền tố.", "Với mỗi r, cần đếm số l < r có p[l] = p[r] − K.",
               "Dùng map<long long,long long> cnt, khởi tạo cnt[0] = 1; tra trước rồi mới tăng cnt[p]."],
     "pitfalls": ["Quên cnt[0] = 1 (bỏ sót đoạn bắt đầu từ vị trí 1).", "Dùng two pointers khi dãy có số âm (sai).", "Với 'chia hết cho K' thì số dư âm phải cộng K."]},
    {"id": "lower_bound", "topic": "binsearch", "w": 2, "template": "lower_bound",
     "re": [r"(dem|bao nhieu) .{0,40}(phan tu|so) .{0,40}(lon hon|nho hon|khong vuot qua|nam trong (doan|khoang)|thuoc doan)", r"vi tri (dau tien|nho nhat) .{0,30}(lon hon|>=|khong nho hon)", r"tim kiem"],
     "sign": "Nhiều câu hỏi \"có bao nhiêu phần tử ≤ x / trong [x, y]\" hoặc \"vị trí đầu tiên ≥ x\"",
     "algo": "Sắp xếp + tìm kiếm nhị phân (lower_bound / upper_bound)", "cx": "O((n + q) log n)",
     "reason": "Đếm bằng vòng for mỗi câu hỏi tốn O(n). Sau khi sort, vị trí ranh giới tìm được trong O(log n).",
     "hints": ["Thứ tự ban đầu có quan trọng không? Nếu không, hãy sort.", "Số phần tử trong [x, y] = upper_bound(y) − lower_bound(x).",
               "Nhớ sort trước khi gọi lower_bound/upper_bound."],
     "pitfalls": ["Gọi lower_bound trên dãy chưa sắp xếp.", "Nhầm lower_bound (≥) với upper_bound (>).", "Dùng endl trong vòng lặp truy vấn → chậm."]},
    {"id": "bs_answer", "topic": "binsearch", "w": 3, "template": "bs_answer",
     "re": [r"(lon nhat|nho nhat|toi da|toi thieu) sao cho", r"(gia tri )?(lon nhat|toi da) (cua|trong).{0,20}(nho nhat|toi thieu)", r"(nho nhat|toi thieu) (cua|trong).{0,20}(lon nhat|toi da)", r"it nhat bao nhieu (ngay|gio|phut|thoi gian|don vi)", r"(thoi gian|so ngay) (it nhat|toi thieu|ngan nhat) (de|can)"],
     "sign": "Hỏi giá trị NHỎ NHẤT/LỚN NHẤT \"sao cho\" làm được; kiểu \"tối thiểu hóa giá trị lớn nhất\"",
     "algo": "Tìm kiếm nhị phân trên đáp án (nhị phân kết quả)", "cx": "O(n · log(giá trị))",
     "reason": "Tính trực tiếp đáp án thì khó, nhưng KIỂM TRA một đáp án x có làm được không thì dễ (O(n)). Tính chất đơn điệu (x được ⇒ x lớn hơn cũng được) cho phép nhị phân trên x.",
     "hints": ["Nếu ai đó đưa bạn một con số x, bạn có kiểm tra được \"x có đủ không\" chỉ bằng một vòng for?",
               "Hàm ok(x) đơn điệu ⇒ nhị phân x trong khoảng [lo, hi].",
               "Giữ bất biến: lo luôn sai, hi luôn đúng; lặp while (hi − lo > 1)."],
     "pitfalls": ["Khoảng [lo, hi] không chứa đáp án.", "mid = (lo + hi) / 2 tràn int; tính tổng trong ok() bị tràn.", "Vòng lặp vô hạn do cập nhật lo = mid sai cách."]},
    {"id": "window", "topic": "twoptr", "w": 3, "template": "window",
     "re": [r"(doan|day) con lien tiep (dai nhat|ngan nhat|co do dai lon nhat)", r"do dai (lon nhat|nho nhat|ngan nhat) .{0,40}(lien tiep|doan con)", r"(lien tiep|doan con).{0,60}(khong vuot qua|khong qua|<=|≤|toi da)", r"cua so|k phan tu lien tiep"],
     "sign": "Tìm đoạn con LIÊN TIẾP dài nhất/ngắn nhất thỏa điều kiện \"không vượt quá\"",
     "algo": "Hai con trỏ / cửa sổ trượt", "cx": "O(n)",
     "reason": "Khi mở rộng đầu phải thì đầu trái hợp lệ chỉ tiến lên, không bao giờ lùi. Mỗi phần tử vào và ra cửa sổ đúng 1 lần nên tổng O(n) thay vì O(n²).",
     "hints": ["Nếu đoạn [l, r] vi phạm thì đoạn [l, r+1] có hợp lệ được không?", "Cho r chạy, giữ l nhỏ nhất sao cho [l, r] hợp lệ.",
               "sum += a[r]; while (sum > S) sum −= a[l++]; best = max(best, r − l + 1)."],
     "pitfalls": ["Dùng cửa sổ trượt khi dãy có số âm (tính đơn điệu bị phá).", "Quên cập nhật đáp án sau khi co cửa sổ.", "Tràn int ở sum."]},
    {"id": "pair_sum", "topic": "twoptr", "w": 2, "template": "pair_sum",
     "re": [r"(cap|hai) (so|phan tu|chi so).{0,50}(tong|hieu) (bang|=|dung bang|chia het)", r"(dem|bao nhieu) cap .{0,40}(i ?< ?j|tong)"],
     "sign": "Đếm/tìm CẶP phần tử có tổng (hiệu) bằng X",
     "algo": "Sort + hai con trỏ, hoặc map đếm phần bù", "cx": "O(n log n)",
     "reason": "Thử mọi cặp là O(n²). Với mỗi a[j] chỉ cần biết phần bù X − a[j] đã xuất hiện bao nhiêu lần → tra map O(log n).",
     "hints": ["Với a[j] cố định, a[i] phải bằng bao nhiêu?", "Lưu số lần xuất hiện các giá trị đã duyệt trong map.",
               "ans += cnt[X − a[j]]; cnt[a[j]]++ — kết quả dùng long long."],
     "pitfalls": ["Đếm cặp (i, i) hoặc đếm mỗi cặp 2 lần.", "Số cặp tới ~n²/2 → tràn int."]},
    {"id": "gcd", "topic": "number", "w": 3, "template": "gcd",
     "re": [r"uoc chung (lon nhat)?", r"boi chung (nho nhat)?", r"\bucln\b|\bbcnn\b|\bgcd\b|\blcm\b", r"rut gon phan so"],
     "sign": "Có ƯCLN / BCNN / rút gọn phân số / chia đều thành các nhóm bằng nhau",
     "algo": "Thuật toán Euclid (__gcd), lcm = a / gcd · b", "cx": "O(log max)",
     "reason": "Euclid tính ƯCLN trong O(log) bước. BCNN suy ra từ ƯCLN, chia trước nhân sau để không tràn.",
     "hints": ["gcd(a, b) = gcd(b, a mod b).", "ƯCLN của cả dãy: gộp dần g = gcd(g, a[i]).", "lcm(a, b) = a / gcd(a, b) * b (chia trước)."],
     "pitfalls": ["a * b / gcd tràn long long.", "Khởi tạo g = 1 thay vì 0 khi gộp ƯCLN."]},
    {"id": "sieve", "topic": "number", "w": 3, "template": "sieve",
     "re": [r"(so )?nguyen to", r"\bprime\b"],
     "sign": "Liên quan SỐ NGUYÊN TỐ (đếm, liệt kê, kiểm tra nhiều số)",
     "algo": "Sàng Eratosthenes (nhiều số) hoặc thử chia tới √n (một số)", "cx": "O(N log log N) hoặc O(√n)",
     "reason": "Kiểm tra từng số bằng thử chia tới √n tốn O(√n) mỗi số. Khi cần nhiều số ≤ N, sàng một lần cho mọi số rồi tra O(1).",
     "hints": ["Cần kiểm tra MỘT số hay RẤT NHIỀU số?", "Một số: thử d từ 2 khi d·d ≤ n. Nhiều số: sàng.",
               "Sàng: với mỗi i nguyên tố, gạch các bội từ i·i."],
     "pitfalls": ["Coi 1 là số nguyên tố.", "i * i tràn int khi i lớn.", "Mảng sàng 10⁷ khai báo trong main."]},
    {"id": "divisors", "topic": "number", "w": 2, "template": "divisors",
     "re": [r"(so|tong|dem) (cac )?uoc( so)?\b", r"uoc (so )?cua", r"so chinh phuong|chia het cho"],
     "sign": "Đếm/tính tổng các ƯỚC của n, số chính phương, chia hết",
     "algo": "Duyệt ước tới √n / công thức đếm bội", "cx": "O(√n)",
     "reason": "Ước đi theo cặp (d, n/d), một trong hai luôn ≤ √n. Với n = 10¹² chỉ cần 10⁶ bước thay vì 10¹².",
     "hints": ["Nếu d là ước của n thì n/d cũng là ước.", "Chỉ cho d chạy tới khi d·d > n.", "Cẩn thận khi d = n/d (số chính phương) chỉ đếm 1 lần."],
     "pitfalls": ["Đếm √n hai lần với số chính phương.", "Dùng int cho n ≤ 10¹²."]},
    {"id": "modpow", "topic": "number", "w": 3, "template": "modpow",
     "re": [r"(chia lay du|modulo|mod) (cho )?(10 ?\^ ?9 ?\+ ?7|1000000007|10\^9\+7|998244353)", r"10 ?\^ ?9 ?\+ ?7|1000000007|10\^9 ?\+ ?7", r"luy thua|\ba ?\^ ?b\b"],
     "sign": "Đáp án lấy theo modulo 10⁹+7 / có lũy thừa lớn",
     "algo": "Phép mod sau mỗi phép tính + lũy thừa nhanh", "cx": "O(log b)",
     "reason": "Đáp án thật quá lớn nên đề yêu cầu mod. (a·b) mod M = ((a mod M)·(b mod M)) mod M, nên lấy mod sau MỖI phép nhân để không tràn; lũy thừa nhanh chia đôi số mũ.",
     "hints": ["Kết quả trung gian có thể lớn tới đâu trước khi lấy mod?", "Lấy % MOD sau mỗi phép cộng/nhân, dùng long long.",
               "Lũy thừa nhanh: nếu b lẻ nhân thêm a; a = a·a; b /= 2."],
     "pitfalls": ["Chỉ mod ở cuối (đã tràn từ trước).", "Trừ xong ra số âm: phải (x − y + MOD) % MOD.", "Nhân hai số int rồi mới ép long long."]},
    {"id": "greedy_interval", "topic": "greedy", "w": 3, "template": "greedy_interval",
     "re": [r"(doan thang|khoang thoi gian|cuoc hop|cuoc thi|su kien|hoat dong|tiet muc).{0,80}(khong (giao|trung|chong)|nhieu nhat)", r"(bat dau|thoi diem bat dau).{0,60}(ket thuc|thoi diem ket thuc)"],
     "sign": "Các đoạn/khoảng thời gian [bắt đầu, kết thúc], chọn nhiều nhất không giao nhau",
     "algo": "Tham lam: sắp xếp theo thời điểm KẾT THÚC", "cx": "O(n log n)",
     "reason": "Chọn đoạn kết thúc sớm nhất luôn an toàn (lập luận đổi chỗ): nó chừa nhiều thời gian nhất cho các đoạn sau. Thử mọi tập con là 2ⁿ.",
     "hints": ["Thử các tiêu chí: bắt đầu sớm nhất? ngắn nhất? kết thúc sớm nhất? Tìm phản ví dụ cho từng cái.",
               "Sort theo kết thúc tăng dần.", "Duyệt, nhận đoạn nếu bắt đầu ≥ kết thúc của đoạn vừa nhận."],
     "pitfalls": ["Sort theo thời điểm bắt đầu (sai).", "Nhầm điều kiện chạm mút: đề cho phép bắt đầu = kết thúc hay không?"]},
    {"id": "greedy", "topic": "greedy", "w": 1, "template": "brute",
     "re": [r"(it|nhieu) (nhat|toi thieu) (so )?(lan|buoc|to tien|dong xu|nguoi|thuyen|xe)", r"sap xep .{0,40}(sao cho|de) .{0,40}(nho nhat|lon nhat)", r"thoi gian cho"],
     "sign": "Tối ưu một đại lượng với lựa chọn từng bước (ít tờ tiền nhất, ít thuyền nhất, thời gian chờ ít nhất)",
     "algo": "Tham lam sau khi sắp xếp theo tiêu chí đúng (kiểm chứng bằng trâu)", "cx": "O(n log n)",
     "reason": "Nhiều bài tối ưu có lựa chọn cục bộ tốt nhất dẫn tới tối ưu toàn cục; thường chỉ cần sort + 1 vòng for. Nhưng phải thử phản ví dụ, nếu sai phải chuyển sang QHĐ.",
     "hints": ["Ở mỗi bước, lựa chọn nào trông \"có lợi nhất ngay lúc này\"?", "Thử phá tiêu chí bằng ví dụ 3–4 phần tử.",
               "Viết trâu với n nhỏ để đối chiếu tham lam."],
     "pitfalls": ["Tham lam sai khi bài thực chất là QHĐ (ví dụ đổi tiền mệnh giá lạ, cái túi 0/1).", "Sort sai tiêu chí."]},
    {"id": "kadane", "topic": "dp1", "w": 3, "template": "kadane",
     "re": [r"tong lon nhat .{0,40}(doan|day con lien tiep|lien tiep)", r"(doan|day) con (lien tiep )?co tong lon nhat"],
     "sign": "Đoạn con liên tiếp có TỔNG LỚN NHẤT (dãy có số âm)",
     "algo": "QHĐ Kadane", "cx": "O(n)",
     "reason": "Đoạn tốt nhất kết thúc tại i hoặc nối tiếp đoạn tốt nhất kết thúc tại i−1, hoặc bắt đầu lại từ a[i] — chỉ cần một biến.",
     "hints": ["Gọi f[i] = tổng lớn nhất của đoạn KẾT THÚC đúng tại i.", "f[i] = max(f[i−1] + a[i], a[i]).", "Đáp án = max f[i]; khởi tạo best = LLONG_MIN."],
     "pitfalls": ["Khởi tạo best = 0 khi mọi số đều âm.", "Tràn int."]},
    {"id": "dp_count", "topic": "dp1", "w": 3, "template": "dp_count",
     "re": [r"(co bao nhieu|so|dem so) (cach|con duong|duong di|phuong an|kieu)", r"bao nhieu cach"],
     "sign": "ĐẾM SỐ CÁCH (thường kèm \"in theo modulo\")",
     "algo": "Quy hoạch động đếm (cộng số cách của các trạng thái trước)", "cx": "O(số trạng thái × số chuyển)",
     "reason": "Liệt kê từng cách thì số cách tăng theo hàm mũ. Số cách tới một trạng thái = tổng số cách tới các trạng thái dẫn vào nó, nên lưu lại và dùng lại.",
     "hints": ["Trạng thái nhỏ nhất mô tả \"đã đi tới đâu\" là gì?", "f[trạng thái] = tổng f[các trạng thái trước có thể chuyển tới].",
               "Xác định cơ sở f[0] = 1 và nhớ % MOD."],
     "pitfalls": ["Quên cơ sở f[0] = 1.", "Quên mod hoặc mod không đủ chỗ.", "Đếm trùng do thứ tự (tổ hợp vs chỉnh hợp)."]},
    {"id": "knapsack", "topic": "dp2", "w": 3, "template": "knapsack",
     "re": [r"(khoi luong|trong luong|can nang|suc chua|chi phi).{0,80}(gia tri|loi nhuan|diem).{0,60}(lon nhat|toi da)", r"\b(tui|balo|ba lo)\b", r"tong (khoi luong|trong luong|chi phi) khong (vuot qua|qua)"],
     "sign": "Chọn đồ vật có khối lượng + giá trị, tổng khối lượng ≤ W, tối đa giá trị",
     "algo": "QHĐ cái túi 0/1", "cx": "O(n·W)",
     "reason": "Tham lam theo giá trị/khối lượng SAI với túi 0/1. QHĐ dp[c] = giá trị lớn nhất với sức chứa c xét lần lượt từng món.",
     "hints": ["Mỗi món chỉ có 2 lựa chọn: lấy hoặc không.", "dp[c] = max(dp[c], dp[c − w] + v).", "Duyệt c NGƯỢC từ W xuống w để mỗi món dùng 1 lần."],
     "pitfalls": ["Duyệt c tăng dần (thành túi không giới hạn).", "W quá lớn (10⁹) thì phải đổi trạng thái theo giá trị."]},
    {"id": "lis", "topic": "dp2", "w": 3, "template": "lis",
     "re": [r"day con (tang|giam|khong giam|khong tang|don dieu)", r"(tang|giam) dan dai nhat", r"chon nhieu (phan tu|nguoi|thap) nhat .{0,40}(tang|giam) dan"],
     "sign": "Dãy con (không cần liên tiếp) TĂNG/GIẢM dài nhất",
     "algo": "LIS: QHĐ O(n²) hoặc lower_bound O(n log n)", "cx": "O(n log n)",
     "reason": "Thử mọi dãy con là 2ⁿ. QHĐ f[i] = độ dài LIS kết thúc tại i cho O(n²); kỹ thuật tails + lower_bound cho O(n log n) khi n lớn.",
     "hints": ["f[i] = 1 + max f[j] với j < i, a[j] < a[i].", "Khi n ≤ 5000 dùng O(n²) là đủ.", "n lớn: giữ mảng tails và lower_bound."],
     "pitfalls": ["Nhầm tăng ngặt (lower_bound) với không giảm (upper_bound).", "Nhầm dãy con (không liên tiếp) với đoạn con."]},
    {"id": "lcs", "topic": "dp2", "w": 3, "template": "lcs",
     "re": [r"(xau|day) con chung", r"(it nhat|so) (phep|thao tac) (bien doi|sua|xoa|chen|thay)", r"khoang cach (chinh sua|levenshtein)"],
     "sign": "Hai xâu/dãy: xâu con chung dài nhất, số phép biến đổi ít nhất",
     "algo": "QHĐ hai chiều trên tiền tố hai xâu (LCS / edit distance)", "cx": "O(n·m)",
     "reason": "Trạng thái f[i][j] = đáp án cho tiền tố i ký tự của xâu 1 và j ký tự của xâu 2; mỗi ô tính từ 3 ô lân cận.",
     "hints": ["So sánh hai ký tự cuối s[i−1] và t[j−1].", "Bằng nhau: f[i−1][j−1] + 1; khác: max(f[i−1][j], f[i][j−1]).", "Bảng (n+1)×(m+1), hàng/cột 0 bằng 0."],
     "pitfalls": ["Lệch chỉ số giữa xâu (từ 0) và bảng (từ 1).", "Bảng 5000×5000 kiểu long long quá bộ nhớ → dùng int hoặc 2 hàng."]},
    {"id": "grid_dp", "topic": "dp1", "w": 3, "template": "grid_dp",
     "re": [r"(chi|moi buoc) (duoc )?(di|di chuyen) (sang )?(phai|xuong)", r"(sang phai|xuong duoi) (hoac|hay) (xuong duoi|sang phai)", r"tu o \( ?1 ?, ?1 ?\).{0,60}(o \( ?n ?, ?m ?\)|goc duoi)"],
     "sign": "Lưới, chỉ đi sang PHẢI hoặc XUỐNG — đếm đường / tổng lớn nhất",
     "algo": "QHĐ trên lưới", "cx": "O(n·m)",
     "reason": "Vì chỉ đi phải/xuống nên không có chu trình: kết quả tại ô (i,j) chỉ phụ thuộc ô trên và ô trái đã tính trước.",
     "hints": ["Ô (i, j) đến được từ những ô nào?", "f[i][j] = f[i−1][j] + f[i][j−1] (đếm) hoặc max(...) + a[i][j] (tổng lớn nhất).", "Ô cấm đặt f = 0 / −∞."],
     "pitfalls": ["Quên xử lý ô cấm ở hàng/cột đầu.", "Dùng BFS cho bài chỉ đi phải/xuống (thừa và dễ sai)."]},
    {"id": "bfs", "topic": "graph", "w": 3, "template": "bfs_grid",
     "re": [r"(duong di |quang duong )?ngan nhat|it buoc nhat|so buoc (it|toi thieu) nhat|so buoc toi thieu", r"(me cung|luoi).{0,80}(di chuyen|buoc).{0,40}(4 huong|ke canh|chung canh)", r"bao nhieu buoc"],
     "sign": "Đường đi NGẮN NHẤT / ít bước nhất, mỗi bước chi phí như nhau (lưới, mê cung)",
     "algo": "BFS (tìm kiếm theo chiều rộng)", "cx": "O(số đỉnh + số cạnh)",
     "reason": "BFS thăm các ô theo thứ tự khoảng cách tăng dần, nên lần đầu tới một ô chính là đường ngắn nhất khi mọi bước có cùng chi phí. DFS không đảm bảo ngắn nhất.",
     "hints": ["Coi mỗi ô là một đỉnh, hai ô kề nhau có cạnh.", "Dùng queue; dist = −1 là chưa thăm.", "Nhiều điểm xuất phát: đẩy tất cả vào queue lúc đầu (BFS đa nguồn)."],
     "pitfalls": ["Đánh dấu thăm khi LẤY ra thay vì khi ĐẨY vào (đẩy trùng, chậm).", "Dùng DFS để tìm đường ngắn nhất.", "Quên kiểm tra ra ngoài lưới."]},
    {"id": "components", "topic": "graph", "w": 2, "template": "components",
     "re": [r"thanh phan lien thong|(so|dem) (vung|hon dao|dao|nhom|cum|ao|khu)", r"lien thong|loang", r"(ke canh|chung canh).{0,40}(thuoc cung|cung mot)"],
     "sign": "Đếm số VÙNG / đảo / nhóm liên thông, kích thước vùng lớn nhất",
     "algo": "Loang DFS/BFS (hoặc DSU)", "cx": "O(n·m)",
     "reason": "Mỗi ô được thăm đúng 1 lần; mỗi lần bắt đầu loang từ ô chưa thăm là thêm một vùng.",
     "hints": ["Khi gặp một ô chưa thăm, ta \"tô màu\" cả vùng chứa nó.", "Đếm số lần phải bắt đầu tô màu.", "Dùng queue thay đệ quy nếu lưới lớn."],
     "pitfalls": ["Đệ quy DFS quá sâu trên lưới 1000×1000 → tràn stack.", "Quên đánh dấu ô xuất phát."]},
    {"id": "dijkstra", "topic": "dijkstra", "w": 4, "template": "dijkstra",
     "re": [r"trong so|chi phi (di )?(tren|cua) (canh|duong)|do dai (cua )?(con )?duong (noi|giua)", r"(thanh pho|dia diem|tram|nut).{0,80}(con duong|duong noi|tuyen).{0,80}(do dai|thoi gian|chi phi)", r"(thoi gian|chi phi|quang duong) (it|nho|ngan) nhat .{0,40}(tu thanh pho|tu dinh|tu nut)"],
     "sign": "Đồ thị có TRỌNG SỐ (độ dài/chi phí khác nhau) — đường đi ngắn nhất",
     "algo": "Dijkstra với priority_queue", "cx": "O((n + m) log n)",
     "reason": "Cạnh có độ dài khác nhau nên BFS không còn đúng. Dijkstra luôn chốt đỉnh có khoảng cách tạm nhỏ nhất (trọng số không âm) bằng hàng đợi ưu tiên.",
     "hints": ["BFS có còn đúng khi cạnh dài ngắn khác nhau không?", "Lấy đỉnh có dist nhỏ nhất, nới lỏng các cạnh kề.",
               "priority_queue với greater<>; bỏ qua bản ghi cũ khi d > dist[u]."],
     "pitfalls": ["Dùng priority_queue mặc định (lấy LỚN nhất).", "INF quá nhỏ hoặc tràn khi cộng.", "Cạnh có trọng số âm (Dijkstra sai)."]},
    {"id": "dsu", "topic": "dsu", "w": 3, "template": "dsu",
     "re": [r"(noi|ket noi|xay|lam) (them )?(con )?duong (giua|noi)", r"(hoi|kiem tra).{0,40}(cung (mot )?(nhom|thanh phan|vung)|lien thong|den duoc)", r"hop nhat|gop .{0,20}nhom|ban be cua ban be"],
     "sign": "Lần lượt NỐI các cặp đỉnh và HỎI hai đỉnh có cùng nhóm/liên thông không",
     "algo": "DSU — Disjoint Set Union (Union-Find)", "cx": "≈ O(α(n)) mỗi thao tác",
     "reason": "Chạy lại BFS sau mỗi lần nối tốn O(n + m) mỗi truy vấn. DSU giữ đại diện của mỗi nhóm, gộp và hỏi gần như O(1).",
     "hints": ["Mỗi nhóm có một \"đại diện\"; hai đỉnh cùng nhóm ⇔ cùng đại diện.", "find(x) đi lên cha tới gốc, nén đường đi.", "unite gộp gốc nhỏ vào gốc lớn."],
     "pitfalls": ["Quên khởi tạo parent[i] = i.", "Không nén đường đi → cây suy biến, TLE.", "Gộp hai phần tử thay vì hai GỐC."]},
    {"id": "bitmask", "topic": "bitmask", "w": 3, "template": "bitmask",
     "re": [r"\bn ?(<=|≤|<) ?(1[0-9]|20|2[0-2])(?![\d^.,·*x×e ]*\d)", r"tap con|moi cach chon|phan cong .{0,40}(cong viec|nguoi)", r"(nguoi )?du lich .{0,40}(moi thanh pho|tat ca)"],
     "sign": "n rất nhỏ (≤ 20) — cần thử mọi tập con / phân công",
     "algo": "Duyệt tập con bằng bitmask / QHĐ bitmask", "cx": "O(2ⁿ · n)",
     "reason": "n ≤ 20 nên 2ⁿ ≈ 10⁶ tập con thử hết được. Bitmask biểu diễn tập con bằng một số nguyên, kiểm tra/bật bit bằng phép toán bit nhanh.",
     "hints": ["Mỗi tập con ứng với một số từ 0 tới 2ⁿ − 1.", "Bit i bật (mask >> i & 1) nghĩa là chọn phần tử i.", "QHĐ: dp[mask] = tốt nhất khi đã dùng các phần tử trong mask."],
     "pitfalls": ["Viết 1 << n với n ≥ 31 (tràn int, dùng 1LL).", "Nhầm thứ tự ưu tiên phép &, ==."]},
    {"id": "palindrome", "topic": "string", "w": 3, "template": "palindrome",
     "re": [r"doi xung|palindrome|doc xuoi .{0,20}doc nguoc"],
     "sign": "Xâu ĐỐI XỨNG (palindrome)",
     "algo": "Nở từ tâm O(n²) hoặc QHĐ đoạn", "cx": "O(n²)",
     "reason": "Mỗi xâu đối xứng có một tâm; nở từ 2n − 1 tâm tránh được việc thử mọi xâu con O(n³).",
     "hints": ["Xâu đối xứng nhìn từ tâm ra hai phía thì sao?", "Thử cả tâm lẻ (một ký tự) và tâm chẵn (giữa hai ký tự).", "Nở khi s[l] == s[r]."],
     "pitfalls": ["Quên tâm chẵn.", "Kiểm tra đối xứng bằng cách tạo xâu đảo cho mỗi xâu con (O(n³))."]},
    {"id": "freq", "topic": "string", "w": 2, "template": "freq",
     "re": [r"(so lan|tan suat) xuat hien|xuat hien nhieu nhat|ky tu (khac nhau|phan biet)", r"dao (chu|cac ky tu)|anagram|hoan vi cua xau"],
     "sign": "Đếm số lần xuất hiện ký tự / phần tử, đảo chữ (anagram)",
     "algo": "Mảng đếm tần suất (cnt[26]) hoặc map", "cx": "O(n)",
     "reason": "Chỉ có 26 chữ cái nên mảng 26 ô đếm được mọi tần suất trong một lần duyệt; hai xâu là đảo chữ ⇔ cùng bảng tần suất.",
     "hints": ["Thứ tự ký tự có quan trọng không?", "cnt[c − 'a']++ cho mỗi ký tự.", "So sánh / cập nhật bảng đếm khi trượt cửa sổ."],
     "pitfalls": ["Xâu có chữ hoa / số làm c − 'a' âm.", "Dùng map khi mảng 26 ô là đủ (chậm hơn)."]},
    {"id": "mono_stack", "topic": "stackqueue", "w": 4, "template": "mono_stack",
     "re": [r"(phan tu|so|nguoi|cot|toa nha|ngon nui) (gan nhat|dau tien) (ve |o |ben )?(phia )?(ben )?(phai|trai).{0,40}(lon hon|nho hon|cao hon|thap hon)", r"hinh chu nhat (lon nhat|co dien tich lon nhat).{0,60}(cot|histogram)", r"(nhin thay|che khuat)", r"day ngoac|ngoac (dung|hop le)"],
     "sign": "Tìm phần tử GẦN NHẤT bên trái/phải lớn hơn (nhỏ hơn); ngoặc hợp lệ; histogram",
     "algo": "Ngăn xếp (stack) / ngăn xếp đơn điệu", "cx": "O(n)",
     "reason": "Mỗi phần tử được đẩy vào và lấy ra khỏi stack đúng một lần. Stack giữ các ứng viên \"còn chờ đáp án\" theo thứ tự đơn điệu nên không phải quét lại.",
     "hints": ["Khi gặp a[i], những phần tử nào phía trước sẽ KHÔNG BAO GIỜ là đáp án cho ai nữa?", "Giữ stack các chỉ số có giá trị giảm dần.",
               "Pop trong khi đỉnh < a[i] (đỉnh đó vừa tìm được đáp án), rồi push i."],
     "pitfalls": ["Truy cập st.back() khi stack rỗng.", "Nhầm < và ≤ khi có giá trị bằng nhau."]},
    {"id": "fenwick", "topic": "fenwick", "w": 4, "template": "fenwick",
     "re": [r"(cap )?nghich the", r"(thay doi|cap nhat|gan) (gia tri )?.{0,40}(va|roi) .{0,30}(hoi|truy van|tinh) tong", r"(truy van|thao tac) (loai|dang) 1.{0,120}(loai|dang) 2"],
     "sign": "Vừa CẬP NHẬT phần tử vừa HỎI TỔNG đoạn xen kẽ; đếm cặp nghịch thế",
     "algo": "Cây Fenwick (BIT)", "cx": "O((n + q) log n)",
     "reason": "Prefix sum thường phải dựng lại O(n) sau mỗi lần cập nhật. Fenwick cập nhật và hỏi tổng tiền tố đều O(log n).",
     "hints": ["Prefix sum có chịu được việc a[i] thay đổi giữa chừng không?", "Fenwick: update đi lên i += i & −i; query đi xuống i −= i & −i.",
               "Gán a[i] = x tương đương cộng thêm (x − a[i])."],
     "pitfalls": ["Fenwick đánh chỉ số từ 1 (i = 0 lặp vô hạn).", "Quên lưu giá trị cũ khi phép là \"gán\"."]},
]

PAT_BY_ID = {p["id"]: p for p in PATTERNS}

TOPIC_TITLES = {
    "complexity": "Độ phức tạp & đọc giới hạn n", "prefix": "Prefix sum 1D/2D & mảng hiệu",
    "binsearch": "Sort & tìm kiếm nhị phân", "twoptr": "Two pointers & sliding window", "number": "Số học",
    "greedy": "Tham lam", "dp1": "QHĐ cơ bản", "dp2": "QHĐ kinh điển", "bitmask": "Bitmask",
    "string": "Xâu ký tự", "graph": "BFS/DFS & loang", "strategy": "Chiến thuật lấy điểm subtask",
    "recognize": "Nhận diện dạng bài", "stackqueue": "Stack, queue & ngăn xếp đơn điệu", "dsu": "DSU (Union-Find)",
    "dijkstra": "Đường đi ngắn nhất có trọng số (Dijkstra)", "fenwick": "Cây Fenwick (BIT)",
}

# Dạng mặc định của mỗi chủ đề (để phân tích 40 bài có sẵn khi đề không lộ dấu hiệu rõ)
TOPIC_DEFAULT = {
    "complexity": "divisors", "prefix": "prefix", "binsearch": "bs_answer", "twoptr": "window", "number": "gcd",
    "greedy": "greedy", "dp1": "dp_count", "dp2": "knapsack", "bitmask": "bitmask", "string": "freq",
    "graph": "bfs", "stackqueue": "mono_stack", "dsu": "dsu", "dijkstra": "dijkstra", "fenwick": "fenwick",
}

# ------------------------------------------------------------------ đọc giới hạn trong đề

_NUM = r"(10\s*\^\s*\d+|\d+\s*[.,·*x×]\s*10\s*\^\s*\d+|\d+\s*e\s*\d+|\d{1,3}(?:[ .,]\d{3})+(?!\d)|\d+)"
BOUND = re.compile(r"([a-z][a-z0-9_,\s]{0,14}?)\|?\s*(?:≤|<=|<|=<)\s*" + _NUM)
SIZE_MAIN = {"n", "m", "len", "s"}                 # luôn là kích thước (kể cả n ≤ 10¹⁸)
SIZE_SMALL = {"q", "k", "t", "h", "w", "p", "c"}   # là kích thước nếu ≤ 10⁷, lớn hơn thì coi là giá trị


def parse_number(s):
    s = s.strip().replace(" ", "")
    m = re.match(r"^(\d+)[.,·*x×](10)\^(\d+)$", s)
    if m:
        return int(m.group(1)) * 10 ** int(m.group(3))
    m = re.match(r"^10\^(\d+)$", s)
    if m:
        return 10 ** int(m.group(1))
    m = re.match(r"^(\d+)e(\d+)$", s)
    if m:
        return int(m.group(1)) * 10 ** int(m.group(2))
    s = s.replace(".", "").replace(",", "")
    return int(s) if s.isdigit() else None


def fmt_num(v):
    """200000 -> 2·10⁵ ; 1000 -> 1000"""
    if v is None:
        return "?"
    if v >= 10000:
        e = len(str(v)) - 1
        while e > 0 and v % (10 ** e):
            e -= 1
        if e >= 4:
            m = v // 10 ** e
            return ("" if m == 1 else f"{m}·") + "10" + str(e).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return str(v)


def read_limits(text):
    """Trả về (giới hạn kích thước lớn nhất, giới hạn giá trị lớn nhất, danh sách mô tả)."""
    t = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group(0).translate(SUP), norm(text).translate(SUB))
    size, value, found = None, None, []
    for m in BOUND.finditer(t):
        names = [x.strip() for x in re.split(r"[,\s]+", m.group(1)) if x.strip()]
        v = parse_number(m.group(2))
        if v is None or not names:
            continue
        nm = names[-1]
        if nm in SIZE_MAIN or (nm in SIZE_SMALL and v <= 10 ** 7):
            size = max(size or 0, v)
            found.append((nm, v))
        else:
            value = max(value or 0, v)
    best = {}
    for nm, v in found:
        best[nm] = max(best.get(nm, 0), v)
    found = [f"{nm} ≤ {fmt_num(v)}" for nm, v in sorted(best.items(), key=lambda x: -x[1])]
    return size, value, found


def limit_row(n):
    if n is None:
        return None
    for row in LIMITS:
        if n <= row["max"]:
            return row
    return LIMITS[-1]


# ------------------------------------------------------------------ nhận diện dạng bài

def detect(text, topic_hint=None, limit=4):
    """Tìm các dấu hiệu trong đề. Trả về danh sách {id, score, quote, ...} xếp theo điểm giảm dần."""
    t = norm(text)
    res = []
    for p in PATTERNS:
        score, quote = 0, None
        for rx in p["re"]:
            m = re.search(rx, t)
            if m:
                score += p["w"]
                if quote is None:
                    a = max(0, m.start() - 30)
                    b = min(len(text), m.end() + 30)
                    quote = ("…" if a > 0 else "") + re.sub(r"\s+", " ", text[a:b]).strip() + ("…" if b < len(text) else "")
        if topic_hint and p["topic"] == topic_hint:
            score += 2 if score else 0
        if score:
            res.append({"id": p["id"], "score": score, "quote": quote})
    res.sort(key=lambda r: -r["score"])
    return res[:limit]


def analyze_text(statement, topic_hint=None):
    """Phân tích tự động một đề (không cần AI): dấu hiệu, thuật toán, lý do, gợi ý, lỗi hay gặp, khung code."""
    hits = detect(statement, topic_hint)
    size, value, found = read_limits(statement)
    row = limit_row(size)
    if not hits and topic_hint in TOPIC_DEFAULT:
        hits = [{"id": TOPIC_DEFAULT[topic_hint], "score": 1, "quote": None}]
    main = PAT_BY_ID[hits[0]["id"]] if hits else None
    signs = []
    for h in hits:
        p = PAT_BY_ID[h["id"]]
        signs.append({"sign": p["sign"], "quote": h["quote"], "algo": p["algo"], "topic": p["topic"]})
    if row:
        signs.append({"sign": f"Giới hạn {', '.join(found[:3])} → với biến lớn nhất cỡ {fmt_num(size)}, thuật toán nên khoảng {row['cx']}",
                      "quote": None, "algo": row["algo"], "topic": "complexity"})
    flags = {
        "ll": bool(value and value > 2 * 10 ** 9) or bool(size and value and size * value > 2 * 10 ** 9),
        "mod": bool(re.search(r"10 ?\^ ?9 ?\+ ?7|1000000007|modulo|chia lay du", norm(statement))),
        "big_input": bool(size and size >= 10 ** 5),
        "neg": bool(re.search(r"-\s*10|am\b|so am", norm(statement))),
    }
    out = {"signs": signs, "limits": {"size": size, "value": value, "found": found,
                                       "cx": row["cx"] if row else None, "why": row["why"] if row else None},
           "flags": flags, "source": "auto"}
    if main:
        out["algorithm"] = {"name": main["algo"], "reason": main["reason"], "complexity": main["cx"], "topic": main["topic"]}
        out["hints"] = list(main["hints"])
        out["pitfalls"] = list(main["pitfalls"])
        if flags["ll"]:
            out["pitfalls"].insert(0, "Giá trị/tổng có thể vượt 2·10⁹ → dùng long long.")
        if flags["mod"]:
            out["pitfalls"].append("Đề yêu cầu modulo: lấy % sau mỗi phép tính.")
        out["template"] = main["template"]
        out["alternatives"] = [{"name": "Cách trâu (thử mọi khả năng)",
                                "why": f"Dễ viết, chắc đúng; dùng để lấy subtask nhỏ và đối chiếu. Với n lớn sẽ TLE vì {row['why'] if row else 'độ phức tạp quá lớn'}"}]
        for h in hits[1:3]:
            p = PAT_BY_ID[h["id"]]
            out["alternatives"].append({"name": p["algo"], "why": "Đề cũng có dấu hiệu: " + p["sign"].lower() + ". Cân nhắc nếu hướng chính không khớp."})
        out["knowledge"] = list(dict.fromkeys([main["topic"]] + [PAT_BY_ID[h["id"]]["topic"] for h in hits[1:3]] + ["complexity"]))
    else:
        out["algorithm"] = {"name": row["algo"] if row else "Chưa nhận diện được",
                            "reason": "Không tìm thấy từ khóa đặc trưng; gợi ý dựa trên giới hạn n." if row else "Hãy đọc kỹ giới hạn và thử viết cách trâu trước.",
                            "complexity": row["cx"] if row else "?", "topic": "complexity"}
        out["hints"] = ["Đọc giới hạn n để biết độ phức tạp cần đạt.", "Viết cách trâu trước để lấy subtask nhỏ.", "Tìm tính chất (đơn điệu, cộng dồn, cấu trúc con tối ưu) để tối ưu."]
        out["pitfalls"] = ["Tràn int.", "Đọc sai định dạng input."]
        out["template"] = "brute"
        out["alternatives"] = []
        out["knowledge"] = ["recognize", "complexity"]
    return out


def topic_list(ids):
    return [{"id": t, "title": TOPIC_TITLES.get(t, t)} for t in ids if t in TOPIC_TITLES]


def public_data():
    """Dữ liệu cho trang 'Nhận diện dạng bài' trên web (không gồm code mẫu dài)."""
    return {"limits": [{k: v for k, v in r.items() if k != "max"} | {"max": r["max"] if r["max"] < 10 ** 20 else None} for r in LIMITS],
            "patterns": [{k: p[k] for k in ("id", "topic", "w", "re", "sign", "algo", "cx", "reason", "hints", "pitfalls", "template")} for p in PATTERNS],
            "topics": TOPIC_TITLES}
