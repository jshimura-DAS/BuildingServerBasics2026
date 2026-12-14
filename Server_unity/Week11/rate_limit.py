# rate_limit.py（新規作成）
import time
from collections import defaultdict, deque
from config import RATE_LIMIT_WINDOW, RATE_LIMIT_MAX

_history = defaultdict(deque)   # IPアドレス -> 送信時刻のキュー


def is_rate_limited(key, now=None):
    """直近 RATE_LIMIT_WINDOW 秒の送信回数が上限に達していれば True を返す。"""
    now = time.time() if now is None else now
    q = _history[key]
    while q and now - q[0] > RATE_LIMIT_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT_MAX:
        return True
    q.append(now)
    return False