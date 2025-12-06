"""
Simple script to run full pipeline - Windows friendly
Usage: 
  python run_full.py           # Normal mode
  python run_full.py --debug   # Debug mode (verbose output)
"""
import json
import sys
from pathlib import Path
from invoice_qc.extractor import InvoiceExtractor
from invoice_qc.validator import InvoiceValidator

def main():
    # Check for debug flag
    debug = '--debug' in sys.argv or '-d' in sys.argv
    
    print("🚀 Running full extraction and validation pipeline")
    if debug:
        print("🐛 DEBUG MODE ENABLED")
    print("=" * 60)
    
    # Configuration
    pdf_dir = "pdfs"
    extracted_file = "outputs/extracted_invoices.json"
    report_file = "outputs/validation_report.json"
    
    try:
        # Create outputs directory
        Path("outputs").mkdir(exist_ok=True)
        
        # Step 1: Extract
        print(f"\n📄 Step 1: Extracting from {pdf_dir}")
        extractor = InvoiceExtractor(debug=debug)  # <-- Enable debug
        invoices = extractor.extract_from_directory(pdf_dir)
        print(f"✅ Extracted {len(invoices)} invoices")
        
        # Show extraction summary
        if debug:
            print("\n" + "=" * 60)
            print("📋 EXTRACTION DETAILS")
            print("=" * 60)
            for inv in invoices:
                print(f"\n{inv.source_file}:")
                print(f"  Invoice #: {inv.invoice_number}")
                print(f"  Seller: {inv.seller_name or 'NOT FOUND'}")
                print(f"  Buyer: {inv.buyer_name or 'NOT FOUND'}")
                print(f"  Line Items: {len(inv.line_items)}")
                if inv.line_items:
                    for item in inv.line_items:
                        print(f"    - {item.description} | Qty: {item.quantity} | Total: {item.line_total}")
        
        # Save extracted data
        invoices_dict = [inv.model_dump() for inv in invoices]
        with open(extracted_file, 'w', encoding='utf-8') as f:
            json.dump(invoices_dict, f, indent=2, ensure_ascii=False)
        print(f"💾 Extracted data saved to: {extracted_file}")
        
        # Step 2: Validate
        print(f"\n🔍 Step 2: Validating invoices")
        validator = InvoiceValidator()
        validation_report = validator.validate_invoices(invoices)
        
        # Save report
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(validation_report.model_dump(), f, indent=2, ensure_ascii=False)
        
        # Print summary
        print("\n" + "=" * 60)
        print("📊 VALIDATION SUMMARY")
        print("=" * 60)
        summary = validation_report.summary
        
        print(f"\n📈 Total Invoices: {summary.total_invoices}")
        print(f"✅ Valid: {summary.valid_invoices}")
        print(f"❌ Invalid: {summary.invalid_invoices}")
        
        if summary.error_counts:
            print(f"\n🔴 Top Errors:")
            sorted_errors = sorted(summary.error_counts.items(), key=lambda x: x[1], reverse=True)
            for i, (error, count) in enumerate(sorted_errors[:5], 1):
                print(f"  {i}. [{count}x] {error}")
        
        if summary.warning_counts:
            print(f"\n⚠️  Warnings:")
            sorted_warnings = sorted(summary.warning_counts.items(), key=lambda x: x[1], reverse=True)
            for i, (warning, count) in enumerate(sorted_warnings[:3], 1):
                print(f"  {i}. [{count}x] {warning}")
        
        # Show details for invalid invoices
        invalid_results = [r for r in validation_report.results if not r.is_valid]
        if invalid_results:
            print(f"\n❌ Invalid Invoice Details:")
            for result in invalid_results[:3]:
                print(f"\n  Invoice: {result.invoice_id}")
                for error in result.errors[:3]:
                    print(f"    • {error.message}")
        
        print(f"\n💾 Full report saved to: {report_file}")
        
        # Success/failure summary
        if summary.invalid_invoices > 0:
            print("\n⚠️  Some invoices failed validation")
            return 1
        else:
            print("\n✅ All invoices passed validation!")
            return 0
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())