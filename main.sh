#!/bin/bash
set -euo pipefail

SCRIPT_PATH="$(/usr/bin/readlink -f -- "$0")"
SCRIPT_DIR="$(/usr/bin/dirname -- "$SCRIPT_PATH")"
REPO_ROOT="${SCRIPT_DIR%%ioapipeline*}ioapipeline"

export SCRIPT_DIR
export REPO_ROOT
export RULES_PATH=$REPO_ROOT/rules
export CREDENTIALS_PATH="/usr/local/ioapipeline/credentials"
export CONFIG_PATH=$SCRIPT_DIR/configs
export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"
LOG_TAG="[CS-IOA-SYNC]"

# git info
BRANCH="master"

export GIT_SSH_COMMAND="ssh -i /home/ec2-user/.ssh/ioapipeline_deploy_key -o StrictHostKeyChecking=no"

# Set Credentials:
source $CREDENTIALS_PATH/cs_api_key.txt
source $CREDENTIALS_PATH/snowflake_rsa/snowflake_rsa_credentials.txt

# STEP 0: Set PWD to repo root.
cd "$REPO_ROOT" || exit 1

# Record HEAD before program starts.
OLD_HEAD=$(git rev-parse HEAD)

#STEP 1: Pull latest changes (to get most recent User_input data)
git pull origin $BRANCH

# Set python virtual environment.
source $REPO_ROOT/python_venv/venv/bin/activate

# STEP 2: Run main.py (to get most recent CustomIOA data)
python $REPO_ROOT/main.py

# Look for changes in Rules folder, stage changes.
git add -A "$RULES_PATH"

# Check if there was change to push back to repo (Changes from main.py), push changes.
if ! git diff --cached --quiet; then
    COMMIT_MSG="Auto-update IOA rules $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
    git commit -m "$COMMIT_MSG"

    git fetch origin "$BRANCH"
    git rebase "origin/$BRANCH"


    git push origin "$BRANCH"

    echo "$LOG_TAG Successfully pushed changes to Repository"
fi

# Record HEAD after program ends.
NEW_HEAD=$(git rev-parse HEAD)

# Check if there were changes detected in either the Pull or Push of the git repo.
if [[ "$OLD_HEAD" == "$NEW_HEAD" ]]; then
    echo "No YAML changes to commit"
    exit 0
fi

# STEP 3: Push to Snowflake
python $REPO_ROOT/push_to_snowflake.py

echo "$LOG_TAG Successfully ran push_to_snowflake.py"


exit 0
# EOF
