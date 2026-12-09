"""鐵道模型第 21 課：照 DCC-EX v5.6.6-Prod 的 READ_CV_PROG 流程，模擬程式設定軌讀 CV。

流程（DCC.cpp READ_CV_PROG、DCCACK.cpp）：
  位元 7 先問「是 0 嗎」(V0)；沒有 ACK 就當成 1，再問「是 1 嗎」(V1)，還是沒有 ACK 就整段失敗。
  位元 6～0 都只問 V0：有 ACK 記 0，沒有 ACK 記 1。
  最後整個位元組驗證一次 (VB)，有 ACK 才回傳數值，沒有就失敗。
  失敗（-1）時整段重來，ackRetry 預設 2，所以最多跑 3 次。
時間：ACK 約 34ms、沒有 ACK 約 144ms，取自 DCC-EX 文件 <D ACK ON> 範例的紀錄，是單一範例，不是規格。
用法：python3 dccex_read_sim.py
"""
import random

ACK_MS, NOACK_MS, RETRIES = 34, 144, 2


def read_once(value, present=True, p_lost=0.0, p_false=0.0, rng=None, log=None):
    """跑一次 READ_CV_PROG，回傳 (結果, 花的毫秒)。"""
    rng = rng or random.Random(0)
    t = 0

    def ask(op, bit, expect_ack):
        nonlocal t
        ack = present and expect_ack and rng.random() >= p_lost     # 該有的 ACK 掉了（車輪髒）
        if not ack and rng.random() < p_false:                     # 不該有卻出現的電流脈衝
            ack = True
        t += ACK_MS if ack else NOACK_MS
        if log is not None:
            log.append(f"{op} bit={bit} {'ACK-OK' if ack else 'NO-ACK'}")
        return ack

    merged = 0
    for bit in range(7, -1, -1):
        b = (value >> bit) & 1
        ack = ask("V0", bit, b == 0)
        merged = (merged << 1) | (0 if ack else 1)
        if bit == 7 and not ack:
            if not ask("V1", 7, b == 1):
                return -1, t
    ok = ask("VB", "-", merged == value)
    if log is not None and ok:
        log.append(f"value={merged}")
    return (merged if ok else -1), t


def read_cv(value, **kw):
    """含自動重試：-1 時整段重來，最多 RETRIES 次。"""
    total = 0
    for attempt in range(RETRIES + 1):
        r, t = read_once(value, **kw)
        total += t
        if r != -1:
            return r, total, attempt + 1
    return -1, total, RETRIES + 1


if __name__ == "__main__":
    print("== 1. 重現 DCC-EX 文件的範例：CV8 = 145（Zimo）")
    log = []
    r, t = read_once(145, log=log)
    for line in log:
        print("  " + line)
    print(f"  結果 {r}，約 {t} ms")
    doc = ["V0 bit=7 NO-ACK", "V1 bit=7 ACK-OK", "V0 bit=6 ACK-OK", "V0 bit=5 ACK-OK", "V0 bit=4 NO-ACK",
           "V0 bit=3 ACK-OK", "V0 bit=2 ACK-OK", "V0 bit=1 ACK-OK", "V0 bit=0 NO-ACK", "VB bit=- ACK-OK"]
    print("  和文件紀錄逐行比對：", "一致" if log[:10] == doc else "不一致")

    print("\n== 2. 程式設定軌上沒有車")
    log = []
    r, t, n = read_cv(145, present=False)
    print(f"  結果 {r}，跑了 {n} 次，約 {t} ms（每次只問到位元 7 的 V0、V1 就放棄）")

    print("\n== 3. 車輪或軌道髒：每個 ACK 有 p 的機率沒被量到（每格 20000 次，亂數種子 1）")
    print("  p_lost   讀到正確值   回 -1   讀到錯的值   平均毫秒")
    rng = random.Random(1)
    for p in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5):
        ok = bad = fail = ms = 0
        N = 20000
        for _ in range(N):
            r, t, _n = read_cv(145, p_lost=p, rng=rng)
            ms += t
            if r == 145: ok += 1
            elif r == -1: fail += 1
            else: bad += 1
        print(f"  {p:5.2f}   {ok/N:9.1%}   {fail/N:6.1%}   {bad/N:9.2%}   {ms/N:7.0f}")

    print("\n== 4. 另外有雜訊脈衝被當成 ACK（p_false），p_lost = 0.1")
    print("  p_false  讀到正確值   回 -1   讀到錯的值")
    for q in (0.0, 0.02, 0.05, 0.1):
        ok = bad = fail = 0
        N = 20000
        for _ in range(N):
            r, t, _n = read_cv(145, p_lost=0.1, p_false=q, rng=rng)
            if r == 145: ok += 1
            elif r == -1: fail += 1
            else: bad += 1
        print(f"  {q:5.2f}   {ok/N:9.1%}   {fail/N:6.1%}   {bad/N:9.2%}")

    print("\n== 5. 同樣 p_lost = 0.2，要收到的 ACK 越多，越難讀成功")
    for v in (0, 3, 145, 255):
        zeros = 8 - bin(v).count("1")
        need = zeros + 1 + (v >> 7)          # 每個 0 一次、VB 一次、位元 7 是 1 時 V1 一次
        ok = 0
        N = 20000
        for _ in range(N):
            r, t, _n = read_cv(v, p_lost=0.2, rng=rng)
            ok += r == v
        print(f"  值 {v:3d}（{v:08b}）：要 {need} 個 ACK，讀到正確值 {ok/N:.1%}")
