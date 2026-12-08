# db.py（修正後）
import sqlite3

DB_PATH = "game.db"

def get_connection():
	conn = sqlite3.connect(DB_PATH)
	conn.row_factory = sqlite3.Row
	return conn

def init_db():
	conn = get_connection()
	try:
		conn.execute("""
			CREATE TABLE IF NOT EXISTS scores (
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				name TEXT NOT NULL,
				score INTEGER NOT NULL
			)
		""")
		# 第10週追加：要確認フラグ列。既存DBには列がないため、無ければ追加する
		columns = [row["name"] for row in conn.execute("PRAGMA table_info(scores)")]
		if "flag" not in columns:
			conn.execute("ALTER TABLE scores ADD COLUMN flag TEXT")
		conn.commit()
	finally:
		conn.close()