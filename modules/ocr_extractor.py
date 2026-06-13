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
        print("Initializing OCR Extractor")
    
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
        print(f"  Loading image: {image_path}")
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        orig = image.copy()
        height, width = image.shape[:2]
        print(f"  Image size: {width}x{height}")
        
        # Preprocess
        print("  Preprocessing image")
        processed, enhanced, thresh1 = self.preprocess_image(image)
        
        # Save debug images
        cv2.imwrite(str(DEBUG_DIR / "01_enhanced.jpg"), enhanced)
        cv2.imwrite(str(DEBUG_DIR / "02_processed.jpg"), processed)
        
        # Run OCR with multiple configurations
        print("  Running OCR (multiple passes)")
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
                    print(f"    Error in {img_name} config{config_idx+1}: {e}")
        
        print(f"  Collected {len(all_ocr_data)} OCR entries")
        
        # Deduplicate
        print("  Deduplicating results")
        ocr_results = self.deduplicate_ocr(all_ocr_data)
        print(f"  {len(ocr_results)} unique entries")
        
        # Filter by confidence
        ocr_results = [e for e in ocr_results if e["confidence"] >= MIN_CONFIDENCE]
        print(f"  {len(ocr_results)} entries after confidence filter")
        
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
        
        print(f"OCR extraction complete!")
        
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