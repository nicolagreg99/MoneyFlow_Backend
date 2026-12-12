from flask import jsonify

from config import logger
from database.connection import connect_to_database, create_cursor


def _coordinate(value, limit):
    """Restituisce il numero solo se valido, altrimenti None."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if -limit <= value <= limit else None


def save_login(user_id, ip_address, data):
    """Registra l'accesso. Un errore qui non deve mai bloccare il login."""
    latitude = _coordinate(data.get("latitude"), 90)
    longitude = _coordinate(data.get("longitude"), 180)
    accuracy = _coordinate(data.get("accuracy"), 1e7)
    if latitude is None or longitude is None:
        latitude = longitude = accuracy = None

    conn = None
    try:
        conn = connect_to_database()
        cursor = create_cursor(conn)
        cursor.execute(
            """INSERT INTO login_history (user_id, ip_address, latitude, longitude, accuracy)
               VALUES (%s, %s, %s, %s, %s)""",
            (user_id, ip_address, latitude, longitude, accuracy))
        conn.commit()
    except Exception as e:
        logger.error(f"Errore salvataggio accesso: {e}")
    finally:
        if conn:
            conn.close()


def list_logins(user_id):
    conn = connect_to_database()
    try:
        cursor = create_cursor(conn)
        cursor.execute(
            """SELECT id, created_at, ip_address, latitude, longitude, accuracy
               FROM login_history WHERE user_id = %s
               ORDER BY created_at DESC LIMIT 500""",
            (user_id,))
        return jsonify([
            {"id": r[0], "created_at": r[1].isoformat(), "ip_address": r[2],
             "latitude": r[3], "longitude": r[4], "accuracy": r[5]}
            for r in cursor.fetchall()
        ]), 200
    finally:
        conn.close()


def delete_logins(user_id):
    conn = connect_to_database()
    try:
        cursor = create_cursor(conn)
        cursor.execute("DELETE FROM login_history WHERE user_id = %s", (user_id,))
        conn.commit()
        return jsonify({"deleted": cursor.rowcount}), 200
    finally:
        conn.close()