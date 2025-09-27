import os
from collections import Counter
import numpy as np
from PIL import Image, ImageStat

# --- PRE-REQUISITES ---
# This script requires additional libraries. Please install them:
# pip install numpy pillow
#
# NOTE: Language detection from an image requires an OCR step. For simplicity,
# this script uses a FILENAME HEURISTIC for multi-language detection.
# A more advanced version would call an OCR API first.

# --- CONFIGURATION ---
TEST_IMAGE_DIR = 'test_images'

# --- ANALYSIS THRESHOLDS (These can be tuned) ---
BRIGHTNESS_THRESHOLD = 90   # Pixels on average. Lower is darker.
CONTRAST_THRESHOLD = 35     # Std deviation of pixels. Lower is less contrast.
ASPECT_RATIO_WIDE = 2.0     # Threshold for wide, panoramic-like labels (e.g., bottles)
ASPECT_RATIO_TALL = 0.5     # Threshold for tall, thin labels

# This category cannot be detected from the image alone, as it depends on the DB state.
# We will manually flag files intended to test this specific feature.
MANUALLY_FLAGGED_FOR_NOVELTY_TEST = [
    'image_13.jpg',
    'image_14.jpg',
    'image_23.jpg',
    'image_24.jpg',
    'image_25.jpg',
]

def analyze_image_properties(filepath):
    """Analyzes an image file and returns a dictionary of its properties."""
    try:
        with Image.open(filepath) as img:
            # Basic properties
            width, height = img.size
            aspect_ratio = width / height if height > 0 else 0

            # Convert to grayscale for brightness/contrast analysis
            gray_img = img.convert('L')
            stats = ImageStat.Stat(gray_img)
            
            return {
                "brightness": stats.mean[0],
                "contrast": stats.stddev[0],
                "aspect_ratio": aspect_ratio,
            }
    except Exception as e:
        print(f"Warning: Could not analyze image {os.path.basename(filepath)}. Error: {e}")
        return None

def categorize_image(filename, properties):
    """Categorizes an image based on its properties using predefined thresholds."""
    
    # Priority 1: Check for manual flags
    if filename in MANUALLY_FLAGGED_FOR_NOVELTY_TEST:
        return "Novel Ingredients Test"

    # Heuristic for multi-language: check for common language codes in filename
    # A real implementation would use OCR + langdetect.
    lang_hints = ['_fr', '_es', '_de', '_bg']
    if any(hint in filename for hint in lang_hints):
        return "Multi-Language Label"

    # Priority 2: Check for challenging visual conditions
    if properties['brightness'] < BRIGHTNESS_THRESHOLD and properties['contrast'] < CONTRAST_THRESHOLD:
        return "Poor Lighting & Low Contrast"
    if properties['brightness'] < BRIGHTNESS_THRESHOLD:
        return "Poor Lighting / Shadows"
    if properties['contrast'] < CONTRAST_THRESHOLD:
         return "Low Contrast / Faded" # A new, more specific category

    # Priority 3: Check for challenging shapes (heuristic)
    if properties['aspect_ratio'] > ASPECT_RATIO_WIDE or properties['aspect_ratio'] < ASPECT_RATIO_TALL:
        return "Irregular Shape (Curved Surface Heuristic)"

    # Default category if no other conditions are met
    return "Baseline (High Quality)"

def generate_summary_table():
    """Analyzes all images in the test directory and generates the summary table."""
    
    category_purposes = {
        'Baseline (High Quality)': "To establish a performance baseline with clear, well-lit, and flatly-laid labels.",
        'Poor Lighting / Shadows': "To test the OCR's robustness against common real-world visual noise like shadows and underexposure.",
        'Poor Lighting & Low Contrast': "To test the system against severely degraded images with both low light and poor contrast.",
        'Low Contrast / Faded': "To evaluate performance on labels that are faded or have low-contrast text.",
        'Irregular Shape (Curved Surface Heuristic)': "To evaluate the system's ability to handle text distortion on non-flat packaging like bottles and jars.",
        'Multi-Language Label': "To assess the framework's capability to extract and correctly process ingredients from multilingual labels.",
        'Novel Ingredients Test': "To specifically trigger and validate the performance of the dynamic, live-learning research module."
    }

    image_files = [f for f in os.listdir(TEST_IMAGE_DIR) if f.lower().endswith(('png', 'jpg', 'jpeg', 'webp'))]
    if not image_files:
        print(f"Error: No images found in '{TEST_IMAGE_DIR}'.")
        return

    all_categories = []
    for filename in image_files:
        filepath = os.path.join(TEST_IMAGE_DIR, filename)
        properties = analyze_image_properties(filepath)
        if properties:
            category = categorize_image(filename, properties)
            all_categories.append(category)

    category_counts = Counter(all_categories)
    
    # --- Generate Markdown Table ---
    print("\n" + "="*80)
    print("                Table 5.1: Composition of the Test Dataset (Programmatically Generated)")
    print("="*80 + "\n")

    print("| Category                                   | Number of Images | Purpose in Evaluation                                                                        |")
    print("| ------------------------------------------ | ---------------- | -------------------------------------------------------------------------------------------- |")

    for category, count in sorted(category_counts.items()):
        purpose = category_purposes.get(category, "N/A")
        print(f"| {category:<42} | {count:^16} | {purpose:<76} |")
        
    total_images = len(image_files)
    print("| ------------------------------------------ | ---------------- | -------------------------------------------------------------------------------------------- |")
    print(f"| **Total**                                  | **{total_images:^16}** | **Comprehensive test suite covering a diverse range of real-world scenarios.**         |")
    
   


if __name__ == "__main__":
    generate_summary_table()