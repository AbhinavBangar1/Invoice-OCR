# from collections import defaultdict
# import json

# OCR_Y_THRESHOLD = 10  # Reduced for tighter grouping

# def parse_ocr_lines(raw_text):
#     """Parse OCR text file into structured format"""
#     rows = []
#     lines = raw_text.strip().split("\n")
    
#     # Skip header if present
#     start_idx = 1 if lines[0].lower().startswith("text") else 0
    
#     for line in lines[start_idx:]:
#         line = line.strip()
#         if not line:
#             continue

#         # Split by comma, but handle commas in text
#         parts = line.split(",")
#         if len(parts) < 6:
#             continue

#         # Text might contain commas, so rejoin everything except last 5 parts
#         text_parts = parts[:-5]
#         numeric_parts = parts[-5:]
        
#         text = ",".join(text_parts).strip()
        
#         try:
#             x, y, w, h, conf = [int(p) for p in numeric_parts]
            
#             # Filter very low confidence
#             if conf < 30:
#                 continue
            
#             rows.append({
#                 "text": text,
#                 "x": x,
#                 "y": y,
#                 "width": w,
#                 "height": h,
#                 "confidence": conf
#             })
#         except ValueError:
#             continue

#     return rows


# def group_rows_by_y(ocr_rows, y_threshold=OCR_Y_THRESHOLD):
#     """Group OCR results by Y position to form logical rows"""
#     if not ocr_rows:
#         return []
    
#     ocr_rows = sorted(ocr_rows, key=lambda r: r["y"])
#     grouped = []
    
#     for r in ocr_rows:
#         placed = False
#         for g in grouped:
#             # Check if within threshold of group's average Y
#             if abs(g["y_avg"] - r["y"]) <= y_threshold:
#                 g["cells"].append(r)
#                 # Update average Y
#                 g["y_avg"] = sum(c["y"] for c in g["cells"]) / len(g["cells"])
#                 placed = True
#                 break
        
#         if not placed:
#             grouped.append({
#                 "y_avg": r["y"],
#                 "cells": [r]
#             })
    
#     # Sort cells within each group by X position
#     for g in grouped:
#         g["cells"] = sorted(g["cells"], key=lambda c: c["x"])
    
#     return grouped


# def detect_columns(grouped_rows):
#     """Detect column structure based on X positions"""
#     all_x_positions = []
#     for g in grouped_rows:
#         for c in g["cells"]:
#             all_x_positions.append(c["x"])
    
#     if not all_x_positions:
#         return []
    
#     # Cluster X positions to find columns
#     all_x_positions = sorted(set(all_x_positions))
#     columns = []
#     current_col = [all_x_positions[0]]
    
#     X_CLUSTER_THRESHOLD = 50  # Pixels to consider same column
    
#     for x in all_x_positions[1:]:
#         if x - current_col[-1] <= X_CLUSTER_THRESHOLD:
#             current_col.append(x)
#         else:
#             columns.append(sum(current_col) // len(current_col))
#             current_col = [x]
    
#     if current_col:
#         columns.append(sum(current_col) // len(current_col))
    
#     return columns


# def normalize_rows(grouped_rows):
#     """Create structured output with row and column info"""
#     structured_rows = []
    
#     for idx, g in enumerate(grouped_rows, start=1):
#         # Merge cells that are very close (likely same word split by OCR)
#         merged_cells = []
#         temp_text = ""
#         temp_x = None
#         temp_conf = []
        
#         for i, cell in enumerate(g["cells"]):
#             if i == 0:
#                 temp_text = cell["text"]
#                 temp_x = cell["x"]
#                 temp_conf = [cell["confidence"]]
#             else:
#                 prev_cell = g["cells"][i-1]
#                 # If very close horizontally (within 15px), merge
#                 if cell["x"] - (prev_cell["x"] + prev_cell["width"]) < 15:
#                     temp_text += " " + cell["text"]
#                     temp_conf.append(cell["confidence"])
#                 else:
#                     # Save previous merged cell
#                     merged_cells.append({
#                         "text": temp_text,
#                         "x": temp_x,
#                         "confidence": sum(temp_conf) // len(temp_conf)
#                     })
#                     # Start new merged cell
#                     temp_text = cell["text"]
#                     temp_x = cell["x"]
#                     temp_conf = [cell["confidence"]]
        
