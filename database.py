import sqlite3
import csv
import aiofiles
import asyncio
from datetime import datetime
from contextlib import contextmanager


class Database:
    def __init__(self, db_file="data/database.db"):
        self.db_file = db_file
        self.init_db()

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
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

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    async def save_response(self, user_id, username, name, attendance, alcohol, companion, challenge):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO responses (user_id, username, name, attendance, alcohol, companion, challenge)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, name, attendance, alcohol, companion, challenge))
            conn.commit()
        await self.export_to_csv()
        return cursor.lastrowid

    async def export_to_csv(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM responses ORDER BY timestamp DESC')
            rows = cursor.fetchall()

        async with aiofiles.open('data/responses.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # Заголовки
            writer.writerow(
                ['ID', 'User ID', 'Username', 'Имя', 'Придет', 'Алкоголь', 'С парой', 'Конкурс', 'Дата ответа'])

            for row in rows:
                writer.writerow([
                    row['id'],
                    row['user_id'],
                    row['username'] or '',
                    row['name'],
                    row['attendance'],
                    row['alcohol'] or '',
                    row['companion'],
                    row['challenge'],
                    row['timestamp']
                ])

    def get_all_responses(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM responses ORDER BY timestamp DESC')
            return cursor.fetchall()

    def user_has_responded(self, user_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM responses WHERE user_id = ?', (user_id,))
            return cursor.fetchone()[0] > 0