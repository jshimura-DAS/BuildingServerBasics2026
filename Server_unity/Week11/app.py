# app.py
# 修正後（第10週）：1行追加
import sqlite3

# 追加week11
import hmac
from pathlib import Path

from flask import Flask, request, jsonify
from db import get_connection, init_db
from validators import validate_score_payload
from rate_limit import is_rate_limited
from flask_cors import CORS

app = Flask(__name__)

# APIキーを読み込む 追加week11
KEY_FILE = Path.home() / ".config" / "game-api" / "api_key"
def load_api_key():
	try:
		key = KEY_FILE.read_text(encoding="utf-8").strip()
	except FileNotFoundError:
		return None
	return key or None
app.config["API_KEY"] = load_api_key()


CORS(app)  # week08: 全Originを許可（学習用）
app.config["MAX_CONTENT_LENGTH"] = 1024 * 10  # リクエストボディの上限（10KB）
app.json.ensure_ascii = False  # 日本語を\uXXXXに変換せず、そのまま返す
init_db()

# week09: ランキング取得のlimit設定
RANKING_DEFAULT_LIMIT = 10
RANKING_MAX_LIMIT = 100

# 修正後（第10週）
def error_response(code, message, status):
    return jsonify({"result": "error", "code": code, "message": message}), status

# week11: APIキー認証の検証
def require_api_key():
	expected = app.config.get("API_KEY")
	if not expected:
		app.logger.error("API key file is missing or empty: %s", KEY_FILE)
		return error_response(
			"AUTH_CONFIG_ERROR",
			"サーバーの認証設定に問題があります。",
			500,
		)

	provided = request.headers.get("X-API-Key", "")
	if not hmac.compare_digest(provided, expected):
		return error_response(
			"AUTH_REQUIRED",
			"認証に失敗しました。",
			401,
		)

	return None



# ---------- スコア登録API（第08週で追加、第09週で flag を追加、第10週でレート制限を追加） ----------
@app.route("/api/scores", methods=["POST"])
def register_score():

    # week11: APIキー認証の検証
    auth_error = require_api_key()
    if auth_error is not None:
        return auth_error

    # 0. 行動の検証（③）：ボディを読む前に送信回数を数える
    if is_rate_limited(request.remote_addr):
        return error_response(
            "RATE_LIMITED",
            "送信が多すぎます。少し待ってから再度送信してください。",
            429,
        )

    # 1. Content-Typeの確認
    if not request.is_json:
        return error_response(
            "VALIDATION_CONTENT_TYPE",
            "Content-Typeはapplication/jsonにしてください。",
            415,
        )

    # 2. JSONのパース（壊れていればNone）
    data = request.get_json(silent=True)
    if data is None:
        return error_response("VALIDATION_JSON", "JSONの形式が不正です。", 400)

    # 3. 形式（①）と論理（②）の検証
    code, message, flag = validate_score_payload(data)
    if code is not None:
        return error_response(code, message, 400)
    if flag is not None:
        # 拒否せず保存する。ログに残して後で確認できるようにする
        app.logger.warning("要確認スコア: %s name=%r score=%r",
                           flag, data["name"], data["score"])

    name = data["name"].strip()
    score = data["score"]

    # 4. DBへ保存（flagはNone、または要確認の理由が入る）
    conn = None
    try:
        conn = get_connection()
        cursor = conn.execute(
            "INSERT INTO scores (name, score, flag) VALUES (?, ?, ?)",
            (name, score, flag),
        )
        conn.commit()
        new_id = cursor.lastrowid
    except sqlite3.Error:
        return error_response("INTERNAL_ERROR", "サーバー内部でエラーが発生しました。", 500)
    finally:
        if conn is not None:
            conn.close()

    # 5. 成功応答（201）
    return jsonify({
        "result": "ok",
        "id": new_id,
        "name": name,
        "score": score,
    }), 201

# week08: JSONパース練習用API（固定のJSONを返す。DBは使わない）
@app.route("/api/sample", methods=["GET"])
def sample():
	return jsonify({
		"result": "ok",
		"player": {"id": 12, "name": "PlayerA", "score": 1250, "cleared": True},
		"items": ["sword", "shield"],
	})


# week08: 配列を含むJSONのパース練習用API（ルートはオブジェクト、配列はscoresキーの中）
@app.route("/api/sample-list", methods=["GET"])
def sample_list():
	return jsonify({
		"result": "ok",
		"scores": [
			{"id": 1, "name": "PlayerA", "score": 1250},
			{"id": 2, "name": "PlayerB", "score": 980},
			{"id": 3, "name": "プレイヤーC", "score": 700},
		],
	})


# ---------- ランキング取得（第08週で追加、第09週で total を追加） ----------
@app.route("/api/ranking", methods=["GET"])
def ranking():

    # week11: APIキー認証の検証
    auth_error = require_api_key()
    if auth_error is not None:
        return auth_error

    # 1. limitの取得と検証（省略時は10）
    limit_raw = request.args.get("limit", default=str(RANKING_DEFAULT_LIMIT))
 #  week10: limitの範囲チェックを追加
    try:
        limit = int(limit_raw)
    except ValueError:
        return error_response("VALIDATION_TYPE", "limitは整数で指定してください。", 400)

    if limit < 1 or limit > RANKING_MAX_LIMIT:
        return error_response(
            "VALIDATION_RANGE",
            f"limitは1〜{RANKING_MAX_LIMIT}の範囲で指定してください。",
            400,
        )

    # 2. 登録件数と、並べ替え済みの上位データを取得する
    conn = None
    try:
        conn = get_connection()
        total = conn.execute("SELECT COUNT(*) FROM scores").fetchone()[0]
        rows = conn.execute(
            """
            SELECT id, name, score
            FROM scores
            ORDER BY score DESC, id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    except sqlite3.Error:
        return error_response("INTERNAL_ERROR", "サーバー内部でエラーが発生しました。", 500)
    finally:
        if conn is not None:
            conn.close()

    # 3. 順位（rank）を1から連番で付与する
    scores = [
        {
            "rank": rank,
            "id": row["id"],
            "name": row["name"],
            "score": row["score"],
        }
        for rank, row in enumerate(rows, start=1)
    ]
    return jsonify({"result": "ok", "total": total, "scores": scores})


# week10: エラーハンドラを追加
@app.errorhandler(405)
def method_not_allowed(e):
    return error_response("METHOD_NOT_ALLOWED", "このURLでは許可されていないメソッドです。", 405)

@app.errorhandler(413)
def too_large(e):
    return error_response("PAYLOAD_TOO_LARGE", "リクエストが大きすぎます。", 413)

@app.errorhandler(500)
def server_error(e):
    return error_response("INTERNAL_ERROR", "サーバー内部でエラーが発生しました。", 500)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)