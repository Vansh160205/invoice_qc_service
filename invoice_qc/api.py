"""
FastAPI HTTP service for invoice QC
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import tempfile
import shutil
from pathlib import Path

from invoice_qc.models import Invoice, ValidationReport
from invoice_qc.extractor import InvoiceExtractor
from invoice_qc.validator import InvoiceValidator

app = FastAPI(
    title="Invoice QC Service",
    description="Extract and validate invoice data from PDFs",
    version="1.0.0"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Invoice QC Service",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "validate_json": "/validate-json",
            "extract_and_validate": "/extract-and-validate-pdfs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "invoice-qc-service"}


@app.post("/validate-json", response_model=ValidationReport)
async def validate_json(invoices: List[Invoice]):
    """
    Validate a list of invoice JSON objects
    
    Args:
        invoices: List of invoice objects to validate
    
    Returns:
        ValidationReport with summary and per-invoice results
    """
    try:
        validator = InvoiceValidator()
        report = validator.validate_invoices(invoices)
        return report
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation error: {str(e)}")


@app.post("/extract-and-validate-pdfs")
async def extract_and_validate_pdfs(files: List[UploadFile] = File(...)):
    """
    Extract data from uploaded PDFs and validate them
    
    Args:
        files: List of PDF files to process
    
    Returns:
        JSON with extracted data and validation report
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    # Create temporary directory for PDFs
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Save uploaded files
        saved_files = []
        for upload_file in files:
            if not upload_file.filename.endswith('.pdf'):
                raise HTTPException(
                    status_code=400, 
                    detail=f"File {upload_file.filename} is not a PDF"
                )
            
            file_path = Path(temp_dir) / upload_file.filename
            with open(file_path, 'wb') as f:
                shutil.copyfileobj(upload_file.file, f)
            saved_files.append(file_path)
        
        # Extract invoices
        extractor = InvoiceExtractor()
        invoices = extractor.extract_from_directory(temp_dir)
        
        # Validate invoices
        validator = InvoiceValidator()
        validation_report = validator.validate_invoices(invoices)
        
        # Return both extracted data and validation results
        return {
            "extracted_invoices": [inv.model_dump() for inv in invoices],
            "validation_report": validation_report.model_dump()
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")
    
    finally:
        # Clean up temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.post("/extract-pdfs")
async def extract_pdfs(files: List[UploadFile] = File(...)):
    """
    Extract data from uploaded PDFs without validation
    
    Args:
        files: List of PDF files to extract
    
    Returns:
        JSON array of extracted invoice data
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Save uploaded files
        for upload_file in files:
            if not upload_file.filename.endswith('.pdf'):
                raise HTTPException(
                    status_code=400, 
                    detail=f"File {upload_file.filename} is not a PDF"
                )
            
            file_path = Path(temp_dir) / upload_file.filename
            with open(file_path, 'wb') as f:
                shutil.copyfileobj(upload_file.file, f)
        
        # Extract invoices
        extractor = InvoiceExtractor()
        invoices = extractor.extract_from_directory(temp_dir)
        
        return {"invoices": [inv.model_dump() for inv in invoices]}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction error: {str(e)}")
    
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.get("/validation-rules")
async def get_validation_rules():
    """
    Get information about validation rules
    
    Returns:
        JSON describing all validation rules
    """
    return {
        "completeness_rules": [
            {
                "rule": "completeness_invoice_number",
                "description": "Invoice number must be present and non-empty",
                "rationale": "Every invoice must have a unique identifier for tracking"
            },
            {
                "rule": "completeness_seller_name",
                "description": "Seller name must be present and non-empty",
                "rationale": "Required to identify the supplier/vendor"
            },
            {
                "rule": "completeness_buyer_name",
                "description": "Buyer name must be present and non-empty",
                "rationale": "Required to identify the customer"
            },
            {
                "rule": "completeness_invoice_date",
                "description": "Invoice date must be present",
                "rationale": "Essential for accounting, aging, and legal purposes"
            }
        ],
        "format_rules": [
            {
                "rule": "format_invalid_invoice_date",
                "description": "Invoice date must be a valid, parseable date",
                "rationale": "Prevents processing errors and ensures data quality"
            },
            {
                "rule": "format_invalid_due_date",
                "description": "Due date must be a valid, parseable date",
                "rationale": "Required for payment processing and cash flow management"
            },
            {
                "rule": "format_unknown_currency",
                "description": "Currency must be in known set (EUR, USD, GBP, INR, etc.)",
                "rationale": "Ensures proper financial reporting and conversion"
            }
        ],
        "business_rules": [
            {
                "rule": "business_totals_mismatch",
                "description": "Gross total must equal net total + tax amount",
                "rationale": "Fundamental accounting principle - catches calculation errors"
            },
            {
                "rule": "business_line_items_mismatch",
                "description": "Sum of line items must equal net total",
                "rationale": "Ensures invoice details match the summary"
            },
            {
                "rule": "business_due_before_invoice",
                "description": "Due date must be on or after invoice date",
                "rationale": "Logically impossible to have payment due before invoice"
            }
        ],
        "anomaly_rules": [
            {
                "rule": "anomaly_negative_net_total",
                "description": "Net total must not be negative",
                "rationale": "Indicates data extraction error or credit note (needs special handling)"
            },
            {
                "rule": "anomaly_negative_tax",
                "description": "Tax amount must not be negative",
                "rationale": "Tax is always positive or zero"
            },
            {
                "rule": "anomaly_negative_gross_total",
                "description": "Gross total must not be negative",
                "rationale": "Indicates fundamental data issue"
            },
            {
                "rule": "anomaly_duplicate_invoice",
                "description": "No duplicate invoices (same number + seller + date)",
                "rationale": "Prevents double-processing and payment errors"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)