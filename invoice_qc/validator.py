"""
Validation module - validates invoices against business rules
"""
from typing import List, Dict
from datetime import datetime
from invoice_qc.models import (
    Invoice, ValidationError, InvoiceValidationResult,
    ValidationSummary, ValidationReport
)


class InvoiceValidator:
    """Validates invoices against predefined rules"""
    
    KNOWN_CURRENCIES = {'EUR', 'USD', 'GBP', 'INR', 'CHF', 'JPY', 'CNY'}
    TOLERANCE = 0.02  # 2 cents tolerance for float comparisons
    
    def __init__(self):
        self.seen_invoices = set()  # For duplicate detection
    
    def validate_invoices(self, invoices: List[Invoice]) -> ValidationReport:
        """Validate a list of invoices and return comprehensive report"""
        results = []
        
        for invoice in invoices:
            result = self.validate_invoice(invoice)
            results.append(result)
        
        summary = self._create_summary(results)
        
        return ValidationReport(summary=summary, results=results)
    
    def validate_invoice(self, invoice: Invoice) -> InvoiceValidationResult:
        """Validate a single invoice against all rules"""
        errors = []
        warnings = []
        
        invoice_id = invoice.invoice_number or invoice.source_file or "UNKNOWN"
        
        # COMPLETENESS RULES
        errors.extend(self._check_completeness(invoice))
        
        # TYPE/FORMAT RULES
        errors.extend(self._check_formats(invoice))
        
        # BUSINESS RULES
        errors.extend(self._check_business_rules(invoice))
        
        # ANOMALY RULES
        errors.extend(self._check_anomalies(invoice))
        warnings.extend(self._check_warnings(invoice))
        
        is_valid = len(errors) == 0
        
        return InvoiceValidationResult(
            invoice_id=invoice_id,
            is_valid=is_valid,
            errors=errors,
            warnings=warnings
        )
    
    def _check_completeness(self, invoice: Invoice) -> List[ValidationError]:
        """Check required fields are present and non-empty"""
        errors = []
        
        # Rule 1: Invoice number must be present
        if not invoice.invoice_number or invoice.invoice_number.strip() == "":
            errors.append(ValidationError(
                rule="completeness_invoice_number",
                message="Invoice number is missing or empty",
                severity="error"
            ))
        
        # Rule 2: Seller and buyer names must be present
        if not invoice.seller_name or invoice.seller_name.strip() == "":
            errors.append(ValidationError(
                rule="completeness_seller_name",
                message="Seller name is missing or empty",
                severity="error"
            ))
        
        if not invoice.buyer_name or invoice.buyer_name.strip() == "":
            errors.append(ValidationError(
                rule="completeness_buyer_name",
                message="Buyer name is missing or empty",
                severity="error"
            ))
        
        # Rule 3: Invoice date must be present
        if not invoice.invoice_date:
            errors.append(ValidationError(
                rule="completeness_invoice_date",
                message="Invoice date is missing",
                severity="error"
            ))
        
        return errors
    
    def _check_formats(self, invoice: Invoice) -> List[ValidationError]:
        """Check data formats and types"""
        errors = []
        
        # Rule 4: Dates must be valid and parseable
        if invoice.invoice_date:
            if not self._is_valid_date(invoice.invoice_date):
                errors.append(ValidationError(
                    rule="format_invalid_invoice_date",
                    message=f"Invoice date '{invoice.invoice_date}' is not a valid date",
                    severity="error"
                ))
        
        if invoice.due_date:
            if not self._is_valid_date(invoice.due_date):
                errors.append(ValidationError(
                    rule="format_invalid_due_date",
                    message=f"Due date '{invoice.due_date}' is not a valid date",
                    severity="error"
                ))
        
        # Rule 5: Currency must be in known set
        if invoice.currency:
            if invoice.currency.upper() not in self.KNOWN_CURRENCIES:
                errors.append(ValidationError(
                    rule="format_unknown_currency",
                    message=f"Currency '{invoice.currency}' is not recognized. Expected one of: {', '.join(self.KNOWN_CURRENCIES)}",
                    severity="error"
                ))
        
        return errors
    
    def _check_business_rules(self, invoice: Invoice) -> List[ValidationError]:
        """Check business logic rules"""
        errors = []
        
        # Rule 6: gross_total ≈ net_total + tax_amount
        if all([invoice.gross_total is not None, 
                invoice.net_total is not None, 
                invoice.tax_amount is not None]):
            
            expected_gross = invoice.net_total + invoice.tax_amount
            diff = abs(invoice.gross_total - expected_gross)
            
            if diff > self.TOLERANCE:
                errors.append(ValidationError(
                    rule="business_totals_mismatch",
                    message=f"Gross total ({invoice.gross_total}) ≠ Net total ({invoice.net_total}) + Tax ({invoice.tax_amount}). Difference: {diff:.2f}",
                    severity="error"
                ))
        
        # Rule 7: Sum of line items ≈ net_total
        if invoice.line_items and invoice.net_total is not None:
            line_items_sum = sum(item.line_total for item in invoice.line_items)
            diff = abs(line_items_sum - invoice.net_total)
            
            if diff > self.TOLERANCE:
                errors.append(ValidationError(
                    rule="business_line_items_mismatch",
                    message=f"Sum of line items ({line_items_sum:.2f}) ≠ Net total ({invoice.net_total:.2f}). Difference: {diff:.2f}",
                    severity="error"
                ))
        
        # Additional: Due date should be after invoice date
        if invoice.invoice_date and invoice.due_date:
            if self._is_valid_date(invoice.invoice_date) and self._is_valid_date(invoice.due_date):
                inv_date = self._parse_date(invoice.invoice_date)
                due_date = self._parse_date(invoice.due_date)
                
                if inv_date and due_date and due_date < inv_date:
                    errors.append(ValidationError(
                        rule="business_due_before_invoice",
                        message=f"Due date ({invoice.due_date}) is before invoice date ({invoice.invoice_date})",
                        severity="error"
                    ))
        
        return errors
    
    def _check_anomalies(self, invoice: Invoice) -> List[ValidationError]:
        """Check for anomalies and duplicates"""
        errors = []
        
        # Rule 8: Totals must not be negative
        if invoice.net_total is not None and invoice.net_total < 0:
            errors.append(ValidationError(
                rule="anomaly_negative_net_total",
                message=f"Net total is negative: {invoice.net_total}",
                severity="error"
            ))
        
        if invoice.tax_amount is not None and invoice.tax_amount < 0:
            errors.append(ValidationError(
                rule="anomaly_negative_tax",
                message=f"Tax amount is negative: {invoice.tax_amount}",
                severity="error"
            ))
        
        if invoice.gross_total is not None and invoice.gross_total < 0:
            errors.append(ValidationError(
                rule="anomaly_negative_gross_total",
                message=f"Gross total is negative: {invoice.gross_total}",
                severity="error"
            ))
        
        # Duplicate detection
        if invoice.invoice_number:
            invoice_key = (
                invoice.invoice_number,
                invoice.seller_name or "",
                invoice.invoice_date or ""
            )
            
            if invoice_key in self.seen_invoices:
                errors.append(ValidationError(
                    rule="anomaly_duplicate_invoice",
                    message=f"Duplicate invoice detected: {invoice.invoice_number}",
                    severity="error"
                ))
            else:
                self.seen_invoices.add(invoice_key)
        
        return errors
    
    def _check_warnings(self, invoice: Invoice) -> List[ValidationError]:
        """Check for potential issues (warnings, not errors)"""
        warnings = []
        
        # Warning: Missing optional but recommended fields
        if not invoice.currency:
            warnings.append(ValidationError(
                rule="warning_missing_currency",
                message="Currency not specified",
                severity="warning"
            ))
        
        if not invoice.due_date:
            warnings.append(ValidationError(
                rule="warning_missing_due_date",
                message="Due date not specified",
                severity="warning"
            ))
        
        if not invoice.line_items:
            warnings.append(ValidationError(
                rule="warning_no_line_items",
                message="No line items found",
                severity="warning"
            ))
        
        # Warning: Unusual values
        if invoice.gross_total is not None and invoice.gross_total > 1000000:
            warnings.append(ValidationError(
                rule="warning_unusually_high_total",
                message=f"Gross total is unusually high: {invoice.gross_total}",
                severity="warning"
            ))
        
        return warnings
    
    def _is_valid_date(self, date_str: str) -> bool:
        """Check if date string is valid"""
        if not date_str:
            return False
        
        if date_str.lower() in ['immediate', 'sofort', 'asap']:
            return True
        
        return self._parse_date(date_str) is not None
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string to datetime object"""
        if not date_str:
            return None
        
        formats = [
            '%Y-%m-%d',
            '%d.%m.%Y',
            '%d/%m/%Y',
            '%m/%d/%Y',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        return None
    
    def _create_summary(self, results: List[InvoiceValidationResult]) -> ValidationSummary:
        """Create validation summary from results"""
        total = len(results)
        valid = sum(1 for r in results if r.is_valid)
        invalid = total - valid
        
        error_counts = {}
        warning_counts = {}
        
        for result in results:
            for error in result.errors:
                key = f"{error.rule}: {error.message}"
                error_counts[key] = error_counts.get(key, 0) + 1
            
            for warning in result.warnings:
                key = f"{warning.rule}: {warning.message}"
                warning_counts[key] = warning_counts.get(key, 0) + 1
        
        return ValidationSummary(
            total_invoices=total,
            valid_invoices=valid,
            invalid_invoices=invalid,
            error_counts=error_counts,
            warning_counts=warning_counts
        )