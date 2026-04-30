import mysql.connector
import bcrypt


# ---------------- DB CONNECTION ----------------
def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="1111",
        database="documind_ai"
    )


# ---------------- USER EXISTS ----------------
def user_exists(username):
    conn = connect_db()
    c = conn.cursor()

    c.execute("SELECT id FROM users WHERE username=%s", (username,))
    result = c.fetchone()

    conn.close()
    return result is not None


# ---------------- SIGNUP ----------------
def signup(username, password):
    conn = connect_db()
    c = conn.cursor()

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    try:
        c.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (username, hashed.decode())
        )
        conn.commit()
        return True
    except mysql.connector.Error as e:
        print("Signup Error:", e)
        return False
    finally:
        conn.close()


# ---------------- LOGIN ----------------
def login(username, password):
    conn = connect_db()
    c = conn.cursor()

    c.execute("SELECT id, password FROM users WHERE username=%s", (username,))
    user = c.fetchone()

    conn.close()

    if user and bcrypt.checkpw(password.encode(), user[1].encode()):
        return user[0]
    return None


# ---------------- ADMIN CHECK ----------------
def is_admin(user_id):
    conn = connect_db()
    c = conn.cursor()

    c.execute("SELECT is_admin FROM users WHERE id=%s", (user_id,))
    result = c.fetchone()

    conn.close()
    return result[0] if result else False


# ---------------- SAVE CHAT ----------------
def save_chat(user_id, question, answer):
    conn = connect_db()
    c = conn.cursor()

    c.execute(
        "INSERT INTO chats (user_id, question, answer) VALUES (%s, %s, %s)",
        (user_id, question, answer)
    )

    conn.commit()
    conn.close()


# ---------------- GET USER CHATS ----------------
def get_chats(user_id):
    conn = connect_db()
    c = conn.cursor()

    c.execute(
        "SELECT question, answer FROM chats WHERE user_id=%s ORDER BY id DESC",
        (user_id,)
    )

    data = c.fetchall()
    conn.close()
    return data


# ---------------- GET ALL USERS ----------------
def get_all_users():
    conn = connect_db()
    c = conn.cursor()

    c.execute("SELECT id, username, created_at FROM users")

    data = c.fetchall()
    conn.close()
    return data


# ---------------- GET ALL CHATS ----------------
def get_all_chats():
    conn = connect_db()
    c = conn.cursor()

    c.execute("""
        SELECT users.username, chats.question, chats.answer, chats.created_at
        FROM chats
        JOIN users ON chats.user_id = users.id
        ORDER BY chats.id DESC
    """)

    data = c.fetchall()
    conn.close()
    return data


# ---------------- USER GROWTH ----------------
def get_user_growth():
    conn = connect_db()
    c = conn.cursor()

    c.execute("""
        SELECT DATE(created_at), COUNT(*)
        FROM users
        GROUP BY DATE(created_at)
        ORDER BY DATE(created_at)
    """)

    data = c.fetchall()
    conn.close()
    return data


# ---------------- CHAT ACTIVITY ----------------
def get_chat_activity():
    conn = connect_db()
    c = conn.cursor()

    c.execute("""
        SELECT DATE(created_at), COUNT(*)
        FROM chats
        GROUP BY DATE(created_at)
        ORDER BY DATE(created_at)
    """)

    data = c.fetchall()
    conn.close()
    return data


# ---------------- USER USAGE (🔥 IMPORTANT) ----------------
def get_user_usage():
    conn = connect_db()
    c = conn.cursor()

    c.execute("""
        SELECT users.username, COUNT(chats.id) as total_queries
        FROM users
        LEFT JOIN chats ON users.id = chats.user_id
        GROUP BY users.id
        ORDER BY total_queries DESC
    """)

    data = c.fetchall()
    conn.close()
    return data