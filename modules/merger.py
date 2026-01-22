# import json

# def load_json(filepath):
#     try:
#         with open(filepath, "r", encoding="utf-8") as f:
#             return json.load(f)
#     except:
#         return None

# # Load both outputs
# donut_result = load_json("donut_output2.json")
# qwen_result = load_json("invoice_output.json")

# def merge_results(donut_data, qwen_data):
#     """Merge and validate results from both models"""
#     merged = {
#         "vendor_name": "unknown",
#         "invoice_number": "unknown",
#         "date": "unknown",
#         "items": [],
#         "total_amount": "unknown",
#         "confidence": {},
#         "source": {}
#     }
    
#     # Vendor name - prefer Qwen if confident
#     if qwen_data and qwen_data.get("vendor_name") != "unknown":
#         merged["vendor_name"] = qwen_data["vendor_name"]
#         merged["source"]["vendor_name"] = "qwen"
#         merged["confidence"]["vendor_name"] = "high"
#     elif donut_data and "company" in donut_data:
#         merged["vendor_name"] = donut_data["company"]
#         merged["source"]["vendor_name"] = "donut"
#         merged["confidence"]["vendor_name"] = "medium"
    
#     # Total - cross-validate both models
#     qwen_total = qwen_data.get("total_amount") if qwen_data else None
#     donut_total = donut_data.get("total", {}).get("total_price") if donut_data else None
    
#     if qwen_total and donut_total:
#         # Both models agree (approximately)
#         qwen_num = float(''.join(c for c in str(qwen_total) if c.isdigit() or c == '.'))
#         donut_num = float(''.join(c for c in str(donut_total) if c.isdigit() or c == '.'))
        
#         if abs(qwen_num - donut_num) / max(qwen_num, donut_num) < 0.1:  # Within 10%
#             merged["total_amount"] = qwen_total
#             merged["confidence"]["total_amount"] = "high"
#             merged["source"]["total_amount"] = "both_agree"
#         else:
#             merged["total_amount"] = qwen_total
#             merged["confidence"]["total_amount"] = "medium"
#             merged["source"]["total_amount"] = "qwen"
#             merged["validation_warning"] = f"Models disagree: Qwen={qwen_total}, Donut={donut_total}"
#     elif qwen_total:
#         merged["total_amount"] = qwen_total
#         merged["source"]["total_amount"] = "qwen"
#     elif donut_total:
#         merged["total_amount"] = donut_total
#         merged["source"]["total_amount"] = "donut"
    
#     # Items - prefer Qwen's detailed extraction
#     if qwen_data and qwen_data.get("items"):
#         merged["items"] = qwen_data["items"]
#         merged["source"]["items"] = "qwen"
#     elif donut_data and "menu" in donut_data:
#         # Convert Donut format to standard
#         merged["items"] = []
#         for item in donut_data["menu"]:
#             merged["items"].append({
#                 "name": item.get("nm", "unknown"),
#                 "quantity": item.get("cnt", "unknown"),
#                 "unit_price": item.get("price", "unknown"),
#                 "total": item.get("price", "unknown")
#             })
#         merged["source"]["items"] = "donut"
    
#     # Date
#     if qwen_data and qwen_data.get("date") != "unknown":
#         merged["date"] = qwen_data["date"]
#         merged["source"]["date"] = "qwen"
#     elif donut_data and "date" in donut_data:
#         merged["date"] = donut_data["date"]
#         merged["source"]["date"] = "donut"
    
#     # Invoice number
#     if qwen_data and qwen_data.get("invoice_number") != "unknown":
#         merged["invoice_number"] = qwen_data["invoice_number"]
#         merged["source"]["invoice_number"] = "qwen"
    
#     return merged

# if donut_result and qwen_result:
#     print("Merging results from both models...")
#     final_result = merge_results(donut_result, qwen_result)
    
#     with open("final_merged_output.json", "w", encoding="utf-8") as f:
#         json.dump(final_result, f, indent=2, ensure_ascii=False)
    
#     print("\n=== Final Merged Result ===")
#     print(json.dumps(final_result, indent=2, ensure_ascii=False))
# else:
#     print("Error: Could not load both model outputs")







"""
Result Merger - Combine and validate Donut + Qwen results
"""
import json
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import *