#         # Don't forget last cell
#         if temp_text:
#             merged_cells.append({
#                 "text": temp_text,
#                 "x": temp_x,
#                 "confidence": sum(temp_conf) // len(temp_conf)
#             })
        
#         structured_rows.append({
#             "row_id": idx,
#             "y": int(g["y_avg"]),
#             "cells": merged_cells
#         })
    
#     return structured_rows


# def create_formatted_output(structured_rows):
#     """Create both JSON and simple text format for LLM"""
#     # JSON output
#     json_output = {
#         "rows": structured_rows,
#         "total_rows": len(structured_rows)
#     }
    
#     # Simple text format for LLM (easier to parse)
#     text_lines = []
#     for row in structured_rows:
#         line_parts = []
#         for cell in row["cells"]:
#             # Include confidence as annotation
#             conf_marker = "✓" if cell["confidence"] > 80 else "~" if cell["confidence"] > 60 else "?"
#             line_parts.append(f"{cell['text']}{conf_marker}")
#         text_lines.append(" | ".join(line_parts))
    
#     text_output = "\n".join(text_lines)
    
#     return json_output, text_output


# # ======== PIPELINE ========

# with open("bounding_boxes.txt", "r", encoding="utf-8") as f:
#     raw_ocr = f.read()

# print("Parsing OCR lines...")
# parsed = parse_ocr_lines(raw_ocr)
# print(f"Found {len(parsed)} valid OCR entries")

# print("Grouping by Y position...")
# grouped = group_rows_by_y(parsed)
# print(f"Grouped into {len(grouped)} rows")

# print("Normalizing rows...")
# structured_rows = normalize_rows(grouped)

# print("Creating outputs...")
# json_output, text_output = create_formatted_output(structured_rows)

# # Save structured JSON
# with open("structured_rows.json", "w", encoding="utf-8") as f:
#     json.dump(json_output, f, indent=2, ensure_ascii=False)

# # Save simple text for LLM
# with open("llm_input.txt", "w", encoding="utf-8") as f:
#     f.write(text_output)

# print("\n=== Preview (first 5 rows) ===")
# print(text_output.split("\n")[:5])
# print(f"\nSaved: structured_rows.json, llm_input.txt")

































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
        print("🔧 Initializing OCR Preprocessor...")
    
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
                conf_marker = "✓" if cell["confidence"] > 80 else "~" if cell["confidence"] > 60 else "?"
                line_parts.append(f"{cell['text']}{conf_marker}")
            text_lines.append(" | ".join(line_parts))
        
        text_output = "\n".join(text_lines)
        
        return json_output, text_output
    
    def process(self):
        """
        Process OCR results into structured format
        Returns: dict with structured data
        """
        print("  📖 Reading OCR results...")
        ocr_file = INTERMEDIATE_DIR / "bounding_boxes.txt"
        
        if not ocr_file.exists():
            raise FileNotFoundError(f"OCR results not found: {ocr_file}")
        
        with open(ocr_file, "r", encoding="utf-8") as f:
            raw_ocr = f.read()
        
        print("  🔄 Parsing OCR lines...")
        parsed = self.parse_ocr_lines(raw_ocr)
        print(f"  ✓ {len(parsed)} valid entries")
        
        print("  🔄 Grouping by Y position...")
        grouped = self.group_rows_by_y(parsed)
        print(f"  ✓ {len(grouped)} rows")
        
        print("  🔄 Normalizing rows...")
        structured_rows = self.normalize_rows(grouped)
        
        print("  🔄 Creating outputs...")
        json_output, text_output = self.create_formatted_output(structured_rows)
        
        # Save outputs
        with open(INTERMEDIATE_DIR / "structured_rows.json", "w", encoding="utf-8") as f:
            json.dump(json_output, f, indent=2, ensure_ascii=False)
        
        with open(INTERMEDIATE_DIR / "llm_input.txt", "w", encoding="utf-8") as f:
            f.write(text_output)
        
        print("  ✓ Preprocessing complete!")
        
        return {
            "structured_rows": json_output,
            "text_output": text_output,
            "files": {
                "json": str(INTERMEDIATE_DIR / "structured_rows.json"),
                "txt": str(INTERMEDIATE_DIR / "llm_input.txt")
            }
        }