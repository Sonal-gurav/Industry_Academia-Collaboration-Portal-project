
from getpass import getpass
from db import get_db_connection
from werkzeug.security import generate_password_hash

email = "teststudent@example.com"
password = getpass("Enter a NEW password (at least 8 characters): ")

if len(password) < 8:
    print("Password must be at least 8 characters.")
else:
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "UPDATE users SET password = %s WHERE email = %s",
            (generate_password_hash(password), email)
        )

        connection.commit()

        if cursor.rowcount == 1:
            print("Password reset successfully!")
        else:
            print("Student account not found.")

    except Exception:
        if connection:
            connection.rollback()
        print("Password reset failed. Check the database connection.")

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()
