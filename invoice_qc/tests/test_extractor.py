
# ============= invoice_qc/tests/test_extractor.py =============
"""Tests for invoice extractor"""
import pytest
from invoice_qc.extractor import InvoiceExtractor
from invoice_qc.models import Invoice


class TestInvoiceExtractor:
    
    def test_extractor_initialization(self):
        """Test extractor can be initialized"""
        extractor = InvoiceExtractor()
        assert extractor is not None
    
    def test_parse_amount_german_format(self):
        """Test parsing German number format"""
        extractor = InvoiceExtractor()
        assert extractor._parse_amount("1.234,56") == 1234.56
        assert extractor._parse_amount("64,00") == 64.00
        assert extractor._parse_amount("12,16") == 12.16
    
    def test_parse_amount_us_format(self):
        """Test parsing US number format"""
        extractor = InvoiceExtractor()
        assert extractor._parse_amount("1234.56") == 1234.56
        assert extractor._parse_amount("64.00") == 64.00
    
    def test_normalize_date_german(self):
        """Test normalizing German date format"""
        extractor = InvoiceExtractor()
        assert extractor._normalize_date("22.05.2024") == "2024-05-22"
    
    def test_normalize_date_iso(self):
        """Test ISO date format"""
        extractor = InvoiceExtractor()
        assert extractor._normalize_date("2024-05-22") == "2024-05-22"
    
    def test_extract_invoice_number_pattern(self):
        """Test invoice number extraction"""
        extractor = InvoiceExtractor()
        text = "Bestellung AUFNR34343 vom 22.05.2024"
        result = extractor._extract_invoice_number(text)
        assert result == "AUFNR34343"
    
    def test_extract_customer_number(self):
        """Test customer number extraction"""
        extractor = InvoiceExtractor()
        text = "Kundennummer 0102860405"
        result = extractor._extract_customer_number(text)
        assert result == "0102860405"
    
    def test_extract_currency(self):
        """Test currency extraction"""
        extractor = InvoiceExtractor()
        text = "Gesamtwert EUR 76,16"
        result = extractor._extract_currency(text)
        assert result == "EUR"


