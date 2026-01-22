"""
Configuration file for OCR Invoice Extractor
"""
from pathlib import Path

# Paths
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
PROJECT_ROOT = Path(__file__).parent
OUTPUT_DIR = PROJECT_ROOT / "output"
DEBUG_DIR = OUTPUT_DIR / "debug"
INTERMEDIATE_DIR = OUTPUT_DIR / "intermediate"
FINAL_DIR = OUTPUT_DIR / "final"
MODELS_CACHE_DIR = PROJECT_ROOT / "models_cache"

# Create directories
for dir_path in [OUTPUT_DIR, DEBUG_DIR, INTERMEDIATE_DIR, FINAL_DIR, MODELS_CACHE_DIR]:
    dir_path.mkdir(exist_ok=True, parents=True)

# Models
QWEN_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
DONUT_MODEL = "naver-clova-ix/donut-base-finetuned-cord-v2"

# OCR Settings
MIN_CONFIDENCE = 20
Y_THRESHOLD = 15
X_CLUSTER_THRESHOLD = 50

# Processing
DEVICE = "cpu"
USE_DONUT = True  # Set False to skip Donut (faster but less accurate for receipts)
USE_QWEN = True   # Set False to skip Qwen (faster but less accurate for invoices)