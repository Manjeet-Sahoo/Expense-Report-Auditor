"""
SQLite database operations for the Expense Report Auditor.
Handles database connection, table creation, and CRUD operations.
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path


# Database file path
DB_PATH = Path(__file__).parent / "shop_auditor.db"


def get_connection() -> sqlite3.Connection:
    """Get a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn


def init_database() -> None:
    """Initialize the database with required tables."""
    conn = get_connection()
    cursor = conn.cursor()

    # Create invoices table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT NOT NULL,
            supplier_name TEXT NOT NULL,
            supplier_gstin TEXT,
            invoice_date TEXT NOT NULL,
            due_date TEXT,
            category TEXT NOT NULL,
            description TEXT,
            subtotal REAL NOT NULL,
            tax_rate REAL DEFAULT 0.0,
            tax_amount REAL DEFAULT 0.0,
            total_amount REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            approval_status TEXT DEFAULT 'pending',
            notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create audit_results table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            invoice_number TEXT NOT NULL,
            check_type TEXT NOT NULL,
            result TEXT NOT NULL,
            details TEXT,
            severity TEXT DEFAULT 'info',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invoice_id) REFERENCES invoices (id)
        )
    """)

    # Create shop_policies table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shop_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            max_amount REAL,
            description TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create agent_memory table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_key TEXT UNIQUE NOT NULL,
            memory_value TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            importance INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def seed_demo_data() -> None:
    """Seed the database with 30 fictional invoices if empty."""
    conn = get_connection()
    cursor = conn.cursor()

    # Check if invoices already exist
    cursor.execute("SELECT COUNT(*) FROM invoices")
    count = cursor.fetchone()[0]

    if count > 0:
        conn.close()
        return

    # Import demo data generator
    from demo_data import generate_demo_invoices
    invoices = generate_demo_invoices()

    for inv in invoices:
        cursor.execute("""
            INSERT INTO invoices (
                invoice_number, supplier_name, supplier_gstin, invoice_date, due_date,
                category, description, subtotal, tax_rate, tax_amount, total_amount,
                status, approval_status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            inv["invoice_number"], inv["supplier_name"], inv["supplier_gstin"],
            inv["invoice_date"], inv["due_date"], inv["category"], inv["description"],
            inv["subtotal"], inv["tax_rate"], inv["tax_amount"], inv["total_amount"],
            inv["status"], inv["approval_status"], inv["notes"]
        ))

    # Seed shop policies
    policies = [
        ("Max Office Supplies", "Office Supplies", 5000.0, "Maximum amount for office supplies per invoice"),
        ("Max Equipment", "Equipment", 50000.0, "Maximum amount for equipment per invoice"),
        ("Max Maintenance", "Maintenance", 15000.0, "Maximum amount for maintenance per invoice"),
        ("Max Packaging", "Packaging Materials", 10000.0, "Maximum amount for packaging per invoice"),
        ("Max Transportation", "Transportation", 20000.0, "Maximum amount for transportation per invoice"),
        ("Max Electricity", "Electricity", 30000.0, "Maximum amount for electricity per invoice"),
        ("Max Inventory", "Product Inventory", 100000.0, "Maximum amount for inventory per invoice"),
        ("GST Rate Standard", "Tax", 18.0, "Standard GST rate for most items"),
        ("Duplicate Check", "Validation", 0.0, "Flag duplicate invoice numbers"),
        ("Calculation Check", "Validation", 0.0, "Verify subtotal + tax = total"),
    ]

    for policy in policies:
        cursor.execute("""
            INSERT OR IGNORE INTO shop_policies (policy_name, category, max_amount, description)
            VALUES (?, ?, ?, ?)
        """, policy)

    conn.commit()
    conn.close()


