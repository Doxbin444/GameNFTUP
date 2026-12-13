import sqlite3

conn = sqlite3.connect('/tmp/database.db')
cur = conn.cursor()

# Создаем таблицу настроек, если её нет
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

# Добавляем строку с дефолтными настройками, если таблица пуста
cur.execute('INSERT INTO settings (fake) SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM settings)')

conn.commit()
conn.close()
print('База данных настроек успешно инициализирована!')
