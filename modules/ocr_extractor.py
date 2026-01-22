# import cv2
# import pytesseract
# import json
# import numpy as np

# # Windows Tesseract path
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# def preprocess_for_colored_text(image):
#     """
#     Enhanced preprocessing specifically for invoices with colored backgrounds
#     and highlighted text (green, yellow, etc.)
#     """
#     # Convert to different color spaces to capture colored text
#     gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
#     hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    
#     # Method 1: Standard grayscale with enhanced contrast
#     clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
#     enhanced_gray = clahe.apply(gray)
    
#     # Method 2: Extract text from colored regions (green highlights)
#     # Green range in HSV
#     lower_green = np.array([35, 40, 40])
#     upper_green = np.array([85, 255, 255])
#     green_mask = cv2.inRange(hsv, lower_green, upper_green)
    
#     # Yellow range in HSV
#     lower_yellow = np.array([20, 40, 40])
#     upper_yellow = np.array([35, 255, 255])
#     yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
    
#     # Combine masks
#     color_mask = cv2.bitwise_or(green_mask, yellow_mask)
    
#     # Invert to get text (text is usually dark on colored background)
#     colored_regions = cv2.bitwise_not(color_mask)
    
#     # Method 3: Adaptive thresholding on enhanced image
#     thresh1 = cv2.adaptiveThreshold(
#         enhanced_gray, 255,
#         cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#         cv2.THRESH_BINARY,
#         15, 8
#     )
    
#     # Method 4: Otsu's thresholding
#     _, thresh2 = cv2.threshold(
#         enhanced_gray, 0, 255,
#         cv2.THRESH_BINARY + cv2.THRESH_OTSU
#     )
    
#     # Combine all methods
#     combined = cv2.bitwise_and(thresh1, thresh2)
#     combined = cv2.bitwise_or(combined, colored_regions)
    
#     # Clean up noise
#     kernel = np.ones((2, 2), np.uint8)
#     cleaned = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)
#     cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
    
#     return cleaned, enhanced_gray, thresh1, thresh2

# def detect_table_structure(image):
#     """
#     Detect table lines to help with row/column detection
#     """
#     gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
#     # Detect horizontal lines
#     horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
#     horizontal_lines = cv2.morphologyEx(gray, cv2.MORPH_OPEN, horizontal_kernel)
    
#     # Detect vertical lines
#     vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
#     vertical_lines = cv2.morphologyEx(gray, cv2.MORPH_OPEN, vertical_kernel)
    
#     # Combine
#     table_structure = cv2.add(horizontal_lines, vertical_lines)
    
#     return table_structure

# # Load image
# image = cv2.imread("test.png")
# if image is None:
#     print("Error: Could not load image 'test.png'")
#     exit(1)

# orig = image.copy()
# height, width = image.shape[:2]

# print(f"Image size: {width}x{height}")

# # Detect table structure first
# table_structure = detect_table_structure(image)
# cv2.imwrite("debug_table_structure.jpg", table_structure)

# # Preprocess with multiple methods
# processed, enhanced, thresh1, thresh2 = preprocess_for_colored_text(image)

# # Save debug images
# cv2.imwrite("debug_enhanced.jpg", enhanced)
# cv2.imwrite("debug_thresh1.jpg", thresh1)
# cv2.imwrite("debug_thresh2.jpg", thresh2)
# cv2.imwrite("debug_processed.jpg", processed)

# print("Saved debug images: debug_enhanced.jpg, debug_processed.jpg, etc.")

# # Run OCR with multiple configurations and merge results
# all_ocr_data = []

# configs = [
#     '--oem 3 --psm 6',   # Uniform block of text
#     '--oem 3 --psm 4',   # Single column of text
#     '--oem 3 --psm 11',  # Sparse text
# ]

# images_to_process = [
#     ("processed", processed),
#     ("enhanced", enhanced),
#     ("thresh1", thresh1),
# ]

# print("\nRunning OCR with multiple configurations...")

# for img_name, img in images_to_process:
#     for config_idx, config in enumerate(configs):
#         print(f"  Processing {img_name} with config {config_idx+1}...")
        
