"""
Database Migration Script
Run this ONCE to add the new deadline column to existing database
"""

import sqlite3
import os

DB_FILE = "data/contributions.db"  # Update this to match your DB_PATH in config.py

def migrate_database():
    """Add deadline column to special_projects table if it doesn't exist"""
    
    if not os.path.exists(DB_FILE):
        print(f"❌ Database file '{DB_FILE}' not found!")
        print("The database will be created automatically when you run the app.")
        return
    
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Check if special_projects table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='special_projects'
        """)
        
        if not cursor.fetchone():
            print("ℹ️  special_projects table doesn't exist yet - it will be created automatically.")
            conn.close()
            return
        
        # Check if deadline column already exists
        cursor.execute("PRAGMA table_info(special_projects)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'deadline' in columns:
            print("✅ deadline column already exists - no migration needed!")
        else:
            # Add the deadline column
            cursor.execute("ALTER TABLE special_projects ADD COLUMN deadline TEXT")
            conn.commit()
            print("✅ Successfully added 'deadline' column to special_projects table!")
        
        # Check if special_project_income table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='special_project_income'
        """)
        
        if not cursor.fetchone():
            print("ℹ️  Creating special_project_income table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS special_project_income (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    income_source TEXT NOT NULL,
                    amount REAL NOT NULL,
                    description TEXT,
                    date TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES special_projects(id)
                )
            """)
            conn.commit()
            print("✅ Successfully created special_project_income table!")
        else:
            print("✅ special_project_income table already exists!")
        
        conn.close()
        print("\n🎉 Database migration completed successfully!")
        print("You can now run your app with the new features.")
        
    except Exception as e:
        print(f"❌ Migration error: {e}")
        print("\nAlternative: Delete the database file and let the app recreate it:")
        print(f"   rm {DB_FILE}")

if __name__ == "__main__":
    print("=" * 60)
    print("DATABASE MIGRATION SCRIPT")
    print("=" * 60)
    print(f"Target database: {DB_FILE}\n")
    
    migrate_database()
    
    print("\n" + "=" * 60)