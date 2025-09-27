from dotenv import load_dotenv
import os
load_dotenv()
import json
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
import openai
import threading
from google.cloud import vision
import logging

app = Flask(__name__)
CORS(app)
db_lock = threading.Lock()
DB_FILE = 'database.json'

# (Initialization of clients remains the same)
try:
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google-credentials.json'
    vision_client = vision.ImageAnnotatorClient()
except Exception as e:
    vision_client = None
    logging.error(f"Failed to initialize Google Vision Client: {e}")
try:
    llm_client = openai.OpenAI()
except Exception as e:
    llm_client = None
    logging.error(f"Failed to initialize OpenAI Client: {e}")

# (load_database and update_database remain the same)
def load_database():
    with db_lock:
        try:
            if not os.path.exists(DB_FILE) or os.path.getsize(DB_FILE) == 0:
                return {}, {}
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                ingredient_db = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}, {}
    alias_map = {}
    for key, data in ingredient_db.items():
        std_key = data['name'].split('(')[0].strip().lower()
        alias_map[key.lower()] = key
        alias_map[std_key] = key
        for alias in data.get('aliases', []):
            alias_map[alias.strip().lower()] = key
    return ingredient_db, alias_map

def update_database(updated_entries_dict):
    with db_lock:
        db = {}
        try:
            if os.path.exists(DB_FILE) and os.path.getsize(DB_FILE) > 0:
                 with open(DB_FILE, 'r', encoding='utf-8') as f:
                    db = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            pass 
        db.update(updated_entries_dict)
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(db, f, indent=4, ensure_ascii=False)
        logging.info(f"Database updated with: {list(updated_entries_dict.keys())}")


# (call_ocr_service and extract_and_translate_with_llm remain the same)
def call_ocr_service(image_bytes):
    if not vision_client: return "", 0.0
    try:
        image = vision.Image(content=image_bytes)
        response = vision_client.text_detection(image=image)
        return (texts[0].description.replace('\n', ' '), 99.0) if (texts := response.text_annotations) else ("", 0.0)
    except Exception as e:
        logging.error(f"OCR Error: {e}")
        return "", 0.0

def extract_and_translate_with_llm(text):
    if not llm_client: return []
    try:
        prompt = f'Extract all ingredients. Respond with a JSON array of objects, each with "original_name" and "english_name". Text: "{text}"'
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo-preview", response_format={"type": "json_object"},
            messages=[{"role": "system", "content": "You are a food science expert. Your output is always a valid JSON object containing an array under an 'ingredients' key."},
                      {"role": "user", "content": prompt}]
        )
        return json.loads(response.choices[0].message.content).get('ingredients', [])
    except Exception as e:
        logging.error(f"LLM Extraction Error: {e}")
        return []

def research_new_ingredient_with_llm(ingredient_name):
    # (This function remains the same)
    if not llm_client: return None
    try:
        prompt = f'Analyze the food ingredient: "{ingredient_name}". Respond with a valid JSON object with keys: "name", "description", "risk" (1-3), "benefits", "disadvantages", "aliases".'
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo-preview", response_format={"type": "json_object"},
            messages=[{"role": "system", "content": "You are a food scientist providing data in a strict JSON format."},
                      {"role": "user", "content": prompt}]
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        logging.error(f"LLM Research Error for '{ingredient_name}': {e}")
        return None

# ### NEW FUNCTION: The Canonicalization Step ###
def get_canonical_name_with_llm(ingredient_name):
    """Uses a fast LLM call to find the standard English name for an ingredient."""
    if not llm_client: return ingredient_name
    try:
        prompt = f'What is the standard, common English name for the food ingredient "{ingredient_name}"? Respond with ONLY the standard name and nothing else. For example, for "huile-de-palme", respond "Palm Oil". For "E300", respond "Ascorbic Acid".'
        response = llm_client.chat.completions.create(
            model="gpt-3.5-turbo", # Use a faster, cheaper model for this simple task
            messages=[{"role": "user", "content": prompt}]
        )
        canonical_name = response.choices[0].message.content.strip().title()
        return canonical_name
    except Exception as e:
        logging.error(f"LLM Canonicalization Error for '{ingredient_name}': {e}")
        return ingredient_name # Fallback to original name on error

