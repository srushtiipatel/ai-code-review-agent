def get_user(conn, username):
    query = f"SELECT * FROM users WHERE name = '{username}'"
    cur = conn.execute(query)
    return cur.fetchone()