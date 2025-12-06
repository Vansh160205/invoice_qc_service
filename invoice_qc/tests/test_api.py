# ============= invoice_qc/tests/test_api.py =============
"""Tests for FastAPI endpoints"""
import pytest
from fastapi.testclient import TestClient
from invoice_qc.api import app


client = TestClient(app)


class TestAPI:
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "service" in response.json()
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
    
    def test_validate_json_valid_invoice(self):
        """Test validation endpoint with valid invoice"""
        invoice_data = [{
            "invoice_number": "INV-001",
            "invoice_date": "2024-05-22",
            "seller_name": "ABC Corporation",
            "buyer_name": "Example Company",
            "currency": "EUR",
            "net_total": 64.00,
            "tax_amount": 12.16,
            "gross_total": 76.16
        }]
        
        response = client.post("/validate-json", json=invoice_data)
        assert response.status_code == 200
        
        result = response.json()
        assert "summary" in result
        assert "results" in result
        assert result["summary"]["total_invoices"] == 1
        assert result["summary"]["valid_invoices"] == 1
    
    def test_validate_json_invalid_invoice(self):
        """Test validation endpoint with invalid invoice"""
        invoice_data = [{
            "invoice_number": "INV-001",
            # Missing required fields
        }]
        
        response = client.post("/validate-json", json=invoice_data)
        assert response.status_code == 200
        
        result = response.json()
        assert result["summary"]["invalid_invoices"] == 1
        assert len(result["results"][0]["errors"]) > 0
    
    def test_validation_rules_endpoint(self):
        """Test validation rules documentation endpoint"""
        response = client.get("/validation-rules")
        assert response.status_code == 200
        
        rules = response.json()
        assert "completeness_rules" in rules
        assert "format_rules" in rules
        assert "business_rules" in rules
        assert "anomaly_rules" in rules
        