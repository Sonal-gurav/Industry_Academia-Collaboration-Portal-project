
import mysql.connector

def get_db_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Sonal@1301",
        database="academia_portal",
        port=3306
    )
    return connection
