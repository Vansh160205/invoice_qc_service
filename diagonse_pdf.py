"""
View extraction and validation results in a readable format
Usage: python view_results.py
"""
import json
from pathlib import Path

def print_invoice(invoice, index):
    """Print invoice details in readable format"""
    print(f"\n{'='*70}")
    print(f"Invoice #{index + 1}: {invoice.get('invoice_number', 'N/A')}")
    print(f"{'='*70}")
    print(f"📄 Source: {invoice.get('source_file', 'N/A')}")
    print(f"\n📋 Basic Info:")
    print(f"   Invoice Number:   {invoice.get('invoice_number', 'N/A')}")
    print(f"   Customer Number:  {invoice.get('customer_number', 'N/A')}")
    print(f"   Invoice Date:     {invoice.get('invoice_date', 'N/A')}")
    print(f"   Due Date:         {invoice.get('due_date', 'N/A')}")
    print(f"   Delivery Date:    {invoice.get('delivery_date', 'N/A')}")
    
    print(f"\n🏢 Parties:")
    print(f"   Seller Name:      {invoice.get('seller_name', 'N/A')}")
    print(f"   Seller Address:   {invoice.get('seller_address', 'N/A')}")
    print(f"   Buyer Name:       {invoice.get('buyer_name', 'N/A')}")
    print(f"   Buyer Address:    {invoice.get('buyer_address', 'N/A')}")
    
    print(f"\n💰 Financial:")
    currency = invoice.get('currency', 'N/A')
    print(f"   Currency:         {currency}")
    print(f"   Net Total:        {invoice.get('net_total', 'N/A')} {currency}")
    print(f"   Tax Rate:         {invoice.get('tax_rate', 'N/A')}%")
    print(f"   Tax Amount:       {invoice.get('tax_amount', 'N/A')} {currency}")
    print(f"   Gross Total:      {invoice.get('gross_total', 'N/A')} {currency}")
    print(f"   Payment Terms:    {invoice.get('payment_terms', 'N/A')}")
    
    line_items = invoice.get('line_items', [])
    print(f"\n📦 Line Items: {len(line_items)}")
    if line_items:
        for i, item in enumerate(line_items, 1):
            print(f"   {i}. {item.get('description', 'N/A')}")
            print(f"      Qty: {item.get('quantity', 'N/A')} {item.get('unit', '')}")
            print(f"      Price: {item.get('unit_price', 'N/A')} → Total: {item.get('line_total', 'N/A')}")

def print_validation_result(result, invoice):
    """Print validation result"""
    status = "✅ VALID" if result['is_valid'] else "❌ INVALID"
    print(f"\n🔍 Validation: {status}")
    
    if result['errors']:
        print(f"\n   ❌ Errors ({len(result['errors'])}):")
        for error in result['errors']:
            print(f"      • {error['message']}")
    
    if result['warnings']:
        print(f"\n   ⚠️  Warnings ({len(result['warnings'])}):")
        for warning in result['warnings']:
            print(f"      • {warning['message']}")

def view_extracted_invoices():
    """View extracted invoices"""
    file_path = "outputs/extracted_invoices.json"
    
    if not Path(file_path).exists():
        print(f"❌ File not found: {file_path}")
        print("   Run: python run_extract.py")
        return
    
    with open(file_path, 'r', encoding='utf-8') as f:
        invoices = json.load(f)
    
    print(f"\n{'='*70}")
    print(f"📊 EXTRACTED INVOICES SUMMARY")
    print(f"{'='*70}")
    print(f"\nTotal Invoices: {len(invoices)}")
    
    for i, invoice in enumerate(invoices):
        print_invoice(invoice, i)

def view_validation_report():
    """View validation report with invoices"""
    extracted_path = "outputs/extracted_invoices.json"
    report_path = "outputs/validation_report.json"
    
    if not Path(extracted_path).exists():
        print(f"❌ File not found: {extracted_path}")
        return
    
    if not Path(report_path).exists():
        print(f"❌ File not found: {report_path}")
        print("   Run: python run_validate.py or python run_full.py")
        return
    
    with open(extracted_path, 'r', encoding='utf-8') as f:
        invoices = json.load(f)
    
    with open(report_path, 'r', encoding='utf-8') as f:
        report = json.load(f)
    
    summary = report['summary']
    results = report['results']
    
    print(f"\n{'='*70}")
    print(f"📊 VALIDATION REPORT")
    print(f"{'='*70}")
    
    print(f"\n📈 Summary:")
    print(f"   Total Invoices:   {summary['total_invoices']}")
    print(f"   ✅ Valid:         {summary['valid_invoices']}")
    print(f"   ❌ Invalid:       {summary['invalid_invoices']}")
    
    if summary['error_counts']:
        print(f"\n🔴 Most Common Errors:")
        sorted_errors = sorted(summary['error_counts'].items(), key=lambda x: x[1], reverse=True)
        for error, count in sorted_errors[:5]:
            print(f"   [{count}x] {error}")
    
    if summary['warning_counts']:
        print(f"\n⚠️  Most Common Warnings:")
        sorted_warnings = sorted(summary['warning_counts'].items(), key=lambda x: x[1], reverse=True)
        for warning, count in sorted_warnings[:5]:
            print(f"   [{count}x] {warning}")
    
    # Show each invoice with its validation result
    print(f"\n{'='*70}")
    print(f"📋 DETAILED INVOICE REPORTS")
    print(f"{'='*70}")
    
    for i, (invoice, result) in enumerate(zip(invoices, results)):
        print_invoice(invoice, i)
        print_validation_result(result, invoice)

def main():
    """Main menu"""
    print("\n🔍 Invoice QC Results Viewer")
    print("="*70)
    print("\nOptions:")
    print("  1. View extracted invoices only")
    print("  2. View validation report with details")
    print("  3. Both")
    
    choice = input("\nEnter choice (1-3, or press Enter for option 2): ").strip()
    
    if choice == "1":
        view_extracted_invoices()
    elif choice == "3":
        view_extracted_invoices()
        print("\n\n")
        view_validation_report()
    else:
        view_validation_report()

if __name__ == "__main__":
    main()