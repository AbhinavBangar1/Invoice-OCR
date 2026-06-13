# OCR Invoice Extractor

A robust, multi-model OCR pipeline designed for extracting structured data from handwritten invoices and receipts. This project combines traditional OCR techniques with modern vision-language models to cross-validate and reliably extract critical invoice data.

## Architecture

The system utilizes a 5-stage extraction pipeline:

1. **OCR Extraction (Tesseract)**: Image preprocessing and text extraction using Tesseract, optimized for colored backgrounds and highlights.
2. **Data Structuring**: Preprocesses the raw OCR bounding boxes into logical rows and columns.
3. **Document Understanding (Donut)**: Optional extraction layer using the HuggingFace `donut-base-finetuned-cord-v2` model for visual document understanding.
4. **LLM Extraction (Qwen)**: Data extraction using the `Qwen2.5-1.5B-Instruct` model to intelligently parse the structured OCR text into a JSON schema.
5. **Result Merging and Validation**: A cross-validation layer that compares outputs from Donut and Qwen, resolves extraction conflicts, and produces a final structured JSON result with confidence scoring.

## Project Structure

* `main.py`: The primary entry point for executing the pipeline.
* `config.py`: Configuration settings, including model paths, confidence thresholds, and model toggling.
* `modules/`:
  * `ocr_extractor.py`: Tesseract OCR integration with multi-pass image preprocessing.
  * `preprocessor.py`: Logic for grouping and structuring raw OCR text.
  * `donut_extractor.py`: Integration for the Donut vision-encoder-decoder model.
  * `qwen_extractor.py`: Prompt-based extraction using the Qwen LLM.
  * `merger.py`: The cross-validation and merging logic.

## Setup and Requirements

### Prerequisites
* Python 3.8+
* Tesseract OCR installed on your system.
* PyTorch
* Transformers (HuggingFace)
* OpenCV (`cv2`)
* PyTesseract

### Installation

1. Ensure Tesseract OCR is installed and the path is correctly set in `config.py` (`TESSERACT_PATH`).
2. Install the required Python dependencies.

## Usage

Run the main script and provide the path to the image you wish to process:

```bash
python main.py <path_to_image>
```

Example:
```bash
python main.py test_bill.jpg
```

### Configuration
You can toggle the usage of the Donut and Qwen models, as well as adjust OCR confidence thresholds, by modifying `config.py`. Set `USE_DONUT = False` or `USE_QWEN = False` to bypass specific extraction models for faster processing.

## Output

The pipeline outputs structured data to the console and saves the final JSON, along with intermediate processing files, to the `output/` directory.

The final JSON output includes:
* Vendor Name
* Invoice Number
* Date
* Subtotal, Tax, and Total Amount
* Line Items (Name, Quantity, Unit Price, Total)
* Overall Confidence Score
* Validation Notes (If models disagreed during merging)

### Example Input

You can test the pipeline using one of the sample images included in the repository:

![Example Receipt](readme_ex.jpg)

### Example Output

Below is an example of the finalized JSON output from a processed receipt:
> **Note:** The subtotal and total values appear incorrect — however, this reflects the 
> source document itself, not a pipeline error. The pipeline faithfully extracts 
> what is present in the invoice without altering values, which can be verified 
> against the sample input image. Handwritten invoice support is under active development.

```json
{
  "vendor_name": "BORCELLE STUDIOS",
  "invoice_number": "578412",
  "date": "24/12/2035",
  "items": [
    {
      "name": "Flyer",
      "quantity": 1,
      "unit_price": "$15",
      "total": "$15"
    },
    {
      "name": "Banner",
      "quantity": 1,
      "unit_price": "$25",
      "total": "$25"
    },
    {
      "name": "Business Card",
      "quantity": 1,
      "unit_price": "$25",
      "total": "$25"
    },
    {
      "name": "Brochure",
      "quantity": 1,
      "unit_price": "$25",
      "total": "$25"
    }
  ],
  "subtotal": "$150",
  "tax": "$15",
  "total_amount": "$265",
  "confidence": {
    "vendor_name": "high",
    "total_amount": "high",
    "items": "high"
  },
  "source": {
    "vendor_name": "qwen",
    "total_amount": "both_agree",
    "subtotal": "qwen",
    "tax": "qwen",
    "items": "qwen",
    "date": "qwen",
    "invoice_number": "qwen"
  },
  "validation_notes": [],
  "overall_confidence": 100.0,
  "extraction_methods": [
    "donut",
    "qwen"
  ]
}
```

> Note: Tested on printed receipts. Handwritten invoice support is under active development.

## Status
| Feature | Status |
|---|---|
| Printed receipt extraction | Functional |
| Handwritten invoice extraction | In Development |
| Multi-model cross-validation | Functional |
| Confidence scoring | Functional |
