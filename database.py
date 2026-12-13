import sqlite3 as sq

class DataBase:
    def __init__(self, db_file):
        self.connection = sq.connect(db_file, check_same_thread=False)
        self.cur = self.connection.cursor()

    def db_start(self):
        with self.connection:
            self.cur.execute('CREATE TABLE IF NOT EXISTS web_users('
                             'user_id INTEGER PRIMARY KEY,'
                             'username TEXT,'
                             'photo_url TEXT,'
                             'stars INTEGER NOT NULL DEFAULT 1000,'
                             'is_banned INTEGER NOT NULL DEFAULT 0)')

    def get_web_user(self, user_id):
        res = self.cur.execute('SELECT stars, is_banned FROM web_users WHERE user_id = ?', (user_id,)).fetchone()
        if res is None:
            self.cur.execute('INSERT INTO web_users (user_id, stars) VALUES (?, 1000)', (user_id,))
            self.connection.commit()
            return 1000, 0
        return res[0], res[1]

    def update_stars(self, user_id, amount):
        self.cur.execute('UPDATE web_users SET stars = stars + ? WHERE user_id = ?', (amount, user_id))
        self.connection.commit()

    def set_ban(self, user_id, ban_status):
        self.cur.execute('UPDATE web_users SET is_banned = ? WHERE user_id = ?', (ban_status, user_id))
        self.connection.commit()

    def save_web_user_info(self, user_id, username, photo):
        self.cur.execute('INSERT INTO web_users (user_id, username, photo_url) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET username=excluded.username, photo_url=excluded.photo_url', (user_id, username, photo))
        self.connection.commit()

    def all_user(self):
        return self.cur.execute('SELECT user_id FROM web_users').fetchall()
