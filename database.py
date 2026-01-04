import sqlite3
import csv
from contextlib import contextmanager
from config import DATABASE_FILE, CSV_FILE

class Database:
    def __init__(self):
        self.init_db()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(DATABASE_FILE)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self):
        with self.get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    name TEXT NOT NULL,
                    attendance TEXT NOT NULL,
                    alcohol TEXT,
                    companion TEXT NOT NULL,
                    challenge TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()

    async def save_response(self, user_id, username, name, attendance, alcohol, companion, challenge):
        with self.get_connection() as conn:
            # Сначала удаляем старую запись, чтобы не было дублей
            conn.execute('DELETE FROM responses WHERE user_id = ?', (user_id,))
            conn.execute('''
                INSERT INTO responses (user_id, username, name, attendance, alcohol, companion, challenge)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, name, attendance, alcohol, companion, challenge))
            conn.commit()

    def get_all_user_ids(self):
        """Возвращает список ID всех, кто заполнил опрос"""
        with self.get_connection() as conn:
            rows = conn.execute('SELECT user_id FROM responses').fetchall()
            return [row['user_id'] for row in rows]

    def delete_user(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.execute('DELETE FROM responses WHERE user_id = ?', (user_id,))
            conn.commit()
            return cursor.rowcount > 0

    def export_to_csv(self):
        with self.get_connection() as conn:
            rows = conn.execute('SELECT * FROM responses ORDER BY timestamp DESC').fetchall()
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['ID', 'User ID', 'Username', 'Name', 'Coming', 'Alcohol', 'Pair', 'Challenge', 'Date'])
            for row in rows:
                writer.writerow(list(row))
        return CSV_FILE

    def get_all_responses(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM responses').fetchall()]

    def user_exists(self, user_id):
        with self.get_connection() as conn:
            return conn.execute('SELECT 1 FROM responses WHERE user_id = ?', (user_id,)).fetchone() is not None