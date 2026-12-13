import sqlite3

conn = sqlite3.connect('/tmp/database.db')
cur = conn.cursor()

# 1. Заполняем настройки (settings)
cur.execute("SELECT COUNT(*) FROM settings")
if cur.fetchone()[0] == 0:
    cur.execute('''INSERT INTO settings (fake, KEF1, KEF2, KEF3, KEF4, KEF5, KEF6, KEF7, KEF8, KEF9, KEF10, KEF11, KEF12, KEF13, KEF14, KEF15, KEF16, KEF17, KNB) 
                   VALUES (0, 1.7, 1.3, 1.7, 2.7, 1.7, 3, 5, 4, 7, 1.7, 1.2, 1.2, 1.7, 3, 2.5, 1.7, 5, 100)''')

# 2. Заполняем ссылки (urls)
cur.execute("SELECT COUNT(*) FROM urls")
if cur.fetchone()[0] == 0:
    cur.execute('''INSERT INTO urls (channals, checks, rules, transfer, command_game, info_stavka, news) 
                   VALUES ('https://t.me/your_channel', 'https://t.me/your_check', 'https://t.me/your_rules', 'https://t.me/your_transfer', 'https://t.me/your_commands', 'https://t.me/your_info', 'https://t.me/your_news')''')

# 3. Заполняем статистику (stats)
cur.execute("SELECT COUNT(*) FROM stats")
if cur.fetchone()[0] == 0:
    cur.execute("INSERT INTO stats DEFAULT VALUES")

conn.commit()
conn.close()
print("База данных успешно заполнена начальными данными!")