#         try:
#             data = pytesseract.image_to_data(
#                 img,
#                 output_type=pytesseract.Output.DICT,
#                 config=config
#             )
            
#             for i in range(len(data["text"])):
#                 text = data["text"][i].strip()
#                 conf = int(data["conf"][i])
                
#                 if conf > 0 and text:
#                     entry = {
#                         "text": text,
#                         "confidence": conf,
#                         "x": data["left"][i],
#                         "y": data["top"][i],
#                         "width": data["width"][i],
#                         "height": data["height"][i],
#                         "source": f"{img_name}_config{config_idx+1}"
#                     }
#                     all_ocr_data.append(entry)
#         except Exception as e:
#             print(f"    Error: {e}")
#             continue

# print(f"\nTotal OCR entries collected: {len(all_ocr_data)}")

# # Deduplicate OCR results (same text at similar positions)
# def deduplicate_ocr(ocr_data, position_threshold=10):
#     """Remove duplicate OCR entries that are at similar positions"""
#     if not ocr_data:
#         return []
    
#     # Sort by confidence (descending) so we keep higher confidence entries
#     sorted_data = sorted(ocr_data, key=lambda x: x["confidence"], reverse=True)
    
#     unique_entries = []
    
#     for entry in sorted_data:
#         is_duplicate = False
        
#         for existing in unique_entries:
#             # Check if same text at similar position
#             same_text = entry["text"].lower() == existing["text"].lower()
#             similar_position = (
#                 abs(entry["x"] - existing["x"]) < position_threshold and
#                 abs(entry["y"] - existing["y"]) < position_threshold
#             )
            
#             if same_text and similar_position:
#                 is_duplicate = True
#                 # Update confidence to max
#                 existing["confidence"] = max(existing["confidence"], entry["confidence"])
#                 break
        
#         if not is_duplicate:
#             unique_entries.append(entry)
    
#     return unique_entries

# print("Deduplicating OCR results...")
# ocr_results = deduplicate_ocr(all_ocr_data)
# print(f"After deduplication: {len(ocr_results)} unique entries")

# # Filter by confidence
# MIN_CONFIDENCE = 20  # Lower threshold to catch more text
# ocr_results = [e for e in ocr_results if e["confidence"] >= MIN_CONFIDENCE]
# print(f"After confidence filtering (>{MIN_CONFIDENCE}): {len(ocr_results)} entries")

# # Sort by Y position then X position for better readability
# ocr_results = sorted(ocr_results, key=lambda x: (x["y"], x["x"]))

# # Draw bounding boxes on original image
# for entry in ocr_results:
#     x, y, w, h = entry["x"], entry["y"], entry["width"], entry["height"]
#     conf = entry["confidence"]
    
#     # Color code by confidence
#     if conf > 80:
#         color = (0, 255, 0)  # Green - high confidence
#     elif conf > 60:
#         color = (0, 255, 255)  # Yellow - medium confidence
#     else:
#         color = (0, 165, 255)  # Orange - low confidence
    
#     cv2.rectangle(orig, (x, y), (x + w, y + h), color, 2)
    
#     # Add text label
#     label = f"{entry['text'][:10]} ({conf})"
#     cv2.putText(orig, label, (x, y-5), 
#                cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

# # Save visualizations
# cv2.imwrite("output_with_boxes.jpg", orig)
# print("\nSaved visualization: output_with_boxes.jpg")

# # Save detailed JSON
# with open("ocr_results.json", "w", encoding="utf-8") as f:
#     json.dump(ocr_results, f, indent=2, ensure_ascii=False)

# # Save bounding_boxes.txt for preprocessing
# with open("bounding_boxes.txt", "w", encoding="utf-8") as f:
#     f.write("text,x,y,width,height,confidence\n")
#     for entry in ocr_results:
#         # Escape commas in text
#         text = entry['text'].replace(',', ';')
#         f.write(f"{text},{entry['x']},{entry['y']},{entry['width']},{entry['height']},{entry['confidence']}\n")

