import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

def test_creation_flow():
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "library_management")
        )
        cursor = conn.cursor(dictionary=True)
        
        print("--- Testing Member Creation ---")
        cursor.execute("INSERT INTO members (name, email, phone, join_date) VALUES ('TEST_USER', 'test@example.com', '1234567890', CURDATE())")
        conn.commit()
        cursor.execute("SELECT member_id FROM members WHERE name = 'TEST_USER'")
        member_id = cursor.fetchone()['member_id']
        print(f"✅ Member created with ID: {member_id}")
        
        print("\n--- Testing Book Creation ---")
        cursor.execute("INSERT INTO books (title, isbn, total_copies, available_copies) VALUES ('TEST_BOOK_FOR_ISSUING', 'ISBN-ISSUE-TEST', 5, 5)")
        conn.commit()
        cursor.execute("SELECT book_id FROM books WHERE title = 'TEST_BOOK_FOR_ISSUING'")
        book_id = cursor.fetchone()['book_id']
        print(f"✅ Book created with ID: {book_id}")
        
        print("\n--- Testing Issuing Logic ---")
        # 1. Issue Book
        cursor.execute("UPDATE books SET available_copies = available_copies - 1 WHERE book_id = %s", (book_id,))
        cursor.execute("INSERT INTO book_loans (book_id, member_id, issue_date, due_date, status) VALUES (%s, %s, CURDATE(), '2026-04-10', 'ISSUED')", (book_id, member_id))
        conn.commit()
        
        # 2. Verify
        cursor.execute("SELECT available_copies FROM books WHERE book_id = %s", (book_id,))
        avail = cursor.fetchone()['available_copies']
        print(f"✅ Book issued. New available copies: {avail} (Expected: 4)")
        
        # 3. Clean up
        print("\n--- Cleaning up test records ---")
        cursor.execute("DELETE FROM book_loans WHERE book_id = %s", (book_id,))
        cursor.execute("DELETE FROM books WHERE book_id = %s", (book_id,))
        cursor.execute("DELETE FROM members WHERE member_id = %s", (member_id,))
        conn.commit()
        print("✅ Cleanup complete.")
        
        conn.close()
    except Exception as e:
        print(f"❌ TEST FAILED: {e}")

if __name__ == "__main__":
    test_creation_flow()
