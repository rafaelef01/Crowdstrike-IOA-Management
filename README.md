# Crowdstrike-IOA-Management

## Overview
**Crowdstrike-IOA-Management** is a Python-based automation pipeline that synchronizes CrowdStrike IOA (Indicators of Attack) rules with a version-controlled repository and downstream user-input data.

The pipeline ensures:
- CrowdStrike remains the **source of truth**
- YAML rule definitions stay **consistent and version-controlled**
- All IOA rules are **automatically ingested into Snowflake** for analytics and detection workflows

---

## Architecture

### High-Level Flow

1. **CrowdStrike Platform**
   - IOA changes (Create / Modify / Delete) are made
   - Changes are logged for version tracking and auditability

2. **Crowdstrike-IOA-Management**
   - Pulls latest IOAs from CrowdStrike API
   - Validates YAML configurations against CrowdStrike
   - Updates local rule definitions
   - Ensures CrowdStrike is the **source of truth**
   - Auto-remediates mismatches

3. **Repository (Bitbucket)**
   - Stores YAML rule definitions
   - Tracks version history of IOA rules

4. **User Input (Detection Engineers / Hunters)**
   - Users define or update IOAs via CrowdStrike or repository inputs

5. **Snowflake**
   - Consolidated IOA rules are pushed into:
     ```
     IOA_RULES
     ```

---

## Workflow Breakdown

### `main.sh` Orchestration

The pipeline is orchestrated using a shell script:

1. **Pull latest changes**
   ```bash
   git pull
   ```
   Retrieves the most recent user input and rule changes from the repository.

2. **Run main pipeline**
   ```bash
   python main.py
   ```
   - Fetches IOA rules from CrowdStrike API
   - Processes and formats rules into YAML
   - Updates the `rules/` directory

3. **Push updates**
   ```bash
   git add .
   git commit -m "Auto-update IOA rules $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
   git push
   ```
   Persists rule updates back to the repository

4. **Push to Snowflake**
   ```bash
   python push_to_snowflake.py
   ```
   - Collects all YAML files via master.yml
   - Converts them into newline-delimited JSON (NDJSON)
   - Uploads them into Snowflake

---

## Python Components

### `main.py`
Core pipeline logic.

**Responsibilities:**
- Retrieve latest IOA rules from CrowdStrike API
- Normalize and construct YAML rule definitions
- Compare with existing YAML files
- Detect mismatches between:
  - Repository YAMLs
  - CrowdStrike IOAs
- Enforce consistency:
  - Throws errors on mismatch
  - Auto-remediates where applicable
- Updates the `/rules` directory

---

### `push_to_snowflake.py`

**Responsibilities:**
- Record Rules within master.yml
- Convert YAML → NDJSON format
- Push dataset to Snowflake table

**Target Table:**
```
IOA_RULES Snowflake Table
```

---

## Key Features

### Source-of-Truth Enforcement
- CrowdStrike is always authoritative
- Local YAMLs are continuously validated

### Automated Drift Detection
- Detects differences between:
  - Repo definitions
  - CrowdStrike configuration

### Auto-Remediation
- Fixes mismatches automatically when possible

### Version Control
- Every change tracked via Git
- Full audit trail of IOA evolution

### Data Warehouse Integration
- Centralized rule dataset available in Snowflake
- Enables detection analytics and reporting

---

## Directory Structure

```
.
├── configs/
│   ├── collection_config.yml
│   └── yaml_template.yml
├── utils
│   ├── __init__.py
│   ├── build_master_yaml.py
│   ├── crowdstrike_client.py
│   ├── key_formatting.py
│   └── yaml_helpers.py
├── README.md
├── rules/
│   ├── linux
│   │   ├── domain_name
│   │       └── Example_Detection_id114.yaml
│   │   ├── file_creation
│   │   ├── network_connection
│   │   └── process_creation
│   ├── mac
│   │   └── ...
│   └── windows
│       └── ...
├── main.py
├── main.sh
├── push_to_snowflake.py
└── requirements.txt
```

---

## Requirements

- Python 3.x
- CrowdStrike API access
- Snowflake credentials
- Git / Bitbucket repository access

### Python Dependencies (Example)
```bash
pip install pyyaml crowdstrike-falconpy snowflake-connector-python
```

---

## Usage

Run the full pipeline:

```bash
bash main.sh
```

Or run components manually:

```bash
python main.py
python push_to_snowflake.py
```

---

## Logging & Monitoring

- All changes and operations should be logged for:
  - IOA version tracking
  - User action traceability
- Errors are surfaced when inconsistencies are detected

---

## Future Improvements (Optional Ideas)

- CI/CD integration (e.g., Bitbucket Pipelines)
- Schema validation for YAML rules (pre-commit hook)
- Alerting on failed sync / drift detection

---

## Summary

Crowdstrike-IOA-Management provides a robust, automated bridge between:
- **CrowdStrike IOA management**
- **Version-controlled rule definitions**
- **Data warehouse analytics**

It ensures consistency, traceability, and scalability of CrowdStrike IOA detections across the organization.