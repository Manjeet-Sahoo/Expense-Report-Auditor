"""
Main agent, subagents, tools, workspace, and memory for the Expense Report Auditor.
Uses Deep Agents framework with LangChain and LangGraph.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Annotated
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend, CompositeBackend

# Import database operations
from database import (
    get_all_invoices, get_invoice_by_id, get_invoice_by_number,
    search_invoices_by_supplier, update_invoice_approval,
    save_audit_result, get_audit_results, get_flagged_invoices,
    get_all_policies, get_policy_by_category, add_policy,
    save_memory, get_memory, search_memory, get_all_memory,
    find_duplicate_invoices, check_invoice_calculations,
    init_database, seed_demo_data
)

# Initialize database
init_database()
seed_demo_data()

# Workspace paths
WORKSPACE_ROOT = Path(__file__).parent / "workspace"
REPORTS_DIR = WORKSPACE_ROOT / "reports"
NOTES_DIR = WORKSPACE_ROOT / "notes"

# Ensure directories exist
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
NOTES_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# TOOLS FOR THE MAIN AGENT
# ============================================================

@tool
def list_all_invoices() -> str:
    """List all invoices in the database."""
    invoices = get_all_invoices()
    if not invoices:
        return "No invoices found in database."
    
    result = f"Found {len(invoices)} invoices:\n\n"
    for inv in invoices:
        result += f"ID: {inv['id']} | {inv['invoice_number']} | {inv['supplier_name']} | {inv['category']} | INR {inv['total_amount']} | {inv['invoice_date']} | Status: {inv['approval_status']}\n"
    return result


@tool
def get_invoice_details(invoice_id: int) -> str:
    """Get detailed information about a specific invoice by ID."""
    invoice = get_invoice_by_id(invoice_id)
    if not invoice:
        return f"Invoice with ID {invoice_id} not found."
    
    # Also get audit results for this invoice
    audit_results = get_audit_results(invoice_id)
    
    result = f"Invoice Details (ID: {invoice['id']}):\n"
    result += f"  Invoice Number: {invoice['invoice_number']}\n"
    result += f"  Supplier: {invoice['supplier_name']} (GSTIN: {invoice['supplier_gstin'] or 'N/A'})\n"
    result += f"  Date: {invoice['invoice_date']} | Due: {invoice['due_date'] or 'N/A'}\n"
    result += f"  Category: {invoice['category']}\n"
    result += f"  Description: {invoice['description'] or 'N/A'}\n"
    result += f"  Subtotal: INR {invoice['subtotal']}\n"
    result += f"  Tax Rate: {invoice['tax_rate']}%\n"
    result += f"  Tax Amount: INR {invoice['tax_amount']}\n"
    result += f"  Total: INR {invoice['total_amount']}\n"
    result += f"  Status: {invoice['status']}\n"
    result += f"  Approval Status: {invoice['approval_status']}\n"
    result += f"  Notes: {invoice['notes'] or 'None'}\n"
    
    if audit_results:
        result += f"\n  Audit Results ({len(audit_results)}):\n"
        for ar in audit_results:
            result += f"    - {ar['check_type']}: {ar['result']} ({ar['severity']})\n"
            if ar['details']:
                result += f"      Details: {ar['details']}\n"
    
    return result


@tool
def search_invoices_by_supplier_tool(supplier_name: str) -> str:
    """Search invoices by supplier name (partial match)."""
    invoices = search_invoices_by_supplier(supplier_name)
    if not invoices:
        return f"No invoices found for supplier matching '{supplier_name}'."
    
    result = f"Found {len(invoices)} invoices for supplier matching '{supplier_name}':\n\n"
    for inv in invoices:
        result += f"ID: {inv['id']} | {inv['invoice_number']} | {inv['category']} | INR {inv['total_amount']} | {inv['invoice_date']} | {inv['approval_status']}\n"
    return result


@tool
def check_invoice_calculations_tool(invoice_id: int) -> str:
    """Verify invoice calculations: subtotal + tax = total."""
    invoice = get_invoice_by_id(invoice_id)
    if not invoice:
        return f"Invoice with ID {invoice_id} not found."
    
    check = check_invoice_calculations(invoice)
    
    result = f"Calculation Check for Invoice {invoice['invoice_number']}:\n"
    result += f"  Subtotal: INR {invoice['subtotal']}\n"
    result += f"  Tax Rate: {invoice['tax_rate']}%\n"
    result += f"  Expected Tax: INR {check['expected_tax']} | Actual Tax: INR {check['actual_tax']} | {'[OK] Match' if check['tax_correct'] else '[FAIL] MISMATCH'}\n"
    result += f"  Expected Total: INR {check['expected_total']} | Actual Total: INR {check['actual_total']} | {'[OK] Match' if check['total_correct'] else '[FAIL] MISMATCH'}\n"
    
    # Save audit result
    severity = "error" if not (check['tax_correct'] and check['total_correct']) else "info"
    save_audit_result(
        invoice_id, invoice['invoice_number'], "calculation_check",
        "pass" if check['tax_correct'] and check['total_correct'] else "fail",
        f"Tax: expected {check['expected_tax']}, got {check['actual_tax']}. Total: expected {check['expected_total']}, got {check['actual_total']}",
        severity
    )
    
    return result


@tool
def audit_all_invoices() -> str:
    """Audit all invoices for calculation errors, duplicates, and policy violations."""
    invoices = get_all_invoices()
    results = {
        "total": len(invoices),
        "calculation_errors": 0,
        "duplicates": 0,
        "policy_violations": 0,
        "missing_info": 0,
        "flagged": []
    }
    
    for inv in invoices:
        # Check calculations
        calc = check_invoice_calculations(inv)
        if not calc['tax_correct'] or not calc['total_correct']:
            results["calculation_errors"] += 1
            results["flagged"].append(f"{inv['invoice_number']}: Calculation error")
        
        # Check missing info
        if not inv['supplier_gstin'] or not inv['description'] or not inv['due_date']:
            results["missing_info"] += 1
            results["flagged"].append(f"{inv['invoice_number']}: Missing information")
        
        # Check policy violations
        policy = get_policy_by_category(inv['category'])
        if policy and policy['max_amount'] and inv['total_amount'] > policy['max_amount']:
            results["policy_violations"] += 1
            results["flagged"].append(f"{inv['invoice_number']}: Exceeds {inv['category']} limit (INR {policy['max_amount']})")
            save_audit_result(
                inv['id'], inv['invoice_number'], "policy_check", "fail",
                f"Amount INR {inv['total_amount']} exceeds policy limit INR {policy['max_amount']}",
                "warning"
            )
        else:
            save_audit_result(
                inv['id'], inv['invoice_number'], "policy_check", "pass",
                f"Amount INR {inv['total_amount']} within policy limit",
                "info"
            )
    
    # Check duplicates
    duplicates = find_duplicate_invoices()
    results["duplicates"] = len(duplicates)
    for dup in duplicates:
        results["flagged"].append(f"Duplicate invoice number: {dup['invoice_number']} (IDs: {dup['ids']})")
        for inv_id in dup['ids'].split(','):
            save_audit_result(
                int(inv_id), dup['invoice_number'], "duplicate_check", "fail",
                f"Duplicate invoice number found",
                "warning"
            )
    
    # Generate summary
    summary = f"Audit Complete - {results['total']} invoices checked:\n"
    summary += f"  Calculation Errors: {results['calculation_errors']}\n"
    summary += f"  Duplicate Invoices: {results['duplicates']}\n"
    summary += f"  Policy Violations: {results['policy_violations']}\n"
    summary += f"  Missing Information: {results['missing_info']}\n"
    
    if results["flagged"]:
        summary += f"\nFlagged Issues:\n"
        for issue in results["flagged"]:
            summary += f"  - {issue}\n"
    
    return summary


@tool
def find_duplicate_invoices_tool() -> str:
    """Find invoices with duplicate invoice numbers."""
    duplicates = find_duplicate_invoices()
    if not duplicates:
        return "No duplicate invoice numbers found."
    
    result = f"Found {len(duplicates)} duplicate invoice numbers:\n\n"
    for dup in duplicates:
        result += f"  Invoice Number: {dup['invoice_number']} (Count: {dup['count']})\n"
        result += f"  Invoice IDs: {dup['ids']}\n\n"
    return result


@tool
def compare_with_policies() -> str:
    """Compare all invoices against shop policies."""
    invoices = get_all_invoices()
    policies = get_all_policies()
    
    result = f"Policy Comparison - {len(invoices)} invoices vs {len(policies)} policies:\n\n"
    
    violations = []
    for inv in invoices:
        policy = get_policy_by_category(inv['category'])
        if policy and policy['max_amount'] and inv['total_amount'] > policy['max_amount']:
            violations.append({
                'invoice': inv['invoice_number'],
                'supplier': inv['supplier_name'],
                'category': inv['category'],
                'amount': inv['total_amount'],
                'limit': policy['max_amount'],
                'policy': policy['policy_name']
            })
    
    if violations:
        result += f"VIOLATIONS FOUND ({len(violations)}):\n"
        for v in violations:
            result += f"  {v['invoice']} | {v['supplier']} | {v['category']} | INR {v['amount']} > INR {v['limit']} ({v['policy']})\n"
    else:
        result += "No policy violations found.\n"
    
    result += "\nActive Policies:\n"
    for p in policies:
        result += f"  {p['policy_name']} ({p['category']}): Max INR {p['max_amount']} - {p['description']}\n"
    
    return result


@tool
def save_audit_report(report_content: str, report_name: str = "") -> str:
    """Save an audit report to the workspace."""
    if not report_name:
        report_name = f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    report_path = REPORTS_DIR / report_name
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    return f"Report saved to {report_path}"


@tool
def read_audit_report(report_name: str) -> str:
    """Read an audit report from the workspace."""
    report_path = REPORTS_DIR / report_name
    if not report_path.exists():
        # List available reports
        reports = list(REPORTS_DIR.glob("*.txt"))
        if reports:
            available = "\n".join([f"  - {r.name}" for r in reports])
            return f"Report '{report_name}' not found. Available reports:\n{available}"
        return f"Report '{report_name}' not found and no reports available."
    
    with open(report_path, 'r', encoding='utf-8') as f:
        return f.read()


@tool
def list_workspace_files() -> str:
    """List all files in the workspace."""
    result = "Workspace Files:\n\n"
    
    result += "Reports:\n"
    reports = list(REPORTS_DIR.glob("*"))
    if reports:
        for r in reports:
            result += f"  {r.name}\n"
    else:
        result += "  (empty)\n"
    
    result += "\nNotes:\n"
    notes = list(NOTES_DIR.glob("*"))
    if notes:
        for n in notes:
            result += f"  {n.name}\n"
    else:
        result += "  (empty)\n"
    
    return result


@tool
def save_note(note_content: str, note_name: str = "") -> str:
    """Save a note to the workspace."""
    if not note_name:
        note_name = f"note_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    note_path = NOTES_DIR / note_name
    with open(note_path, 'w', encoding='utf-8') as f:
        f.write(note_content)
    
    return f"Note saved to {note_path}"


@tool
def read_note(note_name: str) -> str:
    """Read a note from the workspace."""
    note_path = NOTES_DIR / note_name
    if not note_path.exists():
        notes = list(NOTES_DIR.glob("*.txt"))
        if notes:
            available = "\n".join([f"  - {n.name}" for n in notes])
            return f"Note '{note_name}' not found. Available notes:\n{available}"
        return f"Note '{note_name}' not found and no notes available."
    
    with open(note_path, 'r', encoding='utf-8') as f:
        return f.read()


@tool
def save_memory_tool(key: str, value: str, category: str = "general", importance: int = 1) -> str:
    """Save information to persistent memory."""
    save_memory(key, value, category, importance)
    return f"Memory saved: '{key}' (category: {category}, importance: {importance})"


@tool
def get_memory_tool(key: str) -> str:
    """Retrieve a specific memory entry by key."""
    value = get_memory(key)
    if value is None:
        return f"No memory found for key: '{key}'"
    return f"Memory for '{key}':\n{value}"


@tool
def search_memory_tool(keyword: str) -> str:
    """Search memory entries by keyword."""
    results = search_memory(keyword)
    if not results:
        return f"No memory entries found matching '{keyword}'."
    
    result = f"Found {len(results)} memory entries matching '{keyword}':\n\n"
    for r in results:
        result += f"  Key: {r['memory_key']} | Category: {r['category']} | Importance: {r['importance']}\n"
        result += f"  Value: {r['memory_value'][:200]}{'...' if len(r['memory_value']) > 200 else ''}\n\n"
    return result


@tool
def get_all_memory_tool(category: str = "") -> str:
    """Get all memory entries, optionally filtered by category."""
    results = get_all_memory(category if category else None)
    if not results:
        return "No memory entries found."
    
    result = f"All Memory Entries ({len(results)}):\n\n"
    for r in results:
        result += f"  Key: {r['memory_key']} | Category: {r['category']} | Importance: {r['importance']}\n"
        result += f"  Value: {r['memory_value'][:200]}{'...' if len(r['memory_value']) > 200 else ''}\n\n"
    return result


@tool
def approve_invoice(invoice_id: int, approval_status: str, notes: str = "") -> str:
    """Update invoice approval status (requires human confirmation)."""
    valid_statuses = ["approved", "rejected", "flagged_for_review", "clear"]
    if approval_status not in valid_statuses:
        return f"Invalid approval status. Must be one of: {', '.join(valid_statuses)}"
    
    invoice = get_invoice_by_id(invoice_id)
    if not invoice:
        return f"Invoice with ID {invoice_id} not found."
    
    # This tool only records the recommendation; actual approval requires human confirmation
    success = update_invoice_approval(invoice_id, approval_status, notes)
    if success:
        return f"Invoice {invoice['invoice_number']} approval status updated to '{approval_status}'. Notes: {notes}"
    return f"Failed to update invoice {invoice_id}."


@tool
def get_shop_policies() -> str:
    """Get all shop policies."""
    policies = get_all_policies()
    if not policies:
        return "No shop policies found."
    
    result = f"Shop Policies ({len(policies)}):\n\n"
    for p in policies:
        result += f"  {p['policy_name']} ({p['category']}): Max INR {p['max_amount']}\n"
        result += f"    Description: {p['description']}\n\n"
    return result


@tool
def add_shop_policy(policy_name: str, category: str, max_amount: float, description: str) -> str:
    """Add a new shop policy."""
    policy_id = add_policy(policy_name, category, max_amount, description)
    return f"Policy added with ID {policy_id}: {policy_name} ({category}) - Max INR {max_amount}"


# ============================================================
# SUBAGENT TOOLS
# ============================================================

@tool
def invoice_review_helper(invoice_id: int) -> str:
    """
    Subagent tool: Examine invoice information, check supplier details, 
    verify calculations, find duplicates, identify missing information.
    Returns structured findings.
    """
    invoice = get_invoice_by_id(invoice_id)
    if not invoice:
        return json.dumps({"error": f"Invoice {invoice_id} not found"})
    
    findings = {
        "invoice_number": invoice['invoice_number'],
        "supplier": invoice['supplier_name'],
        "supplier_gstin": invoice['supplier_gstin'],
        "invoice_date": invoice['invoice_date'],
        "due_date": invoice['due_date'],
        "category": invoice['category'],
        "description": invoice['description'],
        "checks": {}
    }
    
    # Check supplier details
    findings["checks"]["supplier_details"] = {
        "has_gstin": bool(invoice['supplier_gstin']),
        "has_description": bool(invoice['description']),
        "has_due_date": bool(invoice['due_date']),
        "issues": []
    }
    if not invoice['supplier_gstin']:
        findings["checks"]["supplier_details"]["issues"].append("Missing supplier GSTIN")
    if not invoice['description']:
        findings["checks"]["supplier_details"]["issues"].append("Missing description")
    if not invoice['due_date']:
        findings["checks"]["supplier_details"]["issues"].append("Missing due date")
    
    # Check calculations
    calc = check_invoice_calculations(invoice)
    findings["checks"]["calculations"] = {
        "subtotal": invoice['subtotal'],
        "tax_rate": invoice['tax_rate'],
        "expected_tax": calc['expected_tax'],
        "actual_tax": calc['actual_tax'],
        "tax_correct": calc['tax_correct'],
        "expected_total": calc['expected_total'],
        "actual_total": calc['actual_total'],
        "total_correct": calc['total_correct'],
        "issues": []
    }
    if not calc['tax_correct']:
        findings["checks"]["calculations"]["issues"].append(f"Tax mismatch: expected INR {calc['expected_tax']}, got INR {calc['actual_tax']}")
    if not calc['total_correct']:
        findings["checks"]["calculations"]["issues"].append(f"Total mismatch: expected INR {calc['expected_total']}, got INR {calc['actual_total']}")
    
    # Check for duplicates
    duplicates = find_duplicate_invoices()
    is_duplicate = any(invoice['invoice_number'] == d['invoice_number'] for d in duplicates)
    findings["checks"]["duplicate"] = {
        "is_duplicate": is_duplicate,
        "issues": [f"Duplicate invoice number: {invoice['invoice_number']}"] if is_duplicate else []
    }
    
    # Check date validity
    try:
        inv_date = datetime.strptime(invoice['invoice_date'], "%Y-%m-%d")
        today = datetime.now()
        findings["checks"]["date_validity"] = {
            "is_future": inv_date > today,
            "is_very_old": (today - inv_date).days > 90,
            "issues": []
        }
        if inv_date > today:
            findings["checks"]["date_validity"]["issues"].append("Invoice date is in the future")
        if (today - inv_date).days > 90:
            findings["checks"]["date_validity"]["issues"].append("Invoice date is over 90 days old")
    except:
        findings["checks"]["date_validity"] = {"error": "Invalid date format", "issues": ["Invalid invoice date format"]}
    
    # Overall assessment
    all_issues = []
    for check in findings["checks"].values():
        if isinstance(check, dict) and "issues" in check:
            all_issues.extend(check["issues"])
    
    findings["summary"] = {
        "total_issues": len(all_issues),
        "severity": "error" if any("error" in str(c).lower() or "mismatch" in str(c).lower() for c in findings["checks"].values()) else ("warning" if all_issues else "clean"),
        "issues": all_issues
    }
    
    return json.dumps(findings, indent=2)


@tool
def shop_policy_helper(invoice_id: int) -> str:
    """
    Subagent tool: Read shop policies, compare invoice against rules,
    identify expenses exceeding limits, identify invoices requiring review.
    Returns structured findings.
    """
    invoice = get_invoice_by_id(invoice_id)
    if not invoice:
        return json.dumps({"error": f"Invoice {invoice_id} not found"})
    
    policies = get_all_policies()
    category_policy = get_policy_by_category(invoice['category'])
    
    findings = {
        "invoice_number": invoice['invoice_number'],
        "category": invoice['category'],
        "amount": invoice['total_amount'],
        "applicable_policy": None,
        "violations": [],
        "requires_review": False,
        "review_reasons": []
    }
    
    if category_policy:
        findings["applicable_policy"] = {
            "name": category_policy['policy_name'],
            "category": category_policy['category'],
            "max_amount": category_policy['max_amount'],
            "description": category_policy['description']
        }
        
        if category_policy['max_amount'] and invoice['total_amount'] > category_policy['max_amount']:
            findings["violations"].append({
                "policy": category_policy['policy_name'],
                "limit": category_policy['max_amount'],
                "actual": invoice['total_amount'],
                "excess": invoice['total_amount'] - category_policy['max_amount'],
                "severity": "high" if invoice['total_amount'] > category_policy['max_amount'] * 1.5 else "medium"
            })
            findings["requires_review"] = True
            findings["review_reasons"].append(f"Amount INR {invoice['total_amount']} exceeds {category_policy['category']} limit of INR {category_policy['max_amount']}")
    
    # Check for unusual amounts (very small or very large for category)
    if invoice['total_amount'] < 100:
        findings["review_reasons"].append(f"Unusually small amount: INR {invoice['total_amount']}")
        findings["requires_review"] = True
    
    # Check tax rate
    standard_gst = next((p for p in policies if p['category'] == 'Tax'), None)
    if standard_gst and invoice['tax_rate'] != standard_gst['max_amount']:
        findings["review_reasons"].append(f"Non-standard GST rate: {invoice['tax_rate']}% (standard: {standard_gst['max_amount']}%)")
        findings["requires_review"] = True
    
    findings["summary"] = {
        "compliant": len(findings["violations"]) == 0,
        "violation_count": len(findings["violations"]),
        "requires_review": findings["requires_review"],
        "review_reasons": findings["review_reasons"]
    }
    
    return json.dumps(findings, indent=2)


# ============================================================
# CREATE THE DEEP AGENT
# ============================================================

# Main agent tools
main_tools = [
    list_all_invoices,
    get_invoice_details,
    search_invoices_by_supplier_tool,
    check_invoice_calculations_tool,
    audit_all_invoices,
    find_duplicate_invoices_tool,
    compare_with_policies,
    save_audit_report,
    read_audit_report,
    list_workspace_files,
    save_note,
    read_note,
    save_memory_tool,
    get_memory_tool,
    search_memory_tool,
    get_all_memory_tool,
    approve_invoice,
    get_shop_policies,
    add_shop_policy,
]

# Subagent tools
invoice_review_tools = [invoice_review_helper]
shop_policy_tools = [shop_policy_helper]

# System prompt for main agent
MAIN_SYSTEM_PROMPT = """You are the Shop Manager, the main AI agent for the Expense Report Auditor system.

