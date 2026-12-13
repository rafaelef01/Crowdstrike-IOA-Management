import os
import yaml

def find_nested_value(data: dict, target_key: str):
    """
    Recursively searches a nested dictionary for the first occurrence of target_key.
    Args:
        data:       The dictionary to search.
        target_key: The key to locate.

    Returns:
        The value associated with target_key, or None if not found.
    """
    if not isinstance(data, dict):
        return None

    if target_key in data:
        return data[target_key]

    for value in data.values():
        if isinstance(value, dict):
            result = find_nested_value(value, target_key)
            if result is not None:
                return result

    return None

def collect_yaml_files(directory: str, id_key: str, master_dict: dict = None) -> dict:
    """
    Recursively searches a directory for YAML files and collects their data,
    keyed by a unique identifier field found anywhere within each YAML file.
    Args:
        directory:   Path to the directory to search.
        id_key:      The YAML field name to use as the unique key in master_dict.
                     Can be nested at any depth within the YAML structure.
        master_dict: Dictionary to store collected data (created on first call).

    Returns:
        master_dict with all YAML data, keyed by the value of id_key in each file.
    """
    if master_dict is None:
        master_dict = {}

    try:
        entries = os.scandir(directory)
    except PermissionError:
        print(f"Permission denied: {directory}")
        return master_dict

    with entries:
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                collect_yaml_files(entry.path, id_key, master_dict)

            elif entry.is_file() and entry.name.lower().endswith((".yaml", ".yml")):
                try:
                    with open(entry.path, "r", encoding="utf-8") as f:
                        data = yaml.safe_load(f)

                    if not isinstance(data, dict):
                        print(f"Skipping {entry.path}: content is not a YAML mapping.")
                        continue

                    unique_id = find_nested_value(data, id_key)

                    if unique_id is None:
                        print(f"Skipping {entry.path}: id_key '{id_key}' not found anywhere in file.")
                        continue

                    if unique_id in master_dict:
                        print(f"Warning: duplicate id '{unique_id}' in {entry.path}, overwriting.")

                    # master_dict[unique_id] = data
                    master_dict[unique_id] = {'file_path': entry.path, 'data': data}
                    #print(f"Loaded: {entry.path} → key='{unique_id}'")

                except yaml.YAMLError as e:
                    print(f"Failed to parse {entry.path}: {e}")
                except OSError as e:
                    print(f"Failed to read {entry.path}: {e}")

    return master_dict

if __name__ == "__main__":
    import json
    search_dir = "rules"   # Change to your target directory
    id_key    = "instance_id"  # Change to your unique identifier field

    result = collect_yaml_files(search_dir, id_key)

    print(f"\\nFound {len(result)} YAML file(s).")
    print(json.dumps(result, indent=2, default=str))
