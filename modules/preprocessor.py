"""
OCR Preprocessor - Structure OCR results into rows and columns
"""
import json
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import *


class OCRPreprocessor:
    """Preprocess and structure OCR data"""
    
    def __init__(self):
        print("Initializing OCR Preprocessor")
    
    def parse_ocr_lines(self, raw_text):
        """Parse OCR text file into structured format"""
        rows = []
        lines = raw_text.strip().split("\n")
        
        start_idx = 1 if lines[0].lower().startswith("text") else 0
        
        for line in lines[start_idx:]:
            line = line.strip()
            if not line:
                continue
            
            parts = line.split(",")
            if len(parts) < 6:
                continue
            
            text_parts = parts[:-5]
            numeric_parts = parts[-5:]
            
            text = ",".join(text_parts).strip()
            
            try:
                x, y, w, h, conf = [int(p) for p in numeric_parts]
                
                if conf < MIN_CONFIDENCE:
                    continue
                
                rows.append({
                    "text": text,
                    "x": x,
                    "y": y,
                    "width": w,
                    "height": h,
                    "confidence": conf
                })
            except ValueError:
                continue
        
        return rows
    
    def group_rows_by_y(self, ocr_rows):
        """Group OCR results by Y position to form logical rows"""
        if not ocr_rows:
            return []
        
        ocr_rows = sorted(ocr_rows, key=lambda r: r["y"])
        grouped = []
        
        for r in ocr_rows:
            placed = False
            for g in grouped:
                if abs(g["y_avg"] - r["y"]) <= Y_THRESHOLD:
                    g["cells"].append(r)
                    g["y_avg"] = sum(c["y"] for c in g["cells"]) / len(g["cells"])
                    placed = True
                    break
            
            if not placed:
                grouped.append({
                    "y_avg": r["y"],
                    "cells": [r]
                })
        
        for g in grouped:
            g["cells"] = sorted(g["cells"], key=lambda c: c["x"])
        
        return grouped
    
    def normalize_rows(self, grouped_rows):
        """Create structured output with merged cells"""
        structured_rows = []
        
        for idx, g in enumerate(grouped_rows, start=1):
            merged_cells = []
            temp_text = ""
            temp_x = None
            temp_conf = []
            
            for i, cell in enumerate(g["cells"]):
                if i == 0:
                    temp_text = cell["text"]
                    temp_x = cell["x"]
                    temp_conf = [cell["confidence"]]
                else:
                    prev_cell = g["cells"][i-1]
                    if cell["x"] - (prev_cell["x"] + prev_cell["width"]) < 15:
                        temp_text += " " + cell["text"]
                        temp_conf.append(cell["confidence"])
                    else:
                        merged_cells.append({
                            "text": temp_text,
                            "x": temp_x,
                            "confidence": sum(temp_conf) // len(temp_conf)
                        })
                        temp_text = cell["text"]
                        temp_x = cell["x"]
                        temp_conf = [cell["confidence"]]
            
            if temp_text:
                merged_cells.append({
                    "text": temp_text,
                    "x": temp_x,
                    "confidence": sum(temp_conf) // len(temp_conf)
                })
            
            structured_rows.append({
                "row_id": idx,
                "y": int(g["y_avg"]),
                "cells": merged_cells
            })
        
        return structured_rows
    
    def create_formatted_output(self, structured_rows):
        """Create both JSON and simple text format for LLM"""
        json_output = {
            "rows": structured_rows,
            "total_rows": len(structured_rows)
        }
        
        text_lines = []
        for row in structured_rows:
            line_parts = []
            for cell in row["cells"]:
                conf_marker = "" if cell["confidence"] > 80 else "~" if cell["confidence"] > 60 else "?"
                line_parts.append(f"{cell['text']}{conf_marker}")
            text_lines.append(" | ".join(line_parts))
        
        text_output = "\n".join(text_lines)
        
        return json_output, text_output
    
    def process(self):
        """
        Process OCR results into structured format
        Returns: dict with structured data
        """
        print("  Reading OCR results")
        ocr_file = INTERMEDIATE_DIR / "bounding_boxes.txt"
        
        if not ocr_file.exists():
            raise FileNotFoundError(f"OCR results not found: {ocr_file}")
        
        with open(ocr_file, "r", encoding="utf-8") as f:
            raw_ocr = f.read()
        
        print("  Parsing OCR lines")
        parsed = self.parse_ocr_lines(raw_ocr)
        print(f"   {len(parsed)} valid entries")
        
        print("  Grouping by Y position")
        grouped = self.group_rows_by_y(parsed)
        print(f"   {len(grouped)} rows")
        
        print("  Normalizing rows")
        structured_rows = self.normalize_rows(grouped)
        
        print("  Creating outputs")
        json_output, text_output = self.create_formatted_output(structured_rows)
        
        # Save outputs
        with open(INTERMEDIATE_DIR / "structured_rows.json", "w", encoding="utf-8") as f:
            json.dump(json_output, f, indent=2, ensure_ascii=False)
        
        with open(INTERMEDIATE_DIR / "llm_input.txt", "w", encoding="utf-8") as f:
            f.write(text_output)
        
        print("   Preprocessing complete!")
        
        return {
            "structured_rows": json_output,
            "text_output": text_output,
            "files": {
                "json": str(INTERMEDIATE_DIR / "structured_rows.json"),
                "txt": str(INTERMEDIATE_DIR / "llm_input.txt")
            }
        }