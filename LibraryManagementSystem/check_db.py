import mysql.connector

try:
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='Nithish@11022007'
    )
    cursor = conn.cursor()
    cursor.execute("SHOW DATABASES LIKE 'library_management'")
    if not cursor.fetchone():
        print("Database 'library_management' does not exist.")
    else:
        print("Database 'library_management' exists.")
        
        # Connect to DB and check tables
        conn.database = 'library_management'
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print(f"Tables found: {[t[0] for t in tables]}")
        
    conn.close()
except Exception as e:
    print(f"Error: {e}")
