# validators.py（第10週で拡張）
from config import SCORE_HARD_MAX, SCORE_SOFT_MAX


def validate_score_payload(data):
    """
    形式の検証（①）を行い、通ったら論理の検証（②）を行う。
    戻り値: (エラーコード, メッセージ, フラグ) の組
      - 拒否する場合: (code, message, None)
      - 保存する場合: (None, None, flag)  flagは要確認の理由（問題なければNone）
    """
    # ① 形式の検証
    if not isinstance(data, dict):
        return "VALIDATION_TYPE", "リクエストボディはJSONオブジェクトである必要があります。", None
    if "name" not in data or "score" not in data:
        return "VALIDATION_MISSING_FIELD", "nameとscoreは必須です。", None

    name, score = data["name"], data["score"]
    if not isinstance(name, str) or not (1 <= len(name.strip()) <= 20):
        return "VALIDATION_TYPE", "nameは1〜20文字の文字列で指定してください。", None
    if isinstance(score, bool) or not isinstance(score, int):
        return "VALIDATION_TYPE", "scoreは整数で指定してください。", None
    if score < 0 or score > SCORE_HARD_MAX:
        return "VALIDATION_RANGE", f"scoreは0〜{SCORE_HARD_MAX}の範囲で指定してください。", None

    # ② 論理の検証
    if score > SCORE_SOFT_MAX:
        # 拒否せず、要確認フラグを付けて保存する
        return None, None, "SCORE_ABOVE_SOFT_MAX"

    return None, None, None