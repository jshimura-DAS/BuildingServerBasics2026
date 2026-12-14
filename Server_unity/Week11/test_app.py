# test_app.py
import pytest
import db
import rate_limit        # 追加
from app import app

@pytest.fixture
def client(tmp_path, monkeypatch):
	monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
	db.init_db()
	rate_limit._history.clear()
	# 追加（第11週）: APIキーを設定
	app.config["API_KEY"] = "test-key-only"	
	app.config["TESTING"] = True

	with app.test_client() as test_client:
		yield test_client

def test_register_score_success(client):
	response = client.post("/api/scores", json={"name": "PlayerA", "score": 1250}, headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 201
	body = response.get_json()
	assert body["result"] == "ok"
	assert body["name"] == "PlayerA"
	assert body["score"] == 1250

def test_register_score_strips_name(client):
	response = client.post("/api/scores", json={"name": "  PlayerA  ", "score": 100}, headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 201
	assert response.get_json()["name"] == "PlayerA"

def test_register_score_missing_name(client):
	response = client.post("/api/scores", json={"score": 1250}, headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 400
	body = response.get_json()
	assert body["result"] == "error"
	assert "必須" in body["message"]

def test_register_score_negative_score(client):
	response = client.post("/api/scores", json={"name": "PlayerB", "score": -10}, headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 400

def test_register_score_bool_score(client):
	response = client.post("/api/scores", json={"name": "PlayerB", "score": True}, headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 400

def test_register_score_name_too_long(client):
	long_name = "A" * 21
	response = client.post("/api/scores", json={"name": long_name, "score": 100}, headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 400

def test_register_score_wrong_content_type(client):
	response = client.post(
		"/api/scores", data="hello", content_type="text/plain",
		headers={"X-API-Key": "test-key-only"},
	)
	assert response.status_code == 415

def test_register_score_broken_json(client):
	response = client.post(
		"/api/scores", data='{"name": "A",}', content_type="application/json",
		headers={"X-API-Key": "test-key-only"},
	)
	assert response.status_code == 400

def test_method_not_allowed_returns_json(client):
	response = client.get("/api/scores", headers={"X-API-Key": "test-key-only"})
	assert response.status_code == 405
	assert response.get_json()["result"] == "error"

def test_japanese_message_is_not_escaped(client):
	response = client.post(
		"/api/scores", json={"score": 1}, headers={"X-API-Key": "test-key-only"}
	)
	# バイト列にUTF-8の日本語がそのまま含まれ、\uXXXXになっていない
	assert "必須".encode("utf-8") in response.data

def test_db_error_returns_500(client, monkeypatch):
	# DBファイルを開けない状態を作る
	monkeypatch.setattr(db, "DB_PATH", "/nonexistent_dir/test.db")
	response = client.post(
		"/api/scores", json={"name": "A", "score": 1},
		headers={"X-API-Key": "test-key-only"},
	)
	assert response.status_code == 500
	assert response.get_json()["result"] == "error"

# 追加（helper）: テストデータを登録する共通関数
def register(client, name, score):
    response = client.post(
        "/api/scores", json={"name": name, "score": score},
        headers={"X-API-Key": "test-key-only"},
    )
    assert response.status_code == 201
    return response.get_json()


def test_ranking_includes_total(client):
    register(client, "A", 100)
    register(client, "B", 200)
    register(client, "C", 300)

    body = client.get("/api/ranking?limit=2", headers={"X-API-Key": "test-key-only"}).get_json()
    assert body["total"] == 3          # 件数は limit に関係なく全件数
    assert len(body["scores"]) == 2    # 返す件数は limit のとおり


def test_ranking_total_is_zero_when_empty(client):
    body = client.get("/api/ranking", headers={"X-API-Key": "test-key-only"}).get_json()
    assert body["total"] == 0

# 追加（第10週）: レート制限のテスト
def test_missing_name_has_code(client):
	body = client.post(
		"/api/scores", json={"score": 1}, headers={"X-API-Key": "test-key-only"}
	).get_json()
	assert body["code"] == "VALIDATION_MISSING_FIELD"

def test_rate_limit_returns_429(client):
	for _ in range(5):
		client.post(
			"/api/scores", json={"name": "A", "score": 1},
			headers={"X-API-Key": "test-key-only"},
		)
	response = client.post(
		"/api/scores", json={"name": "A", "score": 1},
		headers={"X-API-Key": "test-key-only"},
	)
	assert response.status_code == 429
	assert response.get_json()["code"] == "RATE_LIMITED"

def test_soft_max_is_saved_with_flag(client):
	response = client.post(
		"/api/scores", json={"name": "A", "score": 150000},
		headers={"X-API-Key": "test-key-only"},
	)
	assert response.status_code == 201   # 拒否しない

# 追加（第11週）: APIキー認証のテスト
def test_score_without_api_key_is_rejected(client):
	response = client.post("/api/scores", json={"name": "A", "score": 1})
	assert response.status_code == 401
	assert response.get_json()["code"] == "AUTH_REQUIRED"


def test_score_with_wrong_api_key_is_rejected(client):
	response = client.post(
		"/api/scores",
		json={"name": "A", "score": 1},
		headers={"X-API-Key": "wrong-key"},
	)
	assert response.status_code == 401


def test_score_with_correct_api_key_is_accepted(client):
	response = client.post(
		"/api/scores",
		json={"name": "A", "score": 1},
		headers={"X-API-Key": "test-key-only"},
	)
	assert response.status_code == 201