# Invoice operations
def get_all_invoices() -> List[Dict[str, Any]]:
    """Get all invoices from the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM invoices ORDER BY invoice_date DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_invoice_by_id(invoice_id: int) -> Optional[Dict[str, Any]]:
    """Get a specific invoice by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_invoice_by_number(invoice_number: str) -> Optional[Dict[str, Any]]:
    """Get a specific invoice by invoice number."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM invoices WHERE invoice_number = ?", (invoice_number,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def search_invoices_by_supplier(supplier_name: str) -> List[Dict[str, Any]]:
    """Search invoices by supplier name (partial match)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM invoices WHERE supplier_name LIKE ? ORDER BY invoice_date DESC", (f"%{supplier_name}%",))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_invoice_approval(invoice_id: int, approval_status: str, notes: str = "") -> bool:
    """Update invoice approval status (requires human approval)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE invoices SET approval_status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (approval_status, notes, invoice_id))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


# Audit results operations
def save_audit_result(invoice_id: int, invoice_number: str, check_type: str, 
                      result: str, details: str = "", severity: str = "info") -> int:
    """Save an audit result."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO audit_results (invoice_id, invoice_number, check_type, result, details, severity)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (invoice_id, invoice_number, check_type, result, details, severity))
    conn.commit()
    result_id = cursor.lastrowid
    conn.close()
    return result_id


def get_audit_results(invoice_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Get audit results, optionally filtered by invoice."""
    conn = get_connection()
    cursor = conn.cursor()
    if invoice_id:
        cursor.execute("SELECT * FROM audit_results WHERE invoice_id = ? ORDER BY created_at DESC", (invoice_id,))
    else:
        cursor.execute("SELECT * FROM audit_results ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_flagged_invoices() -> List[Dict[str, Any]]:
    """Get invoices with flagged audit results."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT i.* FROM invoices i
        JOIN audit_results ar ON i.id = ar.invoice_id
        WHERE ar.severity IN ('warning', 'error')
        ORDER BY i.invoice_date DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# Shop policies operations
def get_all_policies() -> List[Dict[str, Any]]:
    """Get all active shop policies."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shop_policies WHERE is_active = 1 ORDER BY category")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_policy_by_category(category: str) -> Optional[Dict[str, Any]]:
    """Get policy for a specific category."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shop_policies WHERE category = ? AND is_active = 1", (category,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def add_policy(policy_name: str, category: str, max_amount: float, description: str) -> int:
    """Add a new shop policy."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO shop_policies (policy_name, category, max_amount, description)
        VALUES (?, ?, ?, ?)
    """, (policy_name, category, max_amount, description))
    conn.commit()
    policy_id = cursor.lastrowid
    conn.close()
    return policy_id


# Agent memory operations
def save_memory(key: str, value: str, category: str = "general", importance: int = 1) -> None:
    """Save a memory entry."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO agent_memory (memory_key, memory_value, category, importance, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (key, value, category, importance))
    conn.commit()
    conn.close()


def get_memory(key: str) -> Optional[str]:
    """Retrieve a memory entry by key."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT memory_value FROM agent_memory WHERE memory_key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row["memory_value"] if row else None


def search_memory(keyword: str) -> List[Dict[str, Any]]:
    """Search memory entries by keyword."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM agent_memory 
        WHERE memory_key LIKE ? OR memory_value LIKE ? OR category LIKE ?
        ORDER BY importance DESC, updated_at DESC
    """, (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_memory(category: Optional[str] = None) -> List[Dict[str, Any]]:
    """Get all memory entries, optionally filtered by category."""
    conn = get_connection()
    cursor = conn.cursor()
    if category:
        cursor.execute("SELECT * FROM agent_memory WHERE category = ? ORDER BY importance DESC, updated_at DESC", (category,))
    else:
        cursor.execute("SELECT * FROM agent_memory ORDER BY importance DESC, updated_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# Utility functions
def find_duplicate_invoices() -> List[Dict[str, Any]]:
    """Find invoices with duplicate invoice numbers."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT invoice_number, COUNT(*) as count, GROUP_CONCAT(id) as ids
        FROM invoices
        GROUP BY invoice_number
        HAVING COUNT(*) > 1
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def check_invoice_calculations(invoice: Dict[str, Any]) -> Dict[str, Any]:
    """Verify invoice calculations: subtotal + tax = total."""
    subtotal = invoice["subtotal"]
    tax_rate = invoice["tax_rate"]
    tax_amount = invoice["tax_amount"]
    total = invoice["total_amount"]

    expected_tax = round(subtotal * tax_rate / 100, 2)
    expected_total = round(subtotal + expected_tax, 2)

    tax_match = abs(tax_amount - expected_tax) < 0.01
    total_match = abs(total - expected_total) < 0.01

    return {
        "tax_correct": tax_match,
        "total_correct": total_match,
        "expected_tax": expected_tax,
        "expected_total": expected_total,
        "actual_tax": tax_amount,
        "actual_total": total
    }


# Initialize database on import
init_database()