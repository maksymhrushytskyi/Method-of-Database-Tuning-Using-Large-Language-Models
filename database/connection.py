import mysql.connector
from mysql.connector import Error


def connect_to_database(host, port, user, password, database):
    try:
        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            connection_timeout=10,
        )
        return connection
    except Error as e:
        print(f"Error MySQL: {e}")
        return None