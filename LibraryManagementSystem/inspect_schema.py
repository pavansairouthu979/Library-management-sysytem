import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

def describe_db():
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "library_management")
        )
        cursor = conn.cursor()
        
        tables = ['books', 'members', 'book_loans', 'fines']
        for table in tables:
            print(f"\n--- {table} ---")
            cursor.execute(f"DESCRIBE {table}")
            for row in cursor.fetchall():
                print(row)
        
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    describe_db()
