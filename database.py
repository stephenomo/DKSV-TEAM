# database.py
"""Database operations for contributions"""

import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text
from config import DB_PATH, DIVISION_FACTOR

import sqlite3

def ensure_role_column():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    # Check if 'role' column exists
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]

    if 'role' not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN role TEXT;")
        print("✅ Added 'role' column.")
    else:
        print("ℹ️ 'role' column already exists — skipping.")

    conn.commit()
    conn.close()



def get_engine():
    """Create and return database engine"""
    return create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})


def init_db():
    """Initialize database tables"""
    engine = get_engine()
    with engine.begin() as conn:
        # Regular contributions table
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS contributions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member TEXT NOT NULL,
            amount REAL NOT NULL,
            month TEXT NOT NULL,
            date TEXT NOT NULL
        )
        """))
        
        # Special projects table
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS special_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            description TEXT,
            target_amount REAL,
            deadline TEXT,
            document_path TEXT,
            document_name TEXT,
            created_date TEXT NOT NULL,
            status TEXT DEFAULT 'active'
        )
        """))
        
        # Special project contributions table
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS special_project_contributions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            member TEXT NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES special_projects(id)
        )
        """))
        
        # Special project income table
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS special_project_income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            income_source TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            date TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES special_projects(id)
        )
        """))


def normalize_amount(amount):
    """Normalize amount by division factor"""
    return float(amount) / DIVISION_FACTOR


def add_contribution(member, amount, month):
    """Add a new contribution to database"""
    engine = get_engine()
    now = datetime.utcnow().isoformat()
    divided_amount = normalize_amount(amount)
    member = member.strip().capitalize()
    month = month.strip().capitalize()
    
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO contributions (member, amount, month, date)
            VALUES (:m, :a, :mo, :d)
        """), {"m": member, "a": divided_amount, "mo": month, "d": now})


def get_all_contributions():
    """Retrieve all contributions as DataFrame"""
    engine = get_engine()
    return pd.read_sql("SELECT * FROM contributions ORDER BY date DESC", engine)


def delete_entry(entry_id):
    """Delete a contribution entry by ID
    
    Args:
        entry_id: The ID of the entry to delete
        
    Returns:
        bool: True if deletion was successful, False otherwise
    """
    try:
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM contributions WHERE id = :id"), 
                {"id": int(entry_id)}
            )
            # Check if any rows were affected
            return result.rowcount > 0
    except Exception as e:
        print(f"Error deleting entry: {e}")
        return False


def import_contributions_from_excel(file):
    """
    Import contributions from Excel file
    
    Args:
        file: Uploaded Excel file object
        
    Returns:
        tuple: (success_count, error_list)
    """
    try:
        # Read Excel file
        df = pd.read_excel(file)
        
        # Required columns
        required_cols = ['member', 'amount', 'month']
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            return 0, [f"Missing required columns: {', '.join(missing_cols)}"]
        
        success_count = 0
        errors = []
        
        # Process each row
        for idx, row in df.iterrows():
            try:
                member = str(row['member']).strip()
                amount = float(row['amount'])
                month = str(row['month']).strip()
                
                if not member or not month or amount <= 0:
                    errors.append(f"Row {idx + 2}: Invalid data")
                    continue
                
                add_contribution(member, amount, month)
                success_count += 1
                
            except Exception as e:
                errors.append(f"Row {idx + 2}: {str(e)}")
        
        return success_count, errors
        
    except Exception as e:
        return 0, [f"Error reading Excel file: {str(e)}"]


def export_contributions_to_excel():
    """
    Export all contributions to Excel format
    
    Returns:
        bytes: Excel file as bytes
    """
    df = get_all_contributions()
    
    # Create Excel file in memory
    from io import BytesIO
    output = BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Contributions')
    
    return output.getvalue()


# ==================== SPECIAL PROJECTS FUNCTIONS ====================

def create_special_project(project_name, description, target_amount, deadline=None, document_file=None):
    """
    Create a new special project
    
    Args:
        project_name (str): Name of the project
        description (str): Project description
        target_amount (float): Target fundraising amount (will be divided by DIVISION_FACTOR)
        deadline (str): Project deadline date
        document_file: Uploaded file object (Word/PDF)
        
    Returns:
        int: Project ID if successful, None otherwise
    """
    try:
        import os
        now = datetime.utcnow().isoformat()
        document_path = None
        document_name = None
        
        # Normalize target amount
        divided_target = normalize_amount(target_amount)
        
        # Save document if provided
        if document_file is not None:
            # Create documents directory if it doesn't exist
            docs_dir = "project_documents"
            os.makedirs(docs_dir, exist_ok=True)
            
            # Save file with unique name
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_ext = os.path.splitext(document_file.name)[1]
            safe_project_name = "".join(c for c in project_name if c.isalnum() or c in (' ', '-', '_')).strip()
            document_name = document_file.name
            document_path = os.path.join(docs_dir, f"{safe_project_name}_{timestamp}{file_ext}")
            
            with open(document_path, "wb") as f:
                f.write(document_file.getbuffer())
        
        # Insert into database
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(text("""
                INSERT INTO special_projects 
                (project_name, description, target_amount, deadline, document_path, document_name, created_date)
                VALUES (:name, :desc, :target, :deadline, :doc_path, :doc_name, :date)
            """), {
                "name": project_name.strip(),
                "desc": description.strip() if description else "",
                "target": divided_target,
                "deadline": deadline,
                "doc_path": document_path,
                "doc_name": document_name,
                "date": now
            })
            return result.lastrowid
    except Exception as e:
        print(f"Error creating project: {e}")
        return None


def get_all_special_projects():
    """Get all special projects"""
    engine = get_engine()
    return pd.read_sql("SELECT * FROM special_projects ORDER BY created_date DESC", engine)


def get_special_project_contributions(project_id):
    """Get all contributions for a specific project"""
    engine = get_engine()
    return pd.read_sql(
        "SELECT * FROM special_project_contributions WHERE project_id = ? ORDER BY date DESC",
        engine,
        params=(project_id,)
    )


def add_special_project_contribution(project_id, member, amount):
    """Add contribution to a special project"""
    engine = get_engine()
    now = datetime.utcnow().isoformat()
    divided_amount = normalize_amount(amount)
    member = member.strip().capitalize()
    
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO special_project_contributions (project_id, member, amount, date)
            VALUES (:pid, :m, :a, :d)
        """), {"pid": int(project_id), "m": member, "a": divided_amount, "d": now})