# print("Saved: bounding_boxes.txt, ocr_results.json")

# # Statistics
# print("\n=== OCR Statistics ===")
# print(f"Total entries: {len(ocr_results)}")
# print(f"High confidence (>80): {sum(1 for e in ocr_results if e['confidence'] > 80)}")
# print(f"Medium confidence (60-80): {sum(1 for e in ocr_results if 60 <= e['confidence'] <= 80)}")
# print(f"Low confidence (20-60): {sum(1 for e in ocr_results if e['confidence'] < 60)}")

# # Detect if we found key invoice elements
# key_terms = ["invoice", "description", "qty", "price", "total", "item"]
# found_terms = []
# for term in key_terms:
#     if any(term.lower() in e["text"].lower() for e in ocr_results):
#         found_terms.append(term)

# print(f"\nKey terms detected: {', '.join(found_terms) if found_terms else 'None'}")

# # Group by rows for preview
# print("\n=== Text by Rows (preview) ===")
# current_y = None
# row_texts = []
# Y_THRESHOLD = 15

# for entry in ocr_results[:30]:  # Show first 30 entries
#     if current_y is None or abs(entry["y"] - current_y) > Y_THRESHOLD:
#         if row_texts:
#             print(" | ".join(row_texts))
#         row_texts = [entry["text"]]
#         current_y = entry["y"]
#     else:
#         row_texts.append(entry["text"])

# if row_texts:
#     print(" | ".join(row_texts))

# print("\n✓ OCR extraction complete!")
























"""
OCR Extractor - Enhanced Tesseract OCR with preprocessing
"""
import cv2
import pytesseract
import json
import numpy as np
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import *

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


