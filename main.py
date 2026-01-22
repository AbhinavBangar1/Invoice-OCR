#!/usr/bin/env python3
"""
OCR Invoice Extractor - Main Pipeline
Usage: python main.py <image_path>
"""
import sys
from pathlib import Path
import json
from datetime import datetime

# Import modules
from modules import (
    OCRExtractor,
    OCRPreprocessor,
    DonutExtractor,
    QwenExtractor,
    ResultMerger
)
from config import *


def print_step(step_num, step_name):
    """Print step header"""
    print(f"\n{'='*60}")
    print(f"  STEP {step_num}: {step_name}")
    print('='*60)


def print_result_summary(result):
    """Print nice summary of extraction results"""
    print("\n" + "="*60)
    print("  📊 EXTRACTION SUMMARY")
    print("="*60)
    
    data = result['final_result']
    
    print(f"\n✓ Overall Confidence: {result['confidence']}%")
    print(f"✓ Extraction Methods: {', '.join(data['extraction_methods'])}")
    
    print("\n📋 EXTRACTED DATA:")
    print(f"  Vendor: {data['vendor_name']}")
    print(f"  Invoice #: {data['invoice_number']}")
    print(f"  Date: {data['date']}")
    print(f"  Total Amount: {data['total_amount']}")
    
    if data['items']:
        print(f"\n  📦 Items ({len(data['items'])}):")
        for i, item in enumerate(data['items'][:5], 1):  # Show first 5
            print(f"    {i}. {item['name']} - Qty: {item['quantity']} - Total: {item['total']}")
        if len(data['items']) > 5:
            print(f"    ... and {len(data['items']) - 5} more items")
    
    if data.get('validation_notes'):
        print("\n  ⚠️  Validation Notes:")
        for note in data['validation_notes']:
            print(f"    - {note}")
    
    print(f"\n✓ Full results saved to: {result['file']}")
    print("="*60 + "\n")


def main(image_path):
    """
    Main pipeline execution
    """
    start_time = datetime.now()
    
    print(f"📅 Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 Input Image: {image_path}\n")
    
    # Validate image exists
    image_path = Path(image_path)
    if not image_path.exists():
        print(f"❌ Error: Image not found: {image_path}")
        sys.exit(1)
    
    try:
        # STEP 1: OCR Extraction
        print_step(1, "OCR Extraction with Tesseract")
        ocr_extractor = OCRExtractor()
        ocr_result = ocr_extractor.extract(image_path)
        print(f"✓ Extracted {ocr_result['total_entries']} OCR entries")
        print(f"✓ High confidence entries: {ocr_result['high_confidence']}")
        
        # STEP 2: Preprocessing
        print_step(2, "Preprocessing & Structuring OCR Data")
        preprocessor = OCRPreprocessor()
        preprocess_result = preprocessor.process()
        print(f"✓ Structured into {preprocess_result['structured_rows']['total_rows']} rows")
        
        # STEP 3: Donut Extraction (optional)
        donut_result = None
        if USE_DONUT:
            print_step(3, "Donut Model Extraction")
            try:
                donut_extractor = DonutExtractor()
                donut_result = donut_extractor.extract(image_path)
                print("✓ Donut extraction successful")
            except Exception as e:
                print(f"⚠️  Donut extraction failed: {e}")
                print("⚠️  Continuing without Donut results...")
        else:
            print("\n⏭️  Skipping Donut (USE_DONUT=False in config)")
        
        # STEP 4: Qwen LLM Extraction
        qwen_result = None
        if USE_QWEN:
            print_step(4, "Qwen LLM Extraction")
            try:
                qwen_extractor = QwenExtractor()
                qwen_result = qwen_extractor.extract()
                print("✓ Qwen extraction successful")
            except Exception as e:
                print(f"⚠️  Qwen extraction failed: {e}")
                print("⚠️  Continuing without Qwen results...")
        else:
            print("\n⏭️  Skipping Qwen (USE_QWEN=False in config)")
        
        # STEP 5: Merge Results
        print_step(5, "Merging & Validating Results")
        merger = ResultMerger()
        final_result = merger.merge(
            use_donut=USE_DONUT and donut_result is not None,
            use_qwen=USE_QWEN and qwen_result is not None
        )
        
        # Print summary
        print_result_summary(final_result)
        
        # Calculate duration
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"⏱️  Total processing time: {duration:.2f} seconds")
        print(f"✅ EXTRACTION COMPLETE!\n")
        
        return final_result
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <image_path>")
        print("\nExample:")
        print("  python main.py invoice.png")
        print("  python main.py test.png")
        sys.exit(1)
    
    image_path = sys.argv[1]
    result = main(image_path)