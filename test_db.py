import mysql.connector

def test_connection():
    try:
        # Connect to MySQL database (XAMPP)
        db = mysql.connector.connect(
            host="localhost",
            user="root",       # Default XAMPP username
            password="",       # Leave empty if no password is set
            database="chatbot_db",
            port=3306          # Default MySQL port for XAMPP
        )

        if db.is_connected():
            print("✅ Database connection successful!\n")

            cursor = db.cursor()
            cursor.execute("SHOW TABLES;")
            tables = cursor.fetchall()

            if tables:
                print("📋 Tables in chatbot_db:")
                for (table_name,) in tables:
                    print("   -", table_name)
            else:
                print("⚠️ No tables found in chatbot_db.")

            # Test a simple query to confirm the 'users' table works
            cursor.execute("DESCRIBE users;")
            print("\n🧩 'users' table structure:")
            for row in cursor.fetchall():
                print("   ", row)

            cursor.close()
            db.close()
            print("\n✅ Connection closed successfully.")

        else:
            print("❌ Connection failed.")

    except mysql.connector.Error as e:
        print(f"❌ MySQL Error: {e}")

if __name__ == "__main__":
    test_connection()
