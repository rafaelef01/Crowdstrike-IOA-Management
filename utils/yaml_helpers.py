import yaml
import os
import tempfile

# --- yaml_helper.py ---

def read_yaml(file_path):
    """
    Reads a YAML file and returns the data as a Python dictionary/list.
    """
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} not found.")
        return None

    with open(file_path, 'r') as file:
        try:
            # Use safe_load to avoid execution of arbitrary code [14]
            return yaml.safe_load(file)
        except yaml.YAMLError as e:
            print(f"Error reading YAML: {e}")
            return None

def write_yaml(file_path, file_name, data):
    """
    Writes data to a YAML file in a readable format [7].
    """
    try:
        with open(f'{file_path}/{file_name}.yml', "w") as file:
            # default_flow_style=False ensures block style format [7]
            yaml.dump(data, file, default_flow_style=False, sort_keys=False)
        print(f"Successfully wrote to {file_path}\\\\{file_name}.yml")
    except IOError as e:
        print(f"Error writing to file: {e}")

def overwrite_yaml(data: dict, filepath: str = None, filename: str = None) -> str:
    """
    Safely overwrite (or create) a YAML file using atomic write.
    Args:
        data:     Dictionary to serialize as YAML.
        filepath: Full path to the YAML file (e.g. "/etc/app/config.yml").
                  If omitted, the file is written in the current directory.
        filename: Basename for the file (e.g. "config" or "config.yml").
<<<<<<< HEAD
                  A ".yml" extension is added if no extension is present.
=======
                  A ".yaml" extension is added if no extension is present.
>>>>>>> [unreadable commit ID] (Adjust for DE)
                  Ignored when filepath is provided.

    Returns:
        The resolved path of the written file.

    Raises:
        ValueError: If data is not a dict, or both filepath and filename are omitted.
        OSError:    If the file cannot be written or replaced.
    """
    if not isinstance(data, dict):
        raise ValueError("data must be a dictionary.")

    # Resolve the target path
    if filepath and filename:
        # Both provided — use filepath's directory but filename's name
        file_dir = os.path.dirname(os.path.abspath(filepath))
        name = filename if os.path.splitext(filename)[1] else f"{filename}.yml"
        target = os.path.join(file_dir, name)
    elif filepath:
        target = os.path.abspath(filepath)
    elif filename:
        name = filename if os.path.splitext(filename)[1] else f"{filename}.yml"
        target = os.path.abspath(name)
    else:
        raise ValueError("Provide either filepath or filename.")

    dir_name = os.path.dirname(target)
    os.makedirs(dir_name, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as tmp_file:
            yaml.safe_dump(data, tmp_file, default_flow_style=False, sort_keys=False)
        os.replace(tmp_path, target)
        print(f"Safely Overwrote {target} from {filepath}")

        #Delete the old file if it was renamed
        if filepath and filename:
            old_path = os.path.abspath(filepath)
            if old_path != target:
                try:
                    os.remove(old_path)
                except OSError:
                    pass    #Likely need to add log here that captures this failure

    except Exception:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise

    return target


# --- Example Usage ---
if __name__ == "__main__":
    # Sample data
    config_data = {
        'app_name': 'MyApp',
        'version': 1.0,
        'features': ['login', 'dashboard'],
        'settings': {'theme': 'dark', 'notifications': True}
    }

    # Write to YAML
    write_yaml('config.yaml', config_data)

    # Read from YAML
    loaded_data = read_yaml('config.yaml')
    print("Loaded Data:", loaded_data)