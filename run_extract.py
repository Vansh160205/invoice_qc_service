"""
Simple script to run extraction - Windows friendly
Usage: python run_extract.py
"""
import json
from pathlib import Path
from invoice_qc.extractor import InvoiceExtractor

def main():
    print("🔍 Extracting invoices from PDFs...")
    
    # Configuration
    pdf_dir = "pdfs"
    output_file = "outputs/extracted_invoices.json"
    
    try:
        # Create outputs directory if it doesn't exist
        Path("outputs").mkdir(exist_ok=True)
        
        # Extract invoices
        extractor = InvoiceExtractor()
        invoices = extractor.extract_from_directory(pdf_dir)
        
        # Convert to dict for JSON serialization
        invoices_dict = [inv.model_dump() for inv in invoices]
        
        # Save to file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(invoices_dict, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Extracted {len(invoices)} invoices")
        print(f"💾 Saved to: {output_file}")
        
        # Print first invoice summary
        if invoices:
            inv = invoices[0]
            print(f"\n📄 First Invoice Summary:")
            print(f"   Invoice Number: {inv.invoice_number}")
            print(f"   Seller: {inv.seller_name}")
            print(f"   Buyer: {inv.buyer_name}")
            print(f"   Total: {inv.gross_total} {inv.currency}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()