# ### NEW FUNCTION: Product-level Analysis ###
def analyze_product_properties_with_llm(text):
    """Analyzes the full OCR text for product-level properties like dietary type and sugar content."""
    if not llm_client: return {"dietary_type": "Uncertain", "sugar_summary": "Not analyzed"}
    try:
        prompt = f"""
        Analyze the text from a food label. Determine two things:
        1.  Dietary Classification: Is it vegetarian or non-vegetarian? Look for animal ingredients (gelatin, carmine, etc.) or veg/non-veg symbols.
        2.  Sugar Content Summary: Analyze for all forms of sugar (sugar, corn syrup, fructose, etc.) and give a one-sentence summary.

        Respond with a JSON object with keys: "dietary_type" (string: "Vegetarian", "Non-Vegetarian", or "Uncertain") and "sugar_summary" (string, e.g., "Contains multiple added sugars.").

        Text: "{text}"
        """
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo-preview",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You are a food label analysis expert providing concise JSON output."},
                {"role": "user", "content": prompt}
            ]
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        logging.error(f"LLM Product Property Analysis Error: {e}")
        return {"dietary_type": "Uncertain", "sugar_summary": "Analysis failed"}


def _research_worker(item, results_list, db_updates, lock):
    original_term = item['english_name_cleaned']
    original_name_on_label = item['original_name']
    
    canonical_name_str = get_canonical_name_with_llm(original_term)
    canonical_key = canonical_name_str.lower().replace(' ', '-')
    logging.info(f"Term '{original_term}' canonicalized to '{canonical_name_str}'")

    new_data = research_new_ingredient_with_llm(canonical_name_str)
    
    if new_data:
        new_data.update({'name': original_name_on_label, 'is_new': True})
        
        if 'aliases' not in new_data: new_data['aliases'] = []
        if original_term not in [a.lower() for a in new_data['aliases']]:
            new_data['aliases'].append(original_term)
        
        with lock:
            results_list.append(new_data)
            db_updates[canonical_key] = {k: v for k, v in new_data.items() if k not in ['name', 'is_new']}
            db_updates[canonical_key]['name'] = canonical_name_str

@app.route('/analyze_image', methods=['POST'])
def analyze_image_endpoint():
    if 'file' not in request.files: return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    image_bytes = file.read()
    raw_text, _ = call_ocr_service(image_bytes)
    if not raw_text: return jsonify({"error": "OCR failed to detect any text."}), 400
    
    # ### MODIFIED LOGIC: Analyze product properties first ###
    product_properties = analyze_product_properties_with_llm(raw_text)

    ingredient_pairs = extract_and_translate_with_llm(raw_text)
    ingredient_db, alias_map = load_database()
    
    all_results = []
    db_updates = {}
    ingredients_to_research = []
    processed_keys = set()
    
    for pair in ingredient_pairs:
        original_name = pair.get("original_name")
        english_name_cleaned = re.sub(r'\(.*\)', '', pair.get("english_name", "")).strip().lower()
        if not english_name_cleaned or english_name_cleaned in processed_keys:
            continue
        
        processed_keys.add(english_name_cleaned)
        lookup_key = alias_map.get(english_name_cleaned)
        
        if lookup_key and lookup_key in ingredient_db:
            entry = ingredient_db[lookup_key].copy()
            entry['name'] = original_name
            all_results.append(entry)
        else:
            ingredients_to_research.append({"original_name": original_name, "english_name_cleaned": english_name_cleaned})

    if ingredients_to_research:
        newly_researched_results = []
        threads = []
        lock = threading.Lock()
        logging.info(f"Starting parallel research for {len(ingredients_to_research)} new terms.")
        
        for item in ingredients_to_research:
            thread = threading.Thread(target=_research_worker, args=(item, newly_researched_results, db_updates, lock))
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        all_results.extend(newly_researched_results)
        logging.info("All research threads completed.")

    if db_updates:
        update_database(db_updates)

    original_order_map = {p.get("original_name"): i for i, p in enumerate(ingredient_pairs)}
    all_results.sort(key=lambda x: original_order_map.get(x.get('name', ''), float('inf')))

    # ### MODIFIED LOGIC: Combine all metrics for response ###
    metrics = {
        "total_ingredients_found": len(processed_keys),
        "high_risk_count": sum(1 for r in all_results if r.get('risk') == 3),
        "medium_risk_count": sum(1 for r in all_results if r.get('risk') == 2),
        "low_risk_count": sum(1 for r in all_results if r.get('risk') == 1)
    }
    metrics.update(product_properties) # Add dietary and sugar info
    
    return jsonify({"ingredients": all_results, "metrics": metrics})

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    app.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)