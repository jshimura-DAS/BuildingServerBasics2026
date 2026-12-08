# config.py
# ゲーム仕様から決めた値。仕様変更時はここだけを直す。
SCORE_HARD_MAX = 999999     # 絶対上限（ありえない値）
SCORE_SOFT_MAX = 120000     # 疑わしい境界（ゲーム仕様の最大値に余裕を加えた値）

# 行動の検証（レート制限）
RATE_LIMIT_WINDOW = 10      # 秒
RATE_LIMIT_MAX = 5          # この時間内に許す送信回数