class ResultMerger:
    """Merge and validate results from multiple extraction methods"""
    
    def __init__(self):
        print("🔀 Initializing Result Merger...")
    
    def load_json(self, filepath):
        """Load JSON file safely"""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return None
    
    def merge_results(self, donut_data, qwen_data):
        """Merge and validate results from both models"""
        merged = {
            "vendor_name": "unknown",
            "invoice_number": "unknown",
            "date": "unknown",
            "items": [],
            "subtotal": "unknown",
            "tax": "unknown",
            "total_amount": "unknown",
            "confidence": {},
            "source": {},
            "validation_notes": []
        }
        
        # Vendor name
        if qwen_data and qwen_data.get("vendor_name") != "unknown":
            merged["vendor_name"] = qwen_data["vendor_name"]
            merged["source"]["vendor_name"] = "qwen"
            merged["confidence"]["vendor_name"] = "high"
        elif donut_data and donut_data.get("company"):
            merged["vendor_name"] = donut_data["company"]
            merged["source"]["vendor_name"] = "donut"
            merged["confidence"]["vendor_name"] = "medium"
        
        # Total - cross-validate
        qwen_total = qwen_data.get("total_amount") if qwen_data else None
        donut_total = None
        if donut_data and "total" in donut_data:
            donut_total = donut_data["total"].get("total_price")
        
        if qwen_total and donut_total:
            try:
                qwen_num = float(''.join(c for c in str(qwen_total) if c.isdigit() or c == '.'))
                donut_num = float(''.join(c for c in str(donut_total) if c.isdigit() or c == '.'))
                
                diff_percent = abs(qwen_num - donut_num) / max(qwen_num, donut_num)
                
                if diff_percent < 0.1:
                    merged["total_amount"] = qwen_total
                    merged["confidence"]["total_amount"] = "high"
                    merged["source"]["total_amount"] = "both_agree"
                else:
                    merged["total_amount"] = qwen_total
                    merged["confidence"]["total_amount"] = "medium"
                    merged["source"]["total_amount"] = "qwen_preferred"
                    merged["validation_notes"].append(
                        f"Total mismatch: Qwen={qwen_total}, Donut={donut_total}"
                    )
            except:
                merged["total_amount"] = qwen_total if qwen_total else donut_total
                merged["source"]["total_amount"] = "qwen" if qwen_total else "donut"
        elif qwen_total:
            merged["total_amount"] = qwen_total
            merged["source"]["total_amount"] = "qwen"
        elif donut_total:
            merged["total_amount"] = donut_total
            merged["source"]["total_amount"] = "donut"
        
        # Subtotal and Tax from Qwen
        if qwen_data:
            if qwen_data.get("subtotal") != "unknown":
                merged["subtotal"] = qwen_data["subtotal"]
                merged["source"]["subtotal"] = "qwen"
            if qwen_data.get("tax") != "unknown":
                merged["tax"] = qwen_data["tax"]
                merged["source"]["tax"] = "qwen"
        
        # Items - prefer Qwen's detailed extraction
        if qwen_data and qwen_data.get("items"):
            merged["items"] = qwen_data["items"]
            merged["source"]["items"] = "qwen"
            merged["confidence"]["items"] = "high" if len(qwen_data["items"]) > 0 else "low"
        elif donut_data and "menu" in donut_data:
            merged["items"] = []
            for item in donut_data["menu"]:
                merged["items"].append({
                    "name": item.get("nm", "unknown"),
                    "quantity": item.get("cnt", "unknown"),
                    "unit_price": item.get("price", "unknown"),
                    "total": item.get("price", "unknown")
                })
            merged["source"]["items"] = "donut"
            merged["confidence"]["items"] = "medium"
        
        # Date
        if qwen_data and qwen_data.get("date") != "unknown":
            merged["date"] = qwen_data["date"]
            merged["source"]["date"] = "qwen"
        elif donut_data and donut_data.get("date"):
            merged["date"] = donut_data["date"]
            merged["source"]["date"] = "donut"
        
        # Invoice number
        if qwen_data and qwen_data.get("invoice_number") != "unknown":
            merged["invoice_number"] = qwen_data["invoice_number"]
            merged["source"]["invoice_number"] = "qwen"
        
        return merged
    
    def calculate_overall_confidence(self, merged_data):
        """Calculate overall extraction confidence score"""
        score = 0
        max_score = 0
        
        critical_fields = ["vendor_name", "total_amount", "items"]
        
        for field in critical_fields:
            max_score += 1
            if field in merged_data and merged_data[field] != "unknown":
                if field == "items" and len(merged_data[field]) > 0:
                    score += 1
                elif field != "items":
                    score += 1
        
        return round((score / max_score * 100), 2) if max_score > 0 else 0
    
    def merge(self, use_donut=True, use_qwen=True):
        """
        Merge results from Donut and Qwen
        Returns: final merged result
        """
        print("  📥 Loading extraction results...")
        
        donut_data = None
        qwen_data = None
        
        if use_donut:
            donut_file = INTERMEDIATE_DIR / "donut_output.json"
            if donut_file.exists():
                donut_data = self.load_json(donut_file)
                print("  ✓ Loaded Donut results")
            else:
                print("  ⚠️  Donut results not found")
        
        if use_qwen:
            qwen_file = INTERMEDIATE_DIR / "qwen_output.json"
            if qwen_file.exists():
                qwen_data = self.load_json(qwen_file)
                print("  ✓ Loaded Qwen results")
            else:
                print("  ⚠️  Qwen results not found")
        
        if not donut_data and not qwen_data:
            raise ValueError("No extraction results found to merge")
        
        print("  🔄 Merging results...")
        merged = self.merge_results(donut_data, qwen_data)
        
        # Calculate confidence
        overall_confidence = self.calculate_overall_confidence(merged)
        merged["overall_confidence"] = overall_confidence
        
        # Add metadata
        merged["extraction_methods"] = []
        if donut_data:
            merged["extraction_methods"].append("donut")
        if qwen_data:
            merged["extraction_methods"].append("qwen")
        
        # Save final result
        output_file = FINAL_DIR / "final_invoice_data.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2, ensure_ascii=False)
        
        print(f"  ✓ Merge complete! Confidence: {overall_confidence}%")
        
        return {
            "final_result": merged,
            "confidence": overall_confidence,
            "file": str(output_file)
        }