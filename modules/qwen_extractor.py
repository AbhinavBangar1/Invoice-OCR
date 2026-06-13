"""
Qwen Extractor - LLM-based data extraction from OCR text
"""
import json
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import *


class QwenExtractor:
    """Qwen LLM for invoice data extraction"""
    
    def __init__(self):
        print("Initializing Qwen Model")
        
        self.device = DEVICE if torch.cuda.is_available() else "cpu"
        print(f"  Using device: {self.device}")
        
        print("  Loading tokenizer")
        self.tokenizer = AutoTokenizer.from_pretrained(
            QWEN_MODEL,
            cache_dir=str(MODELS_CACHE_DIR)
        )
        
        print("  Loading model")
        self.model = AutoModelForCausalLM.from_pretrained(
            QWEN_MODEL,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto",
            cache_dir=str(MODELS_CACHE_DIR)
        )
        
        print(f"   Qwen model loaded on {self.model.device}!")
    
    def extract_json(self, text):
        """Extract JSON from LLM response"""
        start = text.find("{")
        end = text.rfind("}")
        
        if start == -1 or end == -1:
            return None
        
        json_str = text[start:end+1]
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            json_str = json_str.replace("'", '"')
            json_str = json_str.replace(",}", "}")
            json_str = json_str.replace(",]", "]")
            try:
                return json.loads(json_str)
            except:
                return None
    
    def extract(self):
        """
        Extract invoice data using Qwen LLM
        Returns: dict with extracted data
        """
        print("  Reading preprocessed OCR text")
        
        llm_input_file = INTERMEDIATE_DIR / "llm_input.txt"
        if not llm_input_file.exists():
            raise FileNotFoundError(f"Preprocessed text not found: {llm_input_file}")
        
        with open(llm_input_file, "r", encoding="utf-8") as f:
            ocr_text = f.read()
        
        # Simplified prompt
        messages = [
            {
                "role": "system",
                "content": """You are an invoice data extractor. Extract structured data from OCR text.

RULES:
1. Vendor name: The company/business name (usually at top, largest text)
2. Invoice number: Look for "Invoice #", "Bill #", etc.
3. Items: Products/services with quantity, price, and total
   - Quantity is typically 1-10 (small numbers)
   - Prices have currency symbols or decimals
   - Extract ONLY what you see clearly
4. Total: Look for "Total", "Grand Total", "Amount Due"

CONFIDENCE MARKERS:
 = High confidence (>80%)
~ = Medium confidence (60-80%)
? = Low confidence (<60%)

Prioritize  marked text.

OUTPUT: Valid JSON only, no explanations.

{
  "vendor_name": "string or unknown",
  "invoice_number": "string or unknown",
  "date": "string or unknown",
  "items": [
    {
      "name": "string",
      "quantity": "number or unknown",
      "unit_price": "string or unknown",
      "total": "string or unknown"
    }
  ],
  "subtotal": "string or unknown",
  "tax": "string or unknown",
  "total_amount": "string or unknown"
}"""
            },
            {
                "role": "user",
                "content": f"Extract invoice data from this OCR text:\n\n{ocr_text}"
            }
        ]
        
        print("  Generating response")
        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=800,
            do_sample=False,
            temperature=0.0,
            eos_token_id=self.tokenizer.eos_token_id,
            pad_token_id=self.tokenizer.pad_token_id
        )
        
        decoded = self.tokenizer.decode(
            outputs[0][inputs.input_ids.shape[-1]:],
            skip_special_tokens=True
        )
        
        print("  Parsing JSON")
        result = self.extract_json(decoded)
        
        if result is None:
            print("  Failed to extract JSON, using fallback")
            result = {
                "vendor_name": "unknown",
                "invoice_number": "unknown",
                "date": "unknown",
                "items": [],
                "total_amount": "unknown",
                "extraction_status": "failed"
            }
        else:
            result["extraction_status"] = "success"
        
        # Save output
        with open(INTERMEDIATE_DIR / "qwen_output.json", "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print("   Qwen extraction complete!")
        
        return {
            "qwen_result": result,
            "file": str(INTERMEDIATE_DIR / "qwen_output.json")
        }