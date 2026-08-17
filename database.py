import psycopg2
from config import DATABASE_URL


def get_connection():
    return psycopg2.connect(DATABASE_URL)


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Group Totals
    cur.execute("""
    CREATE TABLE IF NOT EXISTS group_totals(
        chat_id BIGINT PRIMARY KEY,
        total DOUBLE PRECISION DEFAULT 0
    )
    """)

    # Settings
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings(
        chat_id BIGINT PRIMARY KEY,
        payment TEXT DEFAULT '',
        price_list TEXT DEFAULT ''
    )
    """)

    # Update old databases automatically
    cur.execute("""
    ALTER TABLE settings
    ADD COLUMN IF NOT EXISTS payment TEXT DEFAULT '';
    """)

    cur.execute("""
    ALTER TABLE settings
    ADD COLUMN IF NOT EXISTS price_list TEXT DEFAULT '';
    """)

    # History
    cur.execute("""
    CREATE TABLE IF NOT EXISTS history(
        id SERIAL PRIMARY KEY,
        chat_id BIGINT NOT NULL,
        value DOUBLE PRECISION NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Broadcast
    cur.execute("""
    CREATE TABLE IF NOT EXISTS broadcast(
        id SERIAL PRIMARY KEY,
        message TEXT NOT NULL,
        file_id TEXT DEFAULT '',
        media_type TEXT DEFAULT 'text',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    ALTER TABLE broadcast
    ADD COLUMN IF NOT EXISTS file_id TEXT DEFAULT '';
    """)

    cur.execute("""
    ALTER TABLE broadcast
    ADD COLUMN IF NOT EXISTS media_type TEXT DEFAULT 'text';
    """)

    # Chats where the bot is present
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bot_chats(
        chat_id BIGINT PRIMARY KEY,
        chat_type TEXT NOT NULL,
        title TEXT DEFAULT '',
        is_active BOOLEAN DEFAULT TRUE,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    cur.close()
    conn.close()


# ---------- Calculator ----------

def get_total(chat_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT total FROM group_totals WHERE chat_id=%s",
        (chat_id,)
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    return row[0] if row else 0


def save_total(chat_id, total):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO group_totals(chat_id,total)
    VALUES(%s,%s)
    ON CONFLICT(chat_id)
    DO UPDATE SET total=EXCLUDED.total
    """, (chat_id, total))

    conn.commit()
    cur.close()
    conn.close()


# ---------- History ----------

def save_history(chat_id, value):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO history(chat_id,value)
    VALUES(%s,%s)
    """, (chat_id, value))

    conn.commit()
    cur.close()
    conn.close()


def get_last_history(chat_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT id,value
    FROM history
    WHERE chat_id=%s
    ORDER BY id DESC
    LIMIT 1
    """, (chat_id,))

    row = cur.fetchone()

    cur.close()
    conn.close()

    return row


def delete_history(history_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM history WHERE id=%s",
        (history_id,)
    )

    conn.commit()
    cur.close()
    conn.close()


# ---------- Payment ----------

def set_payment(chat_id, payment):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO settings(chat_id,payment)
    VALUES(%s,%s)
    ON CONFLICT(chat_id)
    DO UPDATE SET payment=EXCLUDED.payment
    """, (chat_id, payment))

    conn.commit()
    cur.close()
    conn.close()


def get_payment(chat_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT payment FROM settings WHERE chat_id=%s",
        (chat_id,)
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    return row[0] if row else ""


# ---------- Price List ----------

def set_pricelist(chat_id, price_list):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO settings(chat_id,price_list)
    VALUES(%s,%s)
    ON CONFLICT(chat_id)
    DO UPDATE SET price_list=EXCLUDED.price_list
    """, (chat_id, price_list))

    conn.commit()
    cur.close()
    conn.close()


def get_pricelist(chat_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT price_list FROM settings WHERE chat_id=%s",
        (chat_id,)
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    return row[0] if row else ""


# ---------- Remove ----------

def remove_payment(chat_id):
    set_payment(chat_id, "")


def remove_pricelist(chat_id):
    set_pricelist(chat_id, "")


# ---------- Broadcast ----------

def save_bot_chat(chat_id, chat_type, title=""):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO bot_chats(chat_id, chat_type, title, is_active, updated_at)
    VALUES(%s, %s, %s, TRUE, CURRENT_TIMESTAMP)
    ON CONFLICT(chat_id)
    DO UPDATE SET
        chat_type=EXCLUDED.chat_type,
        title=EXCLUDED.title,
        is_active=TRUE,
        updated_at=CURRENT_TIMESTAMP
    """, (chat_id, chat_type, title))

    conn.commit()
    cur.close()
    conn.close()


def deactivate_bot_chat(chat_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "UPDATE bot_chats SET is_active=FALSE, updated_at=CURRENT_TIMESTAMP WHERE chat_id=%s",
        (chat_id,)
    )

    conn.commit()
    cur.close()
    conn.close()


def replace_bot_chat(old_chat_id, new_chat_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT chat_type, title FROM bot_chats WHERE chat_id=%s",
        (old_chat_id,)
    )

    row = cur.fetchone()

    if row:
        chat_type, title = row
    else:
        chat_type, title = "supergroup", ""

    cur.execute(
        "UPDATE bot_chats SET is_active=FALSE, updated_at=CURRENT_TIMESTAMP WHERE chat_id=%s",
        (old_chat_id,)
    )

    cur.execute("""
    INSERT INTO bot_chats(chat_id, chat_type, title, is_active, updated_at)
    VALUES(%s, %s, %s, TRUE, CURRENT_TIMESTAMP)
    ON CONFLICT(chat_id)
    DO UPDATE SET
        chat_type=EXCLUDED.chat_type,
        title=EXCLUDED.title,
        is_active=TRUE,
        updated_at=CURRENT_TIMESTAMP
    """, (new_chat_id, chat_type, title))

    conn.commit()
    cur.close()
    conn.close()

def set_broadcast(message, file_id="", media_type="text"):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM broadcast"
    )

    cur.execute(
        "INSERT INTO broadcast(message, file_id, media_type) VALUES(%s, %s, %s)",
        (message, file_id, media_type)
    )

    conn.commit()
    cur.close()
    conn.close()


def get_broadcast():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT message, file_id, media_type FROM broadcast ORDER BY id DESC LIMIT 1"
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    return row if row else ("", "", "text")


def remove_broadcast():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM broadcast")

    conn.commit()
    cur.close()
    conn.close()


def get_all_chat_ids():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT DISTINCT chat_id
        FROM (
                SELECT chat_id
                FROM bot_chats
                WHERE is_active=TRUE
                    AND chat_type IN ('group', 'supergroup', 'channel')

                UNION

                SELECT chat_id
                FROM group_totals
                WHERE chat_id < 0
        ) AS broadcast_chats
    """)

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return [row[0] for row in rows]