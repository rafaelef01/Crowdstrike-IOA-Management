from utils import CrowdStrikeClient, read_yaml, write_yaml, format_raw_ioa_rules, format_keys_for_yaml, format_keys_for_yaml, collect_yaml_files, grab_input_keys, merge_dicts, overwrite_yaml  # inferred import tail
import yaml
import os
import re

# EXISTING YAML DATA: DATA FROM LAST PULL
# current_yaml_data: HOW THE FOLDER LOOK CURRENTLY

config_path = os.environ.get("CONFIG_PATH")
collection_path = f"{config_path}/collection_config.yml"
yaml_path= f"{config_path}/yaml_template.yml"
repo_root = os.environ.get("REPO_ROOT")

# Establish Connection Config
with open(collection_path, 'r') as file:
    collection_config = yaml.safe_load(file)
    key_name_index = collection_config["key_name_index"]

#Rules Directory
search_dir = "rules"

#Backfill Temporary
# search_dir = "archive\\YAML_File_Final_Format_and_Join2"

instance_id_key = next((k for k, v in key_name_index['rule_keys'].items() if v == 'instance_id'), None)

#Grab YAML AS THEY ARE RIGHT NOW
# current_yaml_metadata: {'instance_id': {'filepath': 'string', 'data': {yaml_data}}
current_yaml_metadata = collect_yaml_files(search_dir, instance_id_key)
current_yaml_data = {k: v['data'] for k, v in current_yaml_metadata.items()}


# Establish YAML Template
with open(yaml_path, "r") as file:
    yaml_template = yaml.safe_load(file)

# Grab IOA raw data in accordance with the Collection Config
ioa_raw_data = None
with CrowdStrikeClient() as cs:
    ioa_raw_data = cs.get_all_ioa_data(filter="enabled:true")
    # data = cs.get_all_ioa_data(filter="name:*'0 - *'+created_on:>='2026-02-17T00:00:00.000000000Z'")


# Establish desired keys from the Collection Config
rulegroup_keys = [value for value in key_name_index['rulegroup_keys'].values()]
rule_keys = [value for value in key_name_index['rule_keys'].values()]

# Format the JSON raw response from the Crowdstrike API into a dictionary that has corresponding key names
# in accordance to the collection_config
formatted_rules = format_raw_ioa_rules(data=ioa_raw_data, rule_keys=rule_keys, rulegroup_keys=rulegroup_keys, key_name_index=key_name_index)  # inferred ending

input_keys = [value for value in key_name_index['input_keys'].values()]


# Establish required Key names from collection config
rulegroup_id_key = next((k for k, v in key_name_index['rulegroup_keys'].items() if v == 'id'), None)
instance_id_key = next((k for k, v in key_name_index['rule_keys'].items() if v == 'instance_id'), None)
modified_on_key = next((k for k, v in key_name_index['rule_keys'].items() if v == 'modified_on'), None)
platform_key = next((k for k, v in key_name_index['rulegroup_keys'].items() if v == 'platform'), None)
ruletype_key = next((k for k, v in key_name_index['rule_keys'].items() if v == 'ruletype_name'), None)
rule_name_key = next((k for k, v in key_name_index['rule_keys'].items() if v == 'name'), None)

rulegroup_yaml_keys = [k for k, v in key_name_index['rulegroup_keys'].items()]
rule_yaml_keys = [k for k, v in key_name_index['rule_keys'].items()]
all_config_keys = rulegroup_yaml_keys + rule_yaml_keys


# Format the specified keys to the YAML format in accordance with the Template
new_yaml_cs_data = format_keys_for_yaml(template=yaml_template, data=formatted_rules, instance_id_key=instance_id_key, rulegroup_id_key=rulegroup_id_key)  # inferred ending

user_input_database = grab_input_keys(data=current_yaml_data, input_keys=input_keys, key_name_index=key_name_index)

new_yaml_data = merge_dicts(flat_dict=user_input_database, nested_dict=new_yaml_cs_data, input_keys=key_name_index["input_keys"])


write_yaml(file_path=repo_root, file_name="master", data = new_yaml_data)


# Populate the all_rules folder
# for instance_id, rule in new_yaml_data.items():
#     rule_name=formatted_rules[instance_id][rule_name_key]
#     file_name = f'{re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9_]", "_", rule_name)).strip("_")}_id{instance_id}'      #create file_name
#     write_yaml(file_path=os.getcwd() + '\\all_rules\\', file_name=file_name, data=rule)


for instance_id, new_rule_yaml_dict in new_yaml_data.items():

    rule_exists = False

    #Load current corresponding YAML
    try:
        current_rule_yaml_dict = current_yaml_data[instance_id]
        rule_exists = True

        #Backfill Temporary
        # rule_name=formatted_rules[instance_id][rule_name_key]
        # # file_name = re.sub(r'_+', '_', re.sub(r'[^A-Za-z0-9_]', '_', rule_name)).strip('_')      #create file_name
        # file_name = f"{re.sub(r'_+', '_', re.sub(r'[^A-Za-z0-9_]', '_', rule_name)).strip('_')}_id{instance_id}"

        # file_path = os.getcwd() + f'\\rules\\{formatted_rules[instance_id][platform_key].lower().strip()}\\{formatted_rules[instance_id ... [cropped]

        # write_yaml(file_path=file_path, file_name=file_name, data=new_rule_yaml_dict)

    except:   #New Rule
        try:
            rule_name=formatted_rules[instance_id][rule_name_key]
            file_name = f"{re.sub(r'_+', '_', re.sub(r'[^A-Za-z0-9_]', '_', rule_name)).strip('_')}_id{instance_id}"      #create file_name

            file_path = repo_root + f"/rules/{formatted_rules[instance_id][platform_key].lower().strip()}/{formatted_rules[instance_id][ruletype_key].lower().strip()}"  # INFERRED: verify second folder before use

            write_yaml(file_path=file_path, file_name=file_name, data=new_rule_yaml_dict)
        except:
            print("WRITE FAILED")
            print(f"{formatted_rules[instance_id][rule_name_key]}")

    if rule_exists:

        if new_rule_yaml_dict == current_rule_yaml_dict:    #Rule Unchanged
            continue
            #print("Rule Unchanged!")

        else:   #Rule has changed (format or content)
            relative_filepath = current_yaml_metadata[instance_id]['file_path']
            full_filepath = repo_root + '/' + relative_filepath

            rule_name=formatted_rules[instance_id][rule_name_key]
            file_name = f"{re.sub(r'_+', '_', re.sub(r'[^A-Za-z0-9_]', '_', rule_name)).strip('_')}_id{instance_id}"      #create file_name

            overwrite_yaml(data=new_rule_yaml_dict, filepath=full_filepath, filename=file_name)

    else:
        continue



print("Finished!")
