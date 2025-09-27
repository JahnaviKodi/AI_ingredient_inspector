import os
import requests
import time
import json
from collections import Counter

# --- CONFIGURATION ---
TEST_IMAGE_DIR = 'test_images'
API_ENDPOINT = 'http://127.0.0.1:5001/analyze_image'
CONSISTENCY_CHECK_COUNT = 3  # How many times to run challenging images

def run_evaluation():
    """
    Automates the evaluation process and prints summary metrics to the console.
    """
    if not os.path.exists(TEST_IMAGE_DIR):
        print(f"Error: Test image directory '{TEST_IMAGE_DIR}' not found.")
        return

    image_files = [f for f in os.listdir(TEST_IMAGE_DIR) if f.lower().endswith(('png', 'jpg', 'jpeg', 'webp'))]
    if not image_files:
        print(f"Error: No images found in '{TEST_IMAGE_DIR}'.")
        return

    print(f"Found {len(image_files)} images for evaluation.")

    all_results = []
    total_time = 0
    successful_runs = 0
    failed_runs = 0

    # --- PHASE 1: Main Evaluation Run ---
    print("\n--- Starting Main Evaluation Run ---")
    for filename in image_files:
        filepath = os.path.join(TEST_IMAGE_DIR, filename)
        print(f"Processing: {filename}...")
        
        start_time = time.time()
        try:
            with open(filepath, 'rb') as f:
                files = {'file': (filename, f)}
                response = requests.post(API_ENDPOINT, files=files, timeout=240) # 4 minute timeout
            
            end_time = time.time()
            duration = round(end_time - start_time, 2)

            # Store minimal data for internal calculations
            result_data = {
                "filename": filename,
                "response_time_seconds": duration,
                "status": "FAILED" # Default status
            }

            if response.status_code == 200:
                successful_runs += 1
                total_time += duration
                result_data["status"] = "SUCCESS"
            else:
                failed_runs += 1
            
            all_results.append(result_data)

        except requests.exceptions.RequestException as e:
            failed_runs += 1
            print(f"  -> FAILED with network error: {e}")
            all_results.append({ "filename": filename, "status": "FAILED" })

    # --- PHASE 2: Consistency Check ---
    print("\n--- Starting Consistency Check ---")
    successful_results = [r for r in all_results if r["status"] == "SUCCESS"]
    challenging_images = sorted(successful_results, key=lambda x: x["response_time_seconds"], reverse=True)[:3]
    
    consistency_summary = {}
    if challenging_images:
        print(f"Selected challenging images for consistency check: {[img['filename'] for img in challenging_images]}")
        for image_data in challenging_images:
            filename = image_data['filename']
            filepath = os.path.join(TEST_IMAGE_DIR, filename)
            run_outputs = []
            
            for i in range(CONSISTENCY_CHECK_COUNT):
                print(f"  -> Running '{filename}' (Run {i+1}/{CONSISTENCY_CHECK_COUNT})...")
                try:
                    with open(filepath, 'rb') as f:
                        files = {'file': (filename, f)}
                        response = requests.post(API_ENDPOINT, files=files, timeout=240)
                    if response.status_code == 200:
                        api_response = response.json()
                        signature = (
                            api_response.get("metrics", {}).get("total_ingredients_found", 0),
                            api_response.get("metrics", {}).get("dietary_type", "N/A"),
                        )
                        run_outputs.append(signature)
                except requests.exceptions.RequestException:
                    run_outputs.append("FAILED_RUN")

            if run_outputs:
                consistency_counts = Counter(run_outputs)
                _, count = consistency_counts.most_common(1)[0]
                is_consistent = (count == CONSISTENCY_CHECK_COUNT)
                consistency_summary[filename] = "Consistent" if is_consistent else "Inconsistent"
    else:
        print("Skipping consistency check as there were no successful runs.")

    # --- PHASE 3: Calculate and Print Final Metrics ---
    print("\n" + "="*30)
    print("      EVALUATION COMPLETE")
    print("="*30)
    
    total_runs = successful_runs + failed_runs
    success_rate = (successful_runs / total_runs) * 100 if total_runs > 0 else 0
    average_response_time = (total_time / successful_runs) if successful_runs > 0 else 0

    print(f"\n--- Key Performance Indicators ---")
    print(f"Total Images Tested:         {len(image_files)}")
    print(f"Successful Analyses:         {successful_runs}")
    print(f"Failed Analyses:             {failed_runs}")
    print(f"End-to-End Success Rate:     {round(success_rate, 2)}%")
    print(f"Average Response Time:       {round(average_response_time, 2)}s")

    if consistency_summary:
        print("\n--- Qualitative Consistency Check ---")
        for filename, result in consistency_summary.items():
            print(f"{filename:<30} -> {result}")
    
    print("\n" + "="*30)

if __name__ == "__main__":
    # Ensure your Flask server is running before you execute this script!
    print("Starting evaluation script...")
    print(f"Make sure your Flask server is running and accessible at {API_ENDPOINT}")
    input("Press Enter to continue...")
    run_evaluation()