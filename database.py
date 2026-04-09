import sqlite3
import pandas as pd
import os

DB_NAME = 'error_book.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # 增加 unique 约束防止重复添加同一道题
    c.execute('''CREATE TABLE IF NOT EXISTS errors 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  question TEXT, 
                  user_answer TEXT, 
                  analysis TEXT, 
                  kp TEXT,
                  date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

def save_to_error_book(question, answer, analysis, kp):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO errors (question, user_answer, analysis, kp) VALUES (?, ?, ?, ?)", 
          (question, answer, analysis, kp))
    conn.commit()
    conn.close()

def get_all_errors():
    if not os.path.exists(DB_NAME):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM errors ORDER BY date DESC", conn)
    conn.close()
    return df