import mysql.connector
import os
from dotenv import load_dotenv
import time

load_dotenv()

def verify_persistence():
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "library_management")
        )
        cursor = conn.cursor(dictionary=True)
        
        # 1. Create a dummy test book if it doesn't exist
        print("Creating/Ensuring test book exists...")
        cursor.execute("SELECT book_id FROM books WHERE title = 'PERSISTENCE_TEST_BOOK'")
        row = cursor.fetchone()
        
        if not row:
            cursor.execute("INSERT INTO books (title, isbn, total_copies, available_copies) VALUES ('PERSISTENCE_TEST_BOOK', 'TEST-123', 1, 1)")
            conn.commit()
            cursor.execute("SELECT book_id FROM books WHERE title = 'PERSISTENCE_TEST_BOOK'")
            row = cursor.fetchone()
        
        test_id = row['book_id']
        new_title = f"PERSISTENCE_TEST_UPDATED_{int(time.time())}"
        
        # 2. Perform Update
        print(f"Updating book {test_id} to '{new_title}'...")
        cursor.execute("UPDATE books SET title = %s WHERE book_id = %s", (new_title, test_id))
        conn.commit()
        
        # 3. Read back immediately
        cursor.execute("SELECT title FROM books WHERE book_id = %s", (test_id,))
        updated_title = cursor.fetchone()['title']
        
        if updated_title == new_title:
            print("✅ SUCCESS: Data updated and read back successfully.")
        else:
            print(f"❌ FAILURE: Expected '{new_title}', but got '{updated_title}'.")
            
        conn.close()
    except Exception as e:
        print(f"❌ ERROR reaching database: {e}")

if __name__ == "__main__":
    verify_persistence()
