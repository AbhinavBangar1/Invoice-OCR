"""
Donut Extractor - Document understanding model for receipts
"""
from PIL import Image
import re
import json
from transformers import DonutProcessor, VisionEncoderDecoderModel
import torch
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))
from config import *


class DonutExtractor:
    """Donut model for structured document parsing"""
    
    def __init__(self):
        print("Initializing Donut Model")
        
        self.device = DEVICE if torch.cuda.is_available() else "cpu"
        print(f"  Using device: {self.device}")
        
        self.processor = DonutProcessor.from_pretrained(
            DONUT_MODEL,
            cache_dir=str(MODELS_CACHE_DIR)
        )
        self.model = VisionEncoderDecoderModel.from_pretrained(
            DONUT_MODEL,
            cache_dir=str(MODELS_CACHE_DIR)
        )
        self.model.to(self.device)
        
        print(" Donut model loaded!")
    
    def extract(self, image_path):
        """
        Extract structured data using Donut
        Returns: dict with extracted data
        """
        print(f"  Processing with Donut: {image_path}")
        
        # Load image
        img = Image.open(image_path).convert('RGB')
        
        # Preprocess
        processed_image = self.processor(img, return_tensors="pt").pixel_values
        
        # Prepare decoder input
        task_prompt = "<s_cord-v2>"
        decoder_input_ids = self.processor.tokenizer(
            task_prompt,
            add_special_tokens=False,
            return_tensors="pt"
        ).input_ids
        
        # Generate
        print(" Generating predictions")
        outputs = self.model.generate(
            processed_image.to(self.device),
            decoder_input_ids=decoder_input_ids.to(self.device),
            max_length=self.model.decoder.config.max_position_embeddings,
            pad_token_id=self.processor.tokenizer.pad_token_id,
            eos_token_id=self.processor.tokenizer.eos_token_id,
            use_cache=True,
            bad_words_ids=[[self.processor.tokenizer.unk_token_id]],
            return_dict_in_generate=True,
        )
        
        # Decode
        sequence = self.processor.batch_decode(outputs.sequences)[0]
        sequence = sequence.replace(self.processor.tokenizer.eos_token, "")
        sequence = sequence.replace(self.processor.tokenizer.pad_token, "")
        sequence = re.sub(r"<.*?>", "", sequence, count=1).strip()
        
        # Parse to JSON
        structured_output = self.processor.token2json(sequence)
        
        # Save output
        with open(INTERMEDIATE_DIR / "donut_output.json", "w", encoding="utf-8") as f:
            json.dump(structured_output, f, indent=2, ensure_ascii=False)
        
        print("Donut extraction complete!")
        
        return {
            "donut_result": structured_output,
            "file": str(INTERMEDIATE_DIR / "donut_output.json")
        }