def delete_special_project(project_id):
    """Delete a special project and all its contributions"""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            # Delete contributions first
            conn.execute(
                text("DELETE FROM special_project_contributions WHERE project_id = :id"),
                {"id": int(project_id)}
            )
            # Delete project
            result = conn.execute(
                text("DELETE FROM special_projects WHERE id = :id"),
                {"id": int(project_id)}
            )
            return result.rowcount > 0
    except Exception as e:
        print(f"Error deleting project: {e}")
        return False


def delete_special_project_contribution(contribution_id):
    """Delete a contribution from special project"""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM special_project_contributions WHERE id = :id"),
                {"id": int(contribution_id)}
            )
            return result.rowcount > 0
    except Exception as e:
        print(f"Error deleting contribution: {e}")
        return False


def update_project_status(project_id, status):
    """Update project status (active/completed/cancelled)"""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(
                text("UPDATE special_projects SET status = :status WHERE id = :id"),
                {"status": status, "id": int(project_id)}
            )
            return result.rowcount > 0
    except Exception as e:
        print(f"Error updating status: {e}")
        return False


def add_project_income(project_id, income_source, amount, description=None):
    """Add income/revenue to a special project"""
    try:
        engine = get_engine()
        now = datetime.utcnow().isoformat()
        divided_amount = normalize_amount(amount)
        
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO special_project_income (project_id, income_source, amount, description, date)
                VALUES (:pid, :source, :amt, :desc, :date)
            """), {
                "pid": int(project_id),
                "source": income_source.strip(),
                "amt": divided_amount,
                "desc": description.strip() if description else "",
                "date": now
            })
        return True
    except Exception as e:
        print(f"Error adding income: {e}")
        return False


def get_project_income(project_id):
    """Get all income entries for a project"""
    engine = get_engine()
    return pd.read_sql(
        "SELECT * FROM special_project_income WHERE project_id = ? ORDER BY date DESC",
        engine,
        params=(project_id,)
    )


def delete_project_income(income_id):
    """Delete an income entry"""
    try:
        engine = get_engine()
        with engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM special_project_income WHERE id = :id"),
                {"id": int(income_id)}
            )
            return result.rowcount > 0
    except Exception as e:
        print(f"Error deleting income: {e}")
        return False


def get_project_financial_summary(project_id):
    """Get complete financial summary for a project"""
    contributions_df = get_special_project_contributions(project_id)
    income_df = get_project_income(project_id)
    
    total_contributions = contributions_df['amount'].sum() if not contributions_df.empty else 0
    total_income = income_df['amount'].sum() if not income_df.empty else 0
    total_funds = total_contributions + total_income
    
    return {
        'contributions': total_contributions,
        'income': total_income,
        'total': total_funds,
        'contributions_count': len(contributions_df),
        'income_count': len(income_df)
    }