class OCRExtractor:
    """Enhanced OCR extraction for invoices with colored backgrounds"""
    
    def __init__(self):
        print("📷 Initializing OCR Extractor...")
    
    def preprocess_image(self, image):
        """Multi-method preprocessing for colored text and tables"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # Enhanced contrast
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
        enhanced_gray = clahe.apply(gray)
        
        # Extract colored regions (green/yellow highlights)
        lower_green = np.array([35, 40, 40])
        upper_green = np.array([85, 255, 255])
        green_mask = cv2.inRange(hsv, lower_green, upper_green)
        
        lower_yellow = np.array([20, 40, 40])
        upper_yellow = np.array([35, 255, 255])
        yellow_mask = cv2.inRange(hsv, lower_yellow, upper_yellow)
        
        color_mask = cv2.bitwise_or(green_mask, yellow_mask)
        colored_regions = cv2.bitwise_not(color_mask)
        
        # Adaptive thresholding
        thresh1 = cv2.adaptiveThreshold(
            enhanced_gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 15, 8
        )
        
        # Otsu's thresholding
        _, thresh2 = cv2.threshold(
            enhanced_gray, 0, 255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        
        # Combine methods
        combined = cv2.bitwise_and(thresh1, thresh2)
        combined = cv2.bitwise_or(combined, colored_regions)
        
        # Clean noise
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
        
        return cleaned, enhanced_gray, thresh1
    
    def deduplicate_ocr(self, ocr_data, position_threshold=10):
        """Remove duplicate OCR entries at similar positions"""
        if not ocr_data:
            return []
        
        sorted_data = sorted(ocr_data, key=lambda x: x["confidence"], reverse=True)
        unique_entries = []
        
        for entry in sorted_data:
            is_duplicate = False
            
            for existing in unique_entries:
                same_text = entry["text"].lower() == existing["text"].lower()
                similar_position = (
                    abs(entry["x"] - existing["x"]) < position_threshold and
                    abs(entry["y"] - existing["y"]) < position_threshold
                )
                
                if same_text and similar_position:
                    is_duplicate = True
                    existing["confidence"] = max(existing["confidence"], entry["confidence"])
                    break
            
            if not is_duplicate:
                unique_entries.append(entry)
        
        return unique_entries
    
    def extract(self, image_path):
        """
        Extract OCR data from image
        Returns: dict with OCR results and saves intermediate files
        """
        print(f"  📄 Loading image: {image_path}")
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        orig = image.copy()
        height, width = image.shape[:2]
        print(f"  📐 Image size: {width}x{height}")
        
        # Preprocess
        print("  🔄 Preprocessing image...")
        processed, enhanced, thresh1 = self.preprocess_image(image)
        
        # Save debug images
        cv2.imwrite(str(DEBUG_DIR / "01_enhanced.jpg"), enhanced)
        cv2.imwrite(str(DEBUG_DIR / "02_processed.jpg"), processed)
        
        # Run OCR with multiple configurations
        print("  🔍 Running OCR (multiple passes)...")
        all_ocr_data = []
        
        configs = [
            '--oem 3 --psm 6',
            '--oem 3 --psm 4',
            '--oem 3 --psm 11',
        ]
        
        images_to_process = [
            ("processed", processed),
            ("enhanced", enhanced),
            ("thresh1", thresh1),
        ]
        
        for img_name, img in images_to_process:
            for config_idx, config in enumerate(configs):
                try:
                    data = pytesseract.image_to_data(
                        img,
                        output_type=pytesseract.Output.DICT,
                        config=config
                    )
                    
                    for i in range(len(data["text"])):
                        text = data["text"][i].strip()
                        conf = int(data["conf"][i])
                        
                        if conf > 0 and text:
                            entry = {
                                "text": text,
                                "confidence": conf,
                                "x": data["left"][i],
                                "y": data["top"][i],
                                "width": data["width"][i],
                                "height": data["height"][i],
                                "source": f"{img_name}_config{config_idx+1}"
                            }
                            all_ocr_data.append(entry)
                except Exception as e:
                    print(f"    ⚠️  Error in {img_name} config{config_idx+1}: {e}")
        
        print(f"  ✓ Collected {len(all_ocr_data)} OCR entries")
        
        # Deduplicate
        print("  🔄 Deduplicating results...")
        ocr_results = self.deduplicate_ocr(all_ocr_data)
        print(f"  ✓ {len(ocr_results)} unique entries")
        
        # Filter by confidence
        ocr_results = [e for e in ocr_results if e["confidence"] >= MIN_CONFIDENCE]
        print(f"  ✓ {len(ocr_results)} entries after confidence filter")
        
        # Sort by position
        ocr_results = sorted(ocr_results, key=lambda x: (x["y"], x["x"]))
        
        # Draw bounding boxes
        for entry in ocr_results:
            x, y, w, h = entry["x"], entry["y"], entry["width"], entry["height"]
            conf = entry["confidence"]
            
            if conf > 80:
                color = (0, 255, 0)
            elif conf > 60:
                color = (0, 255, 255)
            else:
                color = (0, 165, 255)
            
            cv2.rectangle(orig, (x, y), (x + w, y + h), color, 2)
        
        cv2.imwrite(str(DEBUG_DIR / "03_ocr_boxes.jpg"), orig)
        
        # Save results
        with open(INTERMEDIATE_DIR / "ocr_results.json", "w", encoding="utf-8") as f:
            json.dump(ocr_results, f, indent=2, ensure_ascii=False)
        
        # Save bounding boxes text
        with open(INTERMEDIATE_DIR / "bounding_boxes.txt", "w", encoding="utf-8") as f:
            f.write("text,x,y,width,height,confidence\n")
            for entry in ocr_results:
                text = entry['text'].replace(',', ';')
                f.write(f"{text},{entry['x']},{entry['y']},{entry['width']},{entry['height']},{entry['confidence']}\n")
        
        print(f"  ✓ OCR extraction complete!")
        
        return {
            "ocr_results": ocr_results,
            "total_entries": len(ocr_results),
            "high_confidence": sum(1 for e in ocr_results if e['confidence'] > 80),
            "files": {
                "json": str(INTERMEDIATE_DIR / "ocr_results.json"),
                "txt": str(INTERMEDIATE_DIR / "bounding_boxes.txt"),
                "visualization": str(DEBUG_DIR / "03_ocr_boxes.jpg")
            }
        }