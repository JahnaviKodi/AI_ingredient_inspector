import json
import os
import shutil
from collections import defaultdict

# --- CONFIGURATION ---
DB_FILE = 'database.json'
BACKUP_FILE = 'database_backup_before_cleanup.json'


def find_duplicate_groups(database):
    """
    Identifies groups of main keys that are duplicates of each other by checking
    if they share any common name or alias.
    """
    # This will map a name to the group ID it belongs to
    name_to_group_id = {}
    # This will map a group ID to a set of main keys in that group
    groups = defaultdict(set)
    next_group_id = 0

    for main_key, details in database.items():
        all_names = {main_key.strip().lower(), details.get('name', '').strip().lower()}
        for alias in details.get('aliases', []):
            all_names.add(alias.strip().lower())
        all_names.discard('')

        current_group_ids = set()
        for name in all_names:
            if name in name_to_group_id:
                current_group_ids.add(name_to_group_id[name])

        if not current_group_ids:
            # This is a new group
            group_id = next_group_id
            groups[group_id].add(main_key)
            for name in all_names:
                name_to_group_id[name] = group_id
            next_group_id += 1
        else:
            # Merge multiple found groups into one
            master_group_id = min(current_group_ids)
            groups[master_group_id].add(main_key)
            for name in all_names:
                name_to_group_id[name] = master_group_id

            for group_id in current_group_ids:
                if group_id != master_group_id:
                    for key in groups.pop(group_id, set()):
                        groups[master_group_id].add(key)
                        # Re-point all names from the old group to the new master group
                        item_details = database.get(key, {})
                        names_to_repoint = {key.strip().lower(), item_details.get('name', '').strip().lower()}
                        for alias in item_details.get('aliases', []): names_to_repoint.add(alias.strip().lower())
                        for name_to_repoint in names_to_repoint: name_to_group_id[name_to_repoint] = master_group_id

    # Filter out groups with only one item, as they are not duplicates
    return [list(g) for g in groups.values() if len(g) > 1]


def merge_entries(keys_to_merge, database):
    """
    Merges multiple database entries into a single, comprehensive entry.
    """
    # --- 1. Intelligently select the best master key ---
    keys_to_merge.sort(key=lambda k: (
        '-' in k or not k.replace(' ', '').isalpha(),  # Penalize keys with hyphens or non-alpha chars
        not database[k].get('description'),            # Penalize entries missing a description
        len(k)                                         # Prefer shorter keys as a tie-breaker
    ))
    master_key = keys_to_merge[0]

    # --- 2. Aggregate all data from the group ---
    all_descriptions = set()
    all_benefits = set()
    all_disadvantages = set()
    all_aliases = set()
    max_risk = 1

    for key in keys_to_merge:
        entry = database.get(key, {})
        all_aliases.add(key.strip().lower())
        if entry.get('name'):
            all_aliases.add(entry['name'].strip().lower())
        for alias in entry.get('aliases', []):
            all_aliases.add(alias.strip().lower())
        if entry.get('description'):
            all_descriptions.add(entry['description'])
        for benefit in entry.get('benefits', []):
            all_benefits.add(benefit)
        for disadvantage in entry.get('disadvantages', []):
            all_disadvantages.add(disadvantage)
        if entry.get('risk', 1) > max_risk:
            max_risk = entry.get('risk', 1)

    # --- 3. Build the new master entry ---
    master_entry = database[master_key].copy() # Start with the best entry's data
    master_entry['description'] = max(all_descriptions, key=len) if all_descriptions else "No description available."
    master_entry['risk'] = max_risk
    master_entry['benefits'] = sorted(list(all_benefits))
    master_entry['disadvantages'] = sorted(list(all_disadvantages))
    
    # Clean up aliases
    all_aliases.discard(master_key.lower())
    if master_entry.get('name'):
        all_aliases.discard(master_entry['name'].lower())
    master_entry['aliases'] = sorted(list(all_aliases))
    
    return master_key, master_entry


def auto_cleanup_database():
    """Main function to find, automatically merge, and save a cleaned database."""
    try:
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            database = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        print(f"Error: Could not read or parse '{DB_FILE}'. Aborting.")
        return

    print("--- Starting Automated Database Cleanup ---")
    
    # --- Step 1: Find duplicates FIRST ---
    duplicate_groups = find_duplicate_groups(database)
    
    if not duplicate_groups:
        print("✅ No duplicate groups found to merge. Your database is already clean. No changes made.")
        print("--- Cleanup Finished ---")
        return

    # --- Step 2: If duplicates are found, THEN create the backup ---
    print(f"Found {len(duplicate_groups)} groups of duplicates to merge. Proceeding with cleanup...")
    if os.path.exists(BACKUP_FILE):
        os.remove(BACKUP_FILE)
    shutil.copy(DB_FILE, BACKUP_FILE)
    print(f"✅ Original database backed up to '{BACKUP_FILE}'")

    cleaned_database = database.copy()
    
    for group in duplicate_groups:
        print(f"\nProcessing group: {group}")
        master_key, merged_entry = merge_entries(group, cleaned_database)
        print(f"  -> Master key auto-selected: '{master_key}'")
        
        # Remove all old entries from this group
        for key_to_remove in group:
            if key_to_remove in cleaned_database:
                del cleaned_database[key_to_remove]
        
        # Add the new, merged entry
        cleaned_database[master_key] = merged_entry

    # --- Step 3: Save the cleaned database ---
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(cleaned_database, f, indent=4, ensure_ascii=False)

    print(f"\n✅ Successfully saved cleaned data to '{DB_FILE}'")
    print("--- Cleanup Finished ---")


if __name__ == "__main__":
    auto_cleanup_database()