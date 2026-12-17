"""
Generate 30 fictional invoices for the Expense Report Auditor demo.
Includes a mix of correct invoices, duplicates, calculation errors, missing info, and policy violations.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any


def generate_demo_invoices() -> List[Dict[str, Any]]:
    """Generate 30 fictional invoices with various issues for testing."""
    
    suppliers = [
        {"name": "TechSupplies India Pvt Ltd", "gstin": "27AAACT1234F1Z5", "categories": ["Product Inventory", "Equipment", "Office Supplies"]},
        {"name": "GreenPack Solutions", "gstin": "29BBBCP5678G2Z6", "categories": ["Packaging Materials"]},
        {"name": "SwiftLogistics Transport", "gstin": "24CCCDL9012H3Z7", "categories": ["Transportation"]},
        {"name": "PowerGrid Electricity Board", "gstin": "33DDDEB3456I4Z8", "categories": ["Electricity"]},
        {"name": "OfficeMate Stationery", "gstin": "19EEEEO7890J5Z9", "categories": ["Office Supplies"]},
        {"name": "FixIt Maintenance Services", "gstin": "36FFFFM2345K6Z0", "categories": ["Maintenance"]},
        {"name": "Bharat Electronics Wholesale", "gstin": "07GGGGW6789L7Z1", "categories": ["Product Inventory", "Equipment"]},
        {"name": "RapidCourier Express", "gstin": "10HHHHC1111M8Z2", "categories": ["Transportation"]},
        {"name": "CleanSpace Janitorial", "gstin": "22IIIIJ5555N9Z3", "categories": ["Maintenance", "Office Supplies"]},
        {"name": "MegaMart Wholesale", "gstin": "30JJJJM9999P0Z4", "categories": ["Product Inventory", "Packaging Materials"]},
    ]

    categories = [
        "Product Inventory", "Packaging Materials", "Transportation",
        "Electricity", "Equipment", "Office Supplies", "Maintenance"
    ]

    # Base date for invoices (last 3 months)
    base_date = datetime(2025, 9, 1)
    
    invoices = []
    
    # Helper to create invoice with calculated tax
    def create_invoice(inv_num, supplier, category, date_offset, subtotal, tax_rate, 
                       total_override=None, tax_override=None, due_date_override=None,
                       status="pending", approval_status="pending", notes="", description=""):
        invoice_date = base_date + timedelta(days=date_offset)
        if due_date_override is not None:
            due_date = due_date_override
        else:
            due_date = invoice_date + timedelta(days=30)
        
        if tax_override is not None:
            tax_amount = tax_override
        else:
            tax_amount = round(subtotal * tax_rate / 100, 2)
        
        if total_override is not None:
            total_amount = total_override
        else:
            total_amount = round(subtotal + tax_amount, 2)
        
        return {
            "invoice_number": inv_num,
            "supplier_name": supplier["name"],
            "supplier_gstin": supplier["gstin"],
            "invoice_date": invoice_date.strftime("%Y-%m-%d"),
            "due_date": due_date if isinstance(due_date, str) else due_date.strftime("%Y-%m-%d"),
            "category": category,
            "description": description,
            "subtotal": subtotal,
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "total_amount": total_amount,
            "status": status,
            "approval_status": approval_status,
            "notes": notes
        }

    # 1. Correct invoice - Office Supplies
    invoices.append(create_invoice(
        "INV001", suppliers[4], "Office Supplies", 5, 3500.00, 18.0,
        description="A4 paper, pens, staplers"
    ))

    # 2. Correct invoice - Packaging Materials
    invoices.append(create_invoice(
        "INV002", suppliers[1], "Packaging Materials", 8, 8500.00, 18.0,
        description="Corrugated boxes, bubble wrap, tape"
    ))

    # 3. Correct invoice - Transportation
    invoices.append(create_invoice(
        "INV003", suppliers[2], "Transportation", 12, 15000.00, 18.0,
        description="Delhi to Mumbai shipment"
    ))

    # 4. Correct invoice - Electricity
    invoices.append(create_invoice(
        "INV004", suppliers[3], "Electricity", 15, 12000.00, 18.0,
        description="Monthly electricity bill - Sept 2025"
    ))

    # 5. Correct invoice - Equipment
    invoices.append(create_invoice(
        "INV005", suppliers[0], "Equipment", 18, 45000.00, 18.0,
        description="New barcode scanner and POS terminal"
    ))

    # 6. Correct invoice - Product Inventory
    invoices.append(create_invoice(
        "INV006", suppliers[6], "Product Inventory", 22, 75000.00, 18.0,
        description="Electronics restock - headphones, cables"
    ))

    # 7. Correct invoice - Maintenance
    invoices.append(create_invoice(
        "INV007", suppliers[5], "Maintenance", 25, 8000.00, 18.0,
        description="AC repair and cleaning service"
    ))

    # 8. Correct invoice - Office Supplies
    invoices.append(create_invoice(
        "INV008", suppliers[4], "Office Supplies", 28, 2800.00, 18.0,
        description="Printer ink cartridges"
    ))

    # 9. DUPLICATE invoice number (INV002 duplicate)
    invoices.append(create_invoice(
        "INV002", suppliers[1], "Packaging Materials", 30, 8500.00, 18.0,
        description="DUPLICATE - Corrugated boxes, bubble wrap, tape",
        notes="Duplicate invoice number detected"
    ))

    # 10. INCORRECT CALCULATION - Tax amount wrong
    invoices.append(create_invoice(
        "INV009", suppliers[0], "Equipment", 35, 25000.00, 18.0,
        tax_override=5000.00,  # Wrong tax (should be 4500)
        total_override=30000.00,  # Wrong total (should be 29500)
        description="Laptop for manager",
        notes="Tax calculation error"
    ))

    # 11. INCORRECT CALCULATION - Total doesn't match
    invoices.append(create_invoice(
        "INV010", suppliers[2], "Transportation", 38, 18000.00, 18.0,
        tax_override=3240.00,  # Correct tax
        total_override=22000.00,  # Wrong total (should be 21240)
        description="Bangalore to Chennai freight",
        notes="Total amount mismatch"
    ))

    # 12. MISSING INFORMATION - No GSTIN
    invoices.append(create_invoice(
        "INV011", {"name": "Local Vendor Small Shop", "gstin": ""}, "Office Supplies", 40, 1200.00, 18.0,
        description="Notebooks and files",
        notes="Missing supplier GSTIN"
    ))

    # 13. MISSING INFORMATION - No description
    invoices.append(create_invoice(
        "INV012", suppliers[8], "Maintenance", 42, 5500.00, 18.0,
        description="",
        notes="Missing description"
    ))

    # 14. UNUSUAL AMOUNT - Very high office supplies (policy violation)
    invoices.append(create_invoice(
        "INV013", suppliers[4], "Office Supplies", 45, 12000.00, 18.0,
        description="Bulk order - chairs and desks",
        notes="Exceeds office supplies policy limit"
    ))

    # 15. UNUSUAL AMOUNT - Very high maintenance (policy violation)
    invoices.append(create_invoice(
        "INV014", suppliers[5], "Maintenance", 48, 25000.00, 18.0,
        description="Complete electrical rewiring",
        notes="Exceeds maintenance policy limit"
    ))

    # 16. INCORRECT DATE - Future date
    invoices.append(create_invoice(
        "INV015", suppliers[3], "Electricity", 95, 15000.00, 18.0,  # Future date
        description="Electricity bill - future month",
        notes="Invoice date is in the future"
    ))

    # 17. INCORRECT DATE - Very old date
    invoices.append(create_invoice(
        "INV016", suppliers[7], "Transportation", -120, 8000.00, 18.0,  # Very old
        description="Old shipment from last year",
        notes="Invoice date is very old (over 3 months)"
    ))

    # 18. POLICY VIOLATION - Equipment over limit
    invoices.append(create_invoice(
        "INV017", suppliers[0], "Equipment", 50, 75000.00, 18.0,
        description="Server upgrade",
        notes="Exceeds equipment policy limit of 50000"
    ))

    # 19. POLICY VIOLATION - Packaging over limit
    invoices.append(create_invoice(
        "INV018", suppliers[9], "Packaging Materials", 52, 15000.00, 18.0,
        description="Custom branded packaging",
        notes="Exceeds packaging policy limit of 10000"
    ))

    # 20. POLICY VIOLATION - Transportation over limit
    invoices.append(create_invoice(
        "INV019", suppliers[7], "Transportation", 55, 30000.00, 18.0,
        description="Inter-state bulk transport",
        notes="Exceeds transportation policy limit of 20000"
    ))

    # 21. Correct invoice - Product Inventory
    invoices.append(create_invoice(
        "INV020", suppliers[6], "Product Inventory", 58, 45000.00, 18.0,
        description="Mobile accessories restock"
    ))

    # 22. Correct invoice - Office Supplies
    invoices.append(create_invoice(
        "INV021", suppliers[4], "Office Supplies", 60, 4200.00, 18.0,
        description="Whiteboard markers, erasers, cleaning supplies"
    ))

    # 23. DUPLICATE invoice number (INV005 duplicate)
    invoices.append(create_invoice(
        "INV005", suppliers[0], "Equipment", 62, 45000.00, 18.0,
        description="DUPLICATE - New barcode scanner and POS terminal",
        notes="Duplicate invoice number detected"
    ))

    # 24. INCORRECT CALCULATION - Wrong tax rate applied
    invoices.append(create_invoice(
        "INV022", suppliers[1], "Packaging Materials", 65, 6000.00, 28.0,  # Wrong tax rate (should be 18%)
        tax_override=1680.00,  # 28% tax
        total_override=7680.00,
        description="Premium packaging materials",
        notes="Incorrect GST rate applied (28% instead of 18%)"
    ))

    # 25. MISSING INFORMATION - No due date
    invoices.append(create_invoice(
        "INV023", suppliers[8], "Maintenance", 68, 3200.00, 18.0,
        due_date_override="",
        description="Plumbing repair",
        notes="Missing due date"
    ))

    # 26. UNUSUAL AMOUNT - Very small amount (suspicious)
    invoices.append(create_invoice(
        "INV024", suppliers[4], "Office Supplies", 70, 50.00, 18.0,
        description="Single pen",
        notes="Unusually small amount for an invoice"
    ))

    # 27. POLICY VIOLATION - Electricity over limit
    invoices.append(create_invoice(
        "INV025", suppliers[3], "Electricity", 72, 45000.00, 18.0,
        description="Factory electricity - high usage month",
        notes="Exceeds electricity policy limit of 30000"
    ))

    # 28. Correct invoice - Transportation
    invoices.append(create_invoice(
        "INV026", suppliers[2], "Transportation", 75, 12000.00, 18.0,
        description="Local delivery van hire"
    ))

    # 29. DUPLICATE invoice number (INV008 duplicate)
    invoices.append(create_invoice(
        "INV008", suppliers[4], "Office Supplies", 78, 2800.00, 18.0,
        description="DUPLICATE - Printer ink cartridges",
        notes="Duplicate invoice number detected"
    ))

    # 30. INCORRECT CALCULATION - Subtotal doesn't match line items (simulated)
    invoices.append(create_invoice(
        "INV027", suppliers[9], "Product Inventory", 80, 30000.00, 18.0,
        tax_override=5400.00,
        total_override=36000.00,  # Correct total but let's say subtotal was calculated wrong
        description="Mixed inventory restock",
        notes="Subtotal calculation discrepancy suspected"
    ))

    return invoices


if __name__ == "__main__":
    # Test generation
    invoices = generate_demo_invoices()
    print(f"Generated {len(invoices)} invoices")
    for inv in invoices:
        print(f"  {inv['invoice_number']} - {inv['supplier_name']} - {inv['category']} - INR {inv['total_amount']}")