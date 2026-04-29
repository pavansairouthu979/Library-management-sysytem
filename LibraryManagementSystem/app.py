import os
from flask import Flask, jsonify, request, render_template, session, redirect, url_for
import mysql.connector
from flask_cors import CORS
from datetime import datetime, date
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = 'library-system-secret-key' # Required for sessions
CORS(app) # Enable CORS for all routes

def get_db_connection():
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD"), 
            database=os.getenv("DB_NAME", "library_management")
        )
    except mysql.connector.Error as err:
        print(f"[{datetime.now()}] ERROR: Database connection failed. Details: {err}")
        return None

def normalize_data(data):
    """Convert empty strings to None (NULL in SQL) for database safety."""
    if isinstance(data, dict):
        return {k: (None if v == "" else v) for k, v in data.items()}
    return data

@app.route('/')
def index():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if username == 'library123' and password == '1234':
            session['user'] = username
            return jsonify({"success": True})
        return jsonify({"success": False, "message": "Invalid details"}), 401
        
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

# Books APIs
@app.route('/api/books', methods=['GET', 'POST'])
def manage_books():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        if request.method == 'GET':
            cursor.execute('''
                SELECT b.*, a.name as author_name, p.name as publisher_name, c.category_name 
                FROM books b 
                LEFT JOIN authors a ON b.author_id = a.author_id
                LEFT JOIN publishers p ON b.publisher_id = p.publisher_id
                LEFT JOIN categories c ON b.category_id = c.category_id
            ''')
            books = cursor.fetchall()
            return jsonify(books)
        elif request.method == 'POST':
            data = normalize_data(request.json)
            cursor.execute(
                'INSERT INTO books (title, author_id, publisher_id, category_id, isbn, total_copies, available_copies) VALUES (%s, %s, %s, %s, %s, %s, %s)',
                (data['title'], data['author_id'], data['publisher_id'], data['category_id'], data['isbn'], data['total_copies'], data['total_copies'])
            )
            conn.commit()
            return jsonify({"message": "Book added successfully"}), 201
    except mysql.connector.Error as err:
        print(f"SQL Error in manage_books: {err}")
        return jsonify({"error": f"Database error: {str(err)}"}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/books/<int:id>', methods=['PUT', 'DELETE'])
def manage_book(id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        if request.method == 'PUT':
            data = normalize_data(request.json)
            # Update book and ensure available_copies is adjusted if total_copies changed
            cursor.execute('SELECT total_copies, available_copies FROM books WHERE book_id=%s', (id,))
            book_row = cursor.fetchone()
            if not book_row:
                return jsonify({"error": "Book not found"}), 404
                
            diff = int(data['total_copies']) - book_row[0]
            new_available = book_row[1] + diff
            
            cursor.execute(
                'UPDATE books SET title=%s, author_id=%s, publisher_id=%s, category_id=%s, isbn=%s, total_copies=%s, available_copies=%s WHERE book_id=%s',
                (data['title'], data['author_id'], data['publisher_id'], data['category_id'], data['isbn'], data['total_copies'], new_available, id)
            )
            conn.commit()
            return jsonify({"message": "Book updated successfully"})
        elif request.method == 'DELETE':
            # Cascade delete: Fines -> Loans -> Book
            cursor.execute('DELETE FROM fines WHERE loan_id IN (SELECT loan_id FROM book_loans WHERE book_id=%s)', (id,))
            cursor.execute('DELETE FROM book_loans WHERE book_id=%s', (id,))
            cursor.execute('DELETE FROM books WHERE book_id=%s', (id,))
            conn.commit()
            return jsonify({"message": "Book deleted successfully"})
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

# Utilities for relationships
@app.route('/api/authors', methods=['GET'])
def get_authors():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM authors')
    authors = cursor.fetchall()
    conn.close()
    return jsonify(authors)

@app.route('/api/publishers', methods=['GET'])
def get_publishers():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM publishers')
    publishers = cursor.fetchall()
    conn.close()
    return jsonify(publishers)

@app.route('/api/categories', methods=['GET'])
def get_categories():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM categories')
    categories = cursor.fetchall()
    conn.close()
    return jsonify(categories)

# Members APIs
@app.route('/api/members', methods=['GET', 'POST'])
def manage_members():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        if request.method == 'GET':
            cursor.execute('SELECT * FROM members')
            members = cursor.fetchall()
            for m in members:
                if m.get('join_date'):
                    m['join_date'] = m['join_date'].strftime('%Y-%m-%d')
            return jsonify(members)
        elif request.method == 'POST':
            data = normalize_data(request.json)
            cursor.execute(
                'INSERT INTO members (name, email, phone, join_date) VALUES (%s, %s, %s, CURDATE())',
                (data['name'], data['email'], data['phone'])
            )
            conn.commit()
            return jsonify({"message": "Member added successfully"}), 201
    except mysql.connector.Error as err:
        print(f"SQL Error in manage_members: {err}")
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/members/<int:id>', methods=['PUT', 'DELETE'])
def manage_member(id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        if request.method == 'PUT':
            data = normalize_data(request.json)
            cursor.execute(
                'UPDATE members SET name=%s, email=%s, phone=%s WHERE member_id=%s',
                (data['name'], data['email'], data['phone'], id)
            )
            conn.commit()
            return jsonify({"message": "Member updated successfully"})
        elif request.method == 'DELETE':
            # Cascade delete: Fines -> Loans -> Member
            cursor.execute('DELETE FROM fines WHERE loan_id IN (SELECT loan_id FROM book_loans WHERE member_id=%s)', (id,))
            cursor.execute('DELETE FROM book_loans WHERE member_id=%s', (id,))
            cursor.execute('DELETE FROM members WHERE member_id=%s', (id,))
            conn.commit()
            return jsonify({"message": "Member deleted successfully"})
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

# Loans APIs
@app.route('/api/loans', methods=['GET'])
def get_loans():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT l.*, b.title, m.name as member_name 
        FROM book_loans l
        JOIN books b ON l.book_id = b.book_id
        JOIN members m ON l.member_id = m.member_id
    ''')
    loans = cursor.fetchall()
    for l in loans:
        for f in ['issue_date', 'due_date', 'return_date']:
            if l.get(f):
                l[f] = l[f].strftime('%Y-%m-%d')
    conn.close()
    return jsonify(loans)

@app.route('/api/issue-book', methods=['POST'])
def issue_book():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        data = normalize_data(request.json)
        book_id = data['book_id']
        member_id = data['member_id']
        due_date = data['due_date']
        
        cursor.execute('SELECT available_copies FROM books WHERE book_id = %s', (book_id,))
        book = cursor.fetchone()
        if not book:
            return jsonify({"error": "Book not found"}), 404
        if book['available_copies'] <= 0:
            return jsonify({"error": "Book not available"}), 400
            
        cursor.execute('UPDATE books SET available_copies = available_copies - 1 WHERE book_id = %s', (book_id,))
        cursor.execute(
            'INSERT INTO book_loans (book_id, member_id, issue_date, due_date, status) VALUES (%s, %s, CURDATE(), %s, %s)',
            (book_id, member_id, due_date, 'ISSUED')
        )
        conn.commit()
        return jsonify({"message": "Book issued successfully"}), 201
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/return-book', methods=['POST'])
def return_book():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        data = request.json
        loan_id = data['loan_id']
        
        cursor.execute('SELECT * FROM book_loans WHERE loan_id = %s', (loan_id,))
        loan = cursor.fetchone()
        
        if not loan or loan['status'] == 'RETURNED':
            return jsonify({"error": "Invalid loan or already returned"}), 400
            
        book_id = loan['book_id']
        due_date = loan['due_date']
        today = date.today()
        
        cursor.execute('UPDATE books SET available_copies = available_copies + 1 WHERE book_id = %s', (book_id,))
        
        # Calculate fine if overdue
        fine_amount = 0
        if today > due_date:
            days_overdue = (today - due_date).days
            fine_amount = days_overdue * 10  # Schema amount fits up to 9999.99
            cursor.execute(
                'INSERT INTO fines (loan_id, amount, paid) VALUES (%s, %s, FALSE)',
                (loan_id, fine_amount)
            )
            
        cursor.execute(
            "UPDATE book_loans SET return_date = CURDATE(), status = 'RETURNED' WHERE loan_id = %s",
            (loan_id,)
        )
        conn.commit()
        
        msg = "Book returned successfully."
        if fine_amount > 0:
            msg += f" Fine applied: Rs. {fine_amount}"
        return jsonify({"message": msg})
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

# Fines APIs
@app.route('/api/fines', methods=['GET'])
def get_fines():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT f.*, m.name as member_name, b.title as book_title
        FROM fines f
        JOIN book_loans l ON f.loan_id = l.loan_id
        JOIN members m ON l.member_id = m.member_id
        JOIN books b ON l.book_id = b.book_id
    ''')
    fines = cursor.fetchall()
    for f in fines:
        if isinstance(f['amount'], object):
            try:
                f['amount'] = float(f['amount'])
            except:
                pass
    conn.close()
    return jsonify(fines)

@app.route('/api/pay-fine', methods=['POST'])
def pay_fine():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        data = request.json
        fine_id = data['fine_id']
        cursor.execute('UPDATE fines SET paid = TRUE WHERE fine_id = %s', (fine_id,))
        conn.commit()
        return jsonify({"message": "Fine paid successfully"})
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 400
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/stats/today', methods=['GET'])
def get_today_stats():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Books Issued Today
        cursor.execute('SELECT COUNT(*) as issued FROM book_loans WHERE DATE(issue_date) = CURDATE()')
        issued = cursor.fetchone()['issued']
        
        # Books Returned Today
        cursor.execute('SELECT COUNT(*) as returned FROM book_loans WHERE DATE(return_date) = CURDATE()')
        returned = cursor.fetchone()['returned']
        
        # New Members Today
        cursor.execute('SELECT COUNT(*) as new_members FROM members WHERE DATE(join_date) = CURDATE()')
        new_members = cursor.fetchone()['new_members']
        
        conn.close()
        return jsonify({
            "issued": issued,
            "returned": returned,
            "new_members": new_members
        })
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 500

@app.route('/api/health')
def health_check():
    try:
        conn = get_db_connection()
        if conn:
            conn.close()
            return jsonify({"status": "online", "database": "connected"})
        else:
            return jsonify({"status": "error", "message": "Database disconnected"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
