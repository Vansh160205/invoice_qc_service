"""
CLI module - Command-line interface for invoice QC service
"""
import json
import sys
from pathlib import Path
import typer
from typing import Optional
from invoice_qc.extractor import InvoiceExtractor
from invoice_qc.validator import InvoiceValidator
from invoice_qc.models import Invoice

app = typer.Typer(help="Invoice QC Service - Extract and validate invoices from PDFs")


@app.command()
def extract(
    pdf_dir: str = typer.Option(..., "--pdf-dir", "-p", help="Directory containing PDF files"),
    output: str = typer.Option(..., "--output", "-o", help="Output JSON file path")
):
    """Extract invoice data from PDFs"""
    typer.echo(f"🔍 Extracting invoices from: {pdf_dir}")
    
    try:
        extractor = InvoiceExtractor()
        invoices = extractor.extract_from_directory(pdf_dir)
        
        # Convert to dict for JSON serialization
        invoices_dict = [inv.model_dump() for inv in invoices]
        
        # Save to file
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(invoices_dict, f, indent=2, ensure_ascii=False)
        
        typer.echo(f"✅ Extracted {len(invoices)} invoices")
        typer.echo(f"💾 Saved to: {output}")
        
    except Exception as e:
        typer.echo(f"❌ Error: {str(e)}", err=True)
        raise typer.Exit(code=1)


@app.command()
def validate(
    input_file: str = typer.Option(..., "--input", "-i", help="Input JSON file with invoices"),
    report: str = typer.Option(..., "--report", "-r", help="Output validation report file")
):
    """Validate invoices from JSON"""
    typer.echo(f"🔍 Validating invoices from: {input_file}")
    
    try:
        # Load invoices
        with open(input_file, 'r', encoding='utf-8') as f:
            invoices_data = json.load(f)
        
        invoices = [Invoice(**inv) for inv in invoices_data]
        
        # Validate
        validator = InvoiceValidator()
        validation_report = validator.validate_invoices(invoices)
        
        # Save report
        report_path = Path(report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report, 'w', encoding='utf-8') as f:
            json.dump(validation_report.model_dump(), f, indent=2, ensure_ascii=False)
        
        # Print summary
        _print_summary(validation_report)
        
        typer.echo(f"💾 Report saved to: {report}")
        
        # Exit with error code if there are invalid invoices
        if validation_report.summary.invalid_invoices > 0:
            raise typer.Exit(code=1)
        
    except FileNotFoundError:
        typer.echo(f"❌ Error: File not found: {input_file}", err=True)
        raise typer.Exit(code=1)
    except json.JSONDecodeError as e:
        typer.echo(f"❌ Error: Invalid JSON in {input_file}: {str(e)}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"❌ Error: {str(e)}", err=True)
        raise typer.Exit(code=1)


@app.command("full-run")
def full_run(
    pdf_dir: str = typer.Option(..., "--pdf-dir", "-p", help="Directory containing PDF files"),
    report: str = typer.Option(..., "--report", "-r", help="Output validation report file"),
    save_extracted: Optional[str] = typer.Option(None, "--save-extracted", "-s", help="Save extracted JSON to this file")
):
    """Extract and validate invoices in one go"""
    typer.echo("🚀 Running full extraction and validation pipeline")
    typer.echo("=" * 60)
    
    try:
        # Step 1: Extract
        typer.echo(f"\n📄 Step 1: Extracting from {pdf_dir}")
        extractor = InvoiceExtractor()
        invoices = extractor.extract_from_directory(pdf_dir)
        typer.echo(f"✅ Extracted {len(invoices)} invoices")
        
        # Optionally save extracted data
        if save_extracted:
            invoices_dict = [inv.model_dump() for inv in invoices]
            with open(save_extracted, 'w', encoding='utf-8') as f:
                json.dump(invoices_dict, f, indent=2, ensure_ascii=False)
            typer.echo(f"💾 Extracted data saved to: {save_extracted}")
        
        # Step 2: Validate
        typer.echo(f"\n🔍 Step 2: Validating invoices")
        validator = InvoiceValidator()
        validation_report = validator.validate_invoices(invoices)
        
        # Save report
        report_path = Path(report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report, 'w', encoding='utf-8') as f:
            json.dump(validation_report.model_dump(), f, indent=2, ensure_ascii=False)
        
        # Print summary
        typer.echo("\n" + "=" * 60)
        typer.echo("📊 VALIDATION SUMMARY")
        typer.echo("=" * 60)
        _print_summary(validation_report)
        
        typer.echo(f"\n💾 Full report saved to: {report}")
        
        # Exit with error code if there are invalid invoices
        if validation_report.summary.invalid_invoices > 0:
            typer.echo("\n⚠️  Some invoices failed validation")
            raise typer.Exit(code=1)
        else:
            typer.echo("\n✅ All invoices passed validation!")
        
    except Exception as e:
        typer.echo(f"\n❌ Error: {str(e)}", err=True)
        raise typer.Exit(code=1)


def _print_summary(validation_report):
    """Print validation summary to console"""
    summary = validation_report.summary
    
    typer.echo(f"\n📈 Total Invoices: {summary.total_invoices}")
    typer.echo(f"✅ Valid: {summary.valid_invoices}")
    typer.echo(f"❌ Invalid: {summary.invalid_invoices}")
    
    if summary.error_counts:
        typer.echo(f"\n🔴 Top Errors:")
        sorted_errors = sorted(summary.error_counts.items(), key=lambda x: x[1], reverse=True)
        for i, (error, count) in enumerate(sorted_errors[:5], 1):
            typer.echo(f"  {i}. [{count}x] {error}")
    
    if summary.warning_counts:
        typer.echo(f"\n⚠️  Warnings:")
        sorted_warnings = sorted(summary.warning_counts.items(), key=lambda x: x[1], reverse=True)
        for i, (warning, count) in enumerate(sorted_warnings[:3], 1):
            typer.echo(f"  {i}. [{count}x] {warning}")
    
    # Show details for invalid invoices
    invalid_results = [r for r in validation_report.results if not r.is_valid]
    if invalid_results:
        typer.echo(f"\n❌ Invalid Invoice Details:")
        for result in invalid_results[:3]:  # Show first 3
            typer.echo(f"\n  Invoice: {result.invoice_id}")
            for error in result.errors[:3]:  # Show first 3 errors
                typer.echo(f"    • {error.message}")


@app.command()
def version():
    """Show version information"""
    typer.echo("Invoice QC Service v1.0.0")


if __name__ == "__main__":
    app()