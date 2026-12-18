import mysql.connector

def get_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="password123",
            database="student_management",
            port=3306
        )
        return conn

    except mysql.connector.Error as error:
        print("Database Connection Error:", error)
        return None