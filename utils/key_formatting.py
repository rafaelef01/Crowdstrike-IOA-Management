def format_raw_ioa_rules(data:list, key_name_index:dict, rule_keys=None, rulegroup_keys=None) -> dict:
    """
    Flatten rule groups into a list of rules, merging group info into each rule.
    Args:
        data:        list of rule group dicts, each containing a "rules" list
        rule_keys:   optional list of keys to keep on each rule (keeps all if None)
        group_keys:  optional list of keys to keep from each group (keeps all if None)

    Returns:
        Flat list of dicts, one per rule, with group fields merged in
    """
    result = {}
    for rulegroup in data:
        rulegroup_info = {k: v for k, v in rulegroup.items() if k != "rules"}  # collects all non "rules" keys for rulegroup
        if rulegroup_keys:
            rulegroup_info = {k: v for k, v in rulegroup_info.items() if k in rulegroup_keys}  # collects all rulegroup keys specified in [cropped]

        rulegroup_info = {f"rulegroup_{k}": v for k, v in rulegroup_info.items()}

        for rule in rulegroup.get("rules", []):
            filtered_rule = (
                {k: (format_field_values(v) if k == 'field_values' else v)
                 for k, v in rule.items() if k in rule_keys}  #collects all keys specified in 'rule_keys', take all if no keys specified
                if rule_keys else dict(rule)
            )
            filtered_rule = {f"rule_{k}": v for k, v in filtered_rule.items()}

            merged = {**rulegroup_info, **filtered_rule}

            # Remap keys using key_name_index if provided
            if key_name_index:
                remapped = {}
                for desired_key, api_key in key_name_index.get("rulegroup_keys", {}).items():
                    if f"rulegroup_{api_key}" in merged:
                        remapped[desired_key] = merged[f"rulegroup_{api_key}"]
                for desired_key, api_key in key_name_index.get("rule_keys", {}).items():
                    if f"rule_{api_key}" in merged:
                        remapped[desired_key] = merged[f"rule_{api_key}"]
                merged = remapped

            instance_id_key = next((k for k, v in key_name_index["rule_keys"].items() if v == 'instance_id'), None)

            # result.append(merged)

            if instance_id_key in merged:
                result[merged[instance_id_key]] = merged

    return result


def format_keys_for_yaml(template: dict, data: dict, instance_id_key: str, rulegroup_id_key: str) -> dict:
    """
    Formats a list of data dicts into a YAML template structure.
    Each row in data is mapped onto the template dict.
    Template keys not present in the data are set to None.
    Args:
        template:   YAML template dict defining the desired output structure
        data:       list of dicts from format_raw_ioa_rules (already remapped)

    Returns:
        list of dicts mirroring the template structure, ready to be serialized into YAML
    """
    def fill(template, row):
        result = {}
        for key in template:
            if isinstance(template[key], dict):
                result[key] = fill(template[key], row)
            else:
                if key == 'ioa_url':
                    result[key] = f"https://falcon.crowdstrike.com/configuration/custom-ioa-groups/{row.get(rulegroup_id_key)}/rules/{row.get(instance_id_key)}"  # TRANSCRIPTION: inferred ending after /rules/{row
                else:
                    result[key] = row.get(key)
        return result

    # return [fill(template, row) for row in data]     #Returns straightforward list
    return {
        row[instance_id_key]: fill(template, row)      #Returns indexed dictionary
        for id, row in data.items()
        if instance_id_key in row
    }


def format_field_values(field_values):

    final_fields = {}

    for field_value in field_values:
        values = field_value.get('values', 'no values key found')

        if field_value['type'] == 'set':
            name = field_value['name']
            full_value_list = []
            for value in values:
                full_value_list.append(value['value'])
            full_value_string = ",".join(full_value_list)

            final_fields.update({f"{name}": full_value_string})

        elif len(values) == 1:
            name = field_value['name']
            label = values[0]['label']
            value = values[0]['value']

            final_fields.update({f"{name}-{label}": value})
            final_fields.update({f"{name}-exclude": None})

        else:
            for value in values:
                name = field_value['name']
                label = value['label']
                value = value['value']

                final_fields.update({f"{name}-{label}": value})

    return final_fields


def grab_input_keys(data:dict, input_keys:list, key_name_index:dict) -> dict:
    """
    Flattens nested dicts and extracts only the specified keys.

    Args:
        data: Nested dict with top-level IDs (e.g. {"101": {...}, "102": {...}})
        keys: List of keys to extract (from any nesting level)

    Returns:
        Dict with same top-level IDs, but flattened and filtered to specified keys
    """
    def flatten(d: dict, target_keys: set, key_name_index:dict) -> dict:
        result = {}
        for k, v in d.items():
            if isinstance(v, dict):
                # Recurse into nested dicts, merging results up
                nested = flatten(v, target_keys, key_name_index)
                result.update(nested)
                # Also keep the key itself if it's in target_keys
                if k in target_keys:
                    result[k] = v
            else:
                if k in target_keys:
                    result[k] = v


        # # Remap keys using key_name_index if provided
        # if key_name_index:
        #     remapped = {}
        #     for desired_key, universal_key in key_name_index.get("input_keys", {}).items():
        #         if universal_key in result:
        #             remapped[desired_key] = result[universal_key]

        return result
        # return remapped

    target_keys = set(input_keys)
    return {top_id: flatten(inner, target_keys, key_name_index) for top_id, inner in data.items()}


def merge_dicts(flat_dict, nested_dict, input_keys=None):
    """
    For each top-level ID, finds matching keys anywhere in the nested dict
    and updates them with values from the flat dict.
    Args:
        flat_dict: Dictionary with flat structure {id: {universal_key: value}}
        nested_dict: Dictionary with nested structure to be updated
        input_keys: Optional dict mapping {current_key: universal_key}
    """
    def resolve_key(key):
        """Map a current key to its universal key name, if index provided."""
        if input_keys and key in input_keys:
            return input_keys[key]
            # return next((k for k, v in input_keys.items() if v == key), None)
        return key

    def find_and_update(nested, updates):
        """Recursively find keys in nested structure and update their values."""
        if isinstance(nested, dict):
            for key in nested:
                universal_key = resolve_key(key)
                if universal_key in updates:
                    nested[key] = updates[universal_key]    # I need to find the nested key in the
                else:
                    find_and_update(nested[key], updates)
        elif isinstance(nested, list):
            for item in nested:
                find_and_update(item, updates)

    result = nested_dict.copy()

    for top_id, flat_values in flat_dict.items():
        if top_id in result:
            find_and_update(result[top_id], flat_values)

    return result
