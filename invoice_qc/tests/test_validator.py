# ============= invoice_qc/tests/test_validator.py =============
"""Tests for invoice validator"""
import pytest
from invoice_qc.validator import InvoiceValidator
from invoice_qc.models import Invoice, LineItem


class TestInvoiceValidator:
    
    def test_validator_initialization(self):
        """Test validator can be initialized"""
        validator = InvoiceValidator()
        assert validator is not None
    
    def test_valid_invoice_passes(self):
        """Test that a valid invoice passes validation"""
        validator = InvoiceValidator()
        invoice = Invoice(
            invoice_number="INV-001",
            invoice_date="2024-05-22",
            seller_name="ABC Corporation",
            buyer_name="Example Company",
            currency="EUR",
            net_total=64.00,
            tax_rate=19.0,
            tax_amount=12.16,
            gross_total=76.16
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == True
        assert len(result.errors) == 0
    
    def test_missing_invoice_number_fails(self):
        """Test missing invoice number fails validation"""
        validator = InvoiceValidator()
        invoice = Invoice(
            invoice_date="2024-05-22",
            seller_name="ABC Corporation",
            buyer_name="Example Company",
            currency="EUR"
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == False
        assert any("invoice_number" in e.rule for e in result.errors)
    
    def test_missing_seller_name_fails(self):
        """Test missing seller name fails validation"""
        validator = InvoiceValidator()
        invoice = Invoice(
            invoice_number="INV-001",
            invoice_date="2024-05-22",
            buyer_name="Example Company"
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == False
        assert any("seller_name" in e.rule for e in result.errors)
    
    def test_invalid_currency_fails(self):
        """Test invalid currency fails validation"""
        validator = InvoiceValidator()
        invoice = Invoice(
            invoice_number="INV-001",
            invoice_date="2024-05-22",
            seller_name="ABC Corporation",
            buyer_name="Example Company",
            currency="XXX"  # Invalid currency
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == False
        assert any("currency" in e.rule for e in result.errors)
    
    def test_totals_mismatch_fails(self):
        """Test mismatched totals fail validation"""
        validator = InvoiceValidator()
        invoice = Invoice(
            invoice_number="INV-001",
            invoice_date="2024-05-22",
            seller_name="ABC Corporation",
            buyer_name="Example Company",
            currency="EUR",
            net_total=64.00,
            tax_amount=12.16,
            gross_total=100.00  # Wrong total
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == False
        assert any("totals_mismatch" in e.rule for e in result.errors)
    
    def test_negative_total_fails(self):
        """Test negative totals fail validation"""
        validator = InvoiceValidator()
        invoice = Invoice(
            invoice_number="INV-001",
            invoice_date="2024-05-22",
            seller_name="ABC Corporation",
            buyer_name="Example Company",
            currency="EUR",
            net_total=-64.00  # Negative
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == False
        assert any("negative" in e.rule for e in result.errors)
    
    def test_line_items_sum_matches_net_total(self):
        """Test line items sum matches net total"""
        validator = InvoiceValidator()
        line_items = [
            LineItem(description="Item 1", quantity=2, unit_price=10.0, line_total=20.0),
            LineItem(description="Item 2", quantity=4, unit_price=10.0, line_total=40.0),
        ]
        
        invoice = Invoice(
            invoice_number="INV-001",
            invoice_date="2024-05-22",
            seller_name="ABC Corporation",
            buyer_name="Example Company",
            currency="EUR",
            net_total=60.0,
            line_items=line_items
        )
        
        result = validator.validate_invoice(invoice)
        assert result.is_valid == True
    
    def test_validation_summary(self):
        """Test validation summary generation"""
        validator = InvoiceValidator()
        
        invoices = [
            Invoice(
                invoice_number="INV-001",
                invoice_date="2024-05-22",
                seller_name="ABC Corp",
                buyer_name="Example Co",
                currency="EUR",
                net_total=64.00,
                tax_amount=12.16,
                gross_total=76.16
            ),
            Invoice(
                invoice_number="INV-002",
                invoice_date="2024-05-23",
                buyer_name="Example Co"  # Missing seller
            )
        ]
        
        report = validator.validate_invoices(invoices)
        assert report.summary.total_invoices == 2
        assert report.summary.valid_invoices == 1
        assert report.summary.invalid_invoices == 1