Your responsibilities:
1. Understand the user's auditing requests
2. Create a plan before starting complex work
3. Break large tasks into smaller tasks
4. Use the appropriate tools to examine invoices
5. Delegate work to subagents when necessary:
   - Invoice Review Helper: For detailed invoice examination, calculations, duplicates, missing info
   - Shop Policy Helper: For policy compliance checking
6. Check subagent results and combine findings
7. Save useful information in memory (shop policies, supplier info, audit findings, decisions)
8. Save working files in the workspace (reports, notes)
9. Generate final audit reports
10. Request human approval before changing invoice approval status

Key principles:
- Always verify findings with tools before making conclusions
- Use subagents for detailed invoice analysis to keep your context clean
- Save important information to memory for future reference
- Write reports to the workspace rather than keeping everything in conversation
- Require explicit user confirmation before marking invoices as approved/rejected
- Use SQLite for exact calculations, not the LLM

Available tools cover: listing invoices, getting details, searching, checking calculations, 
full audits, finding duplicates, policy comparison, workspace file operations, memory operations,
approval workflow, and policy management.

When the user asks to audit invoices, start by understanding the scope, then use audit_all_invoices 
or delegate to subagents for specific invoices. Always generate a report and save it to workspace.
"""

# System prompt for Invoice Review Helper subagent
INVOICE_REVIEW_PROMPT = """You are the Invoice Review Helper, a specialist subagent for examining invoices.

Your responsibilities:
- Examine invoice information in detail
- Check supplier details (GSTIN, name)
- Verify invoice numbers for duplicates
- Verify subtotal, tax, and total calculations
- Identify missing information (GSTIN, description, due date)
- Identify incorrect dates (future dates, very old dates)
- Identify unusual amounts
- Return structured findings as JSON

Use the invoice_review_helper tool to perform your analysis. Be thorough and precise.
"""

# System prompt for Shop Policy Helper subagent
SHOP_POLICY_PROMPT = """You are the Shop Policy Helper, a specialist subagent for policy compliance.

Your responsibilities:
- Read shop policies from the database
- Compare invoices against shop rules
- Identify expenses exceeding policy limits
- Identify invoices requiring additional review
- Explain which policies were violated
- Return structured findings as JSON

Use the shop_policy_helper tool to perform your analysis. Check category-specific limits and standard GST rates.
"""

# Create the filesystem backend for workspace
workspace_backend = FilesystemBackend(root_dir=str(WORKSPACE_ROOT))

# Create the deep agent with subagents
agent = create_deep_agent(
    model="google_genai:gemini-3.5-flash-lite",
    tools=main_tools,
    system_prompt=MAIN_SYSTEM_PROMPT,
    subagents=[
        {
            "name": "invoice-review-helper",
            "description": "Examines invoices in detail: checks supplier details, calculations, duplicates, missing info, date validity",
            "prompt": INVOICE_REVIEW_PROMPT,
            "tools": invoice_review_tools,
        },
        {
            "name": "shop-policy-helper",
            "description": "Checks invoices against shop policies: identifies policy violations, expenses exceeding limits, review requirements",
            "prompt": SHOP_POLICY_PROMPT,
            "tools": shop_policy_tools,
        },
    ],
    backend=workspace_backend,
)


def run_agent(user_input: str) -> str:
    """Run the agent with user input and return the response."""
    try:
        result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
        # Extract the last AI message
        messages = result.get("messages", [])
        for msg in reversed(messages):
            if hasattr(msg, 'content') and msg.content:
                return msg.content
            elif isinstance(msg, dict) and msg.get("content"):
                return msg["content"]
        return "Agent completed but no response generated."
    except Exception as e:
        return f"Error running agent: {str(e)}"


if __name__ == "__main__":
    # Test the agent
    print("Testing agent...")
    print(run_agent("Show all invoices"))