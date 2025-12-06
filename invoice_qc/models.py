"""
Data models for Invoice QC Service
"""
from typing import List, Optional, Dict
from pydantic import BaseModel, Field
from datetime import date


class LineItem(BaseModel):
    """Represents a single line item in an invoice"""
    position: Optional[int] = Field(None, description="Position number")
    description: str = Field(..., description="Item description")
    quantity: float = Field(..., description="Quantity ordered")
    unit: Optional[str] = Field(None, description="Unit of measurement")
    unit_price: float = Field(..., description="Price per unit")
    line_total: float = Field(..., description="Total for this line")


class Invoice(BaseModel):
    """Main invoice data model"""
    # Identifiers
    invoice_number: Optional[str] = Field(None, description="Invoice/Order number")
    customer_number: Optional[str] = Field(None, description="Customer ID")
    
    # Dates
    invoice_date: Optional[str] = Field(None, description="Invoice date")
    due_date: Optional[str] = Field(None, description="Payment due date")
    delivery_date: Optional[str] = Field(None, description="Requested delivery date")
    
    # Parties
    seller_name: Optional[str] = Field(None, description="Seller/Supplier name")
    seller_address: Optional[str] = Field(None, description="Seller address")
    buyer_name: Optional[str] = Field(None, description="Buyer/Customer name")
    buyer_address: Optional[str] = Field(None, description="Buyer address")
    
    # Financial
    currency: Optional[str] = Field(None, description="Currency code")
    net_total: Optional[float] = Field(None, description="Total before tax")
    tax_rate: Optional[float] = Field(None, description="Tax rate percentage")
    tax_amount: Optional[float] = Field(None, description="Tax amount")
    gross_total: Optional[float] = Field(None, description="Total including tax")
    
    # Additional
    payment_terms: Optional[str] = Field(None, description="Payment conditions")
    line_items: List[LineItem] = Field(default_factory=list, description="Line items")
    
    # Metadata
    source_file: Optional[str] = Field(None, description="Source PDF filename")


class ValidationError(BaseModel):
    """Represents a single validation error"""
    rule: str = Field(..., description="Rule that failed")
    message: str = Field(..., description="Error description")
    severity: str = Field(default="error", description="error, warning, info")


class InvoiceValidationResult(BaseModel):
    """Validation result for a single invoice"""
    invoice_id: str = Field(..., description="Invoice identifier")
    is_valid: bool = Field(..., description="Whether invoice passed all rules")
    errors: List[ValidationError] = Field(default_factory=list)
    warnings: List[ValidationError] = Field(default_factory=list)


class ValidationSummary(BaseModel):
    """Summary of validation results across all invoices"""
    total_invoices: int
    valid_invoices: int
    invalid_invoices: int
    error_counts: Dict[str, int] = Field(default_factory=dict)
    warning_counts: Dict[str, int] = Field(default_factory=dict)


class ValidationReport(BaseModel):
    """Complete validation report"""
    summary: ValidationSummary
    results: List[InvoiceValidationResult]