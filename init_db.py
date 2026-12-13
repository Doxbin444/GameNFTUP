import sqlite3

# Подключаемся к базе (создастся автоматически, если нет)
conn = sqlite3.connect('/tmp/database.db')
cur = conn.cursor()

# 1. Создаем таблицу settings и заполняем её
cur.execute('''CREATE TABLE IF NOT EXISTS settings (
    fake INTEGER NOT NULL DEFAULT 0, 
    KEF1 FLOAT NOT NULL DEFAULT 1.7, KEF2 FLOAT NOT NULL DEFAULT 1.3, 
    KEF3 FLOAT NOT NULL DEFAULT 1.7, KEF4 FLOAT NOT NULL DEFAULT 2.7, 
    KEF5 FLOAT NOT NULL DEFAULT 1.7, KEF6 FLOAT NOT NULL DEFAULT 3, 
    KEF7 FLOAT NOT NULL DEFAULT 5, KEF8 FLOAT NOT NULL DEFAULT 4, 
    KEF9 FLOAT NOT NULL DEFAULT 7, KEF10 FLOAT NOT NULL DEFAULT 1.7, 
    KEF11 FLOAT NOT NULL DEFAULT 1.2, KEF12 FLOAT NOT NULL DEFAULT 1.2, 
    KEF13 FLOAT NOT NULL DEFAULT 1.7, KEF14 FLOAT NOT NULL DEFAULT 3, 
    KEF15 FLOAT NOT NULL DEFAULT 2.5, KEF16 FLOAT NOT NULL DEFAULT 1.7, 
    KEF17 FLOAT NOT NULL DEFAULT 5, KNB INTEGER NOT NULL DEFAULT 100
)''')

cur.execute("SELECT COUNT(*) FROM settings")
if cur.fetchone()[0] == 0:
    cur.execute('''INSERT INTO settings (fake, KEF1, KEF2, KEF3, KEF4, KEF5, KEF6, KEF7, KEF8, KEF9, KEF10, KEF11, KEF12, KEF13, KEF14, KEF15, KEF16, KEF17, KNB) 
                   VALUES (0, 1.7, 1.3, 1.7, 2.7, 1.7, 3, 5, 4, 7, 1.7, 1.2, 1.2, 1.7, 3, 2.5, 1.7, 5, 100)''')

# 2. Создаем таблицу urls и заполняем её
cur.execute('''CREATE TABLE IF NOT EXISTS urls (
    channals TEXT, checks TEXT, rules TEXT, transfer TEXT, 
    command_game TEXT, info_stavka TEXT, news TEXT
)''')

cur.execute("SELECT COUNT(*) FROM urls")
if cur.fetchone()[0] == 0:
    cur.execute('''INSERT INTO urls (channals, checks, rules, transfer, command_game, info_stavka, news) 
                   VALUES ('https://t.me/your_channel', 'https://t.me/your_check', 'https://t.me/your_rules', 'https://t.me/your_transfer', 'https://t.me/your_commands', 'https://t.me/your_info', 'https://t.me/your_news')''')

# 3. Создаем таблицу stats
cur.execute('''CREATE TABLE IF NOT EXISTS stats (
    count_play INTEGER NOT NULL DEFAULT 0, win INTEGER NOT NULL DEFAULT 0, 
    lose INTEGER NOT NULL DEFAULT 0, balance_win FLOAT NOT NULL DEFAULT 0, 
    balance_lose FLOAT NOT NULL DEFAULT 0
)''')

cur.execute("SELECT COUNT(*) FROM stats")
if cur.fetchone()[0] == 0:
    cur.execute("INSERT INTO stats DEFAULT VALUES")

conn.commit()
conn.close()
print("База данных успешно инициализирована и заполнена!")
