# app.py
import sqlite3
from flask import Flask, request, jsonify
from db import get_connection, init_db
from validators import validate_score_payload
from flask_cors import CORS  # week08: ブラウザからの動作確認用に追加

app = Flask(__name__)
CORS(app)  # week08: 全Originを許可（学習用）
app.config["MAX_CONTENT_LENGTH"] = 1024 * 10  # リクエストボディの上限（10KB）
app.json.ensure_ascii = False  # 日本語を\uXXXXに変換せず、そのまま返す
init_db()

# week09: ランキング取得のlimit設定
RANKING_DEFAULT_LIMIT = 10
RANKING_MAX_LIMIT = 100

def error_response(message, status):
	return jsonify({"result": "error", "message": message}), status


@app.route("/api/scores", methods=["POST"])
def register_score():
	# 1. Content-Typeの確認
	if not request.is_json:
		return error_response("Content-Typeはapplication/jsonにしてください。", 415)

	# 2. JSONのパース（壊れていればNone）
	data = request.get_json(silent=True)
	if data is None:
		return error_response("JSONの形式が不正です。", 400)

	# 3. 必須・型・範囲の検証
	error_message = validate_score_payload(data)
	if error_message is not None:
		return error_response(error_message, 400)

	name = data["name"].strip()
	score = data["score"]

	# 4. DBへ保存（接続の失敗を含め、sqlite3.Errorは500で返す）
	conn = None
	try:
		conn = get_connection()
		cursor = conn.execute(
			"INSERT INTO scores (name, score) VALUES (?, ?)",
			(name, score),
		)
		conn.commit()
		new_id = cursor.lastrowid
	except sqlite3.Error:
		return error_response("サーバー内部でエラーが発生しました。", 500)
	finally:
		if conn is not None:
			conn.close()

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
    # 1. limitの取得と検証（省略時は10）
    limit_raw = request.args.get("limit", default=str(RANKING_DEFAULT_LIMIT))
    try:
        limit = int(limit_raw)
    except ValueError:
        return error_response("limitは整数で指定してください。", 400)

    if limit < 1 or limit > RANKING_MAX_LIMIT:
        return error_response(
            f"limitは1〜{RANKING_MAX_LIMIT}の範囲で指定してください。", 400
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
        return error_response("サーバー内部でエラーが発生しました。", 500)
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


@app.errorhandler(405)
def method_not_allowed(e):
	return error_response("このURLでは許可されていないメソッドです。", 405)


@app.errorhandler(413)
def too_large(e):
	return error_response("リクエストが大きすぎます。", 413)


@app.errorhandler(500)
def server_error(e):
	return error_response("サーバー内部でエラーが発生しました。", 500)


if __name__ == "__main__":
	app.run(host="0.0.0.0", port=5000, debug=True)
