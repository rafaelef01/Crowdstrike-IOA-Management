import yaml, json, os
import snowflake.connector
from utils import read_yaml

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization



def get_rsa_key_sf(rsa_path, rsa_password):
    with open(rsa_path, "rb") as key:
        p_key = serialization.load_pem_private_key(
            key.read(), password=rsa_password.encode(), backend=default_backend()
        )

    pkb = p_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    key.close()
    return pkb


def find_key_recursive(nested: dict, col: str):
    """Recursively search for a key anywhere in a nested dict, case-insensitively."""
    for k, v in nested.items():
        if k.lower() == col.lower():
            return v
        if isinstance(v, dict):
            result = find_key_recursive(v, col)
            if result is not None:
                return result
    return None


def extract_columns(data: dict, desired_cols: list) -> list:
    result = []
    for key, nested in data.items():
        filtered = {col: find_key_recursive(nested, col) for col in desired_cols}
        # Drop cols that were never found
        filtered = {k: v for k, v in filtered.items() if v is not None}
        result.append(filtered)
    return result


def main():

    desired_columns = [
        "instance_id",
        "rule_name",
        "author",
        "description",


        "dev_rule",
        "risk_score",
        "references",
        "mitre_tactic",
        "mitre_technique",
        "source",

        "enabled",
        "deleted",
        "ioa_url",
        "created_on",
        "modified_on",
        "modified_by",
        "instance_version",
        "rulegroup_name",
        "rulegroup_id",
        "operating_system",
        "action_label",
        "severity",
        "rule_type",

        "grandparentimagefilename-include",
        "grandparentimagefilename-exclude",
        "grandparentcommandline-include",
        "grandparentcommandline-exclude",
        "parentimagefilename-include",
        "parentimagefilename-exclude",
        "parentcommandline-include",
        "parentcommandline-exclude",
        "imagefilename-include",
        "imagefilename-exclude",
        "commandline-include",
        "commandline-exclude",
        "filepath-include",
        "filepath-exclude",
        "filetype",
        "domainname-include",
        "domainname-exclude",
        "remoteipaddress-include",
        "remoteipaddress-exclude",
        "remoteport-include",
        "remoteport-exclude",
        "connectiontype",

        "known_false_positives",
        "signal_candidate"
    ]


    file_path = f"{os.getcwd()}/master.yml"

    print("Reading master.yml...")
    content = read_yaml(file_path=file_path)
    assert isinstance(content, dict), "Master YAML must be a top-level dict"
    assert len(content) > 0, "Master YAML is empty – possible corruption"

    print("Read!")

    snowflake_formatted_data = extract_columns(data=content, desired_cols=desired_columns)

    # sf_conn set variables
    account = os.environ.get("sf_username_rsa")
    user = os.environ.get("sf_user")
    role = os.environ.get("sf_role")
    warehouse = os.environ.get("sf_warehouse")
    database = os.environ.get("sf_database")
    schema = os.environ.get("sf_schema")
    rsa_password = os.environ.get("sf_password_rsa")
    rsa_path = os.environ.get("sf_key_path_rsa")


    pkb = get_rsa_key_sf(rsa_path=rsa_path, rsa_password=rsa_password)


    conn = snowflake.connector.connect(
        account=account,
        user=user,
        private_key=pkb,
        role=role,
        warehouse=warehouse,
        database=database,
        schema=schema
    )

    json_path = f"{os.getcwd()}//master.ndjson"
    escaped_json_path = json_path.replace("\\", "\\\\")

    with open(json_path, "w") as f:
        for record in snowflake_formatted_data:
            f.write(json.dumps(record) + "\n")

    try:
        cur = conn.cursor()

        cur.execute(f"PUT 'file://{escaped_json_path}' @IOA_RULES_STAGE AUTO_COMPRESS=TRUE OVERWRITE=TRUE")

        conn.commit()

        conn.close()

        print("Successfully PUT master.ndjson")

    except:
        print("PUT Failed!")


if __name__ == "__main__":
    main()
