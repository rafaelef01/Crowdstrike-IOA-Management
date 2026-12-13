"""
Notes

crowdstrike_client.py
---------------------
Thin wrapper around the FalconPy SDK for Custom IOA rule operations.
I specifically centralized it around the APIHarnessV2 function.
All API interactions in this project go through this class.

"""

from falconpy import APIHarnessV2
import os

class CrowdStrikeClientError(Exception):
    """Raised when a CrowdStrike API call fails."""
    pass

class CrowdStrikeClient:
    '''
    CrowdStrike Interact Engine

    This is a class to securely interact with CrowdStrike.
    I made this class in order to not open a constant connection to CrowdStrike Falcon as we interact with FalconPy capabilities.

    The __enter__ method will handle connecting to the database and creating the cursor.
    The __exit__ method will handle the cleanup.
    This allows for the following:
            with CrowdStrikeQE() as crowdstrike:
                return crowdstrike.get_ioas()
    '''
    def __init__(self, max_retry:int=2):
        '''
            This is how the CROWDSTRIKE connection gets initialized.

            Typically you keep these as environment variables and not hardcoded into the connection string.
        '''




        self.cs_client_id = os.environ.get('cs_client_id')
        self.cs_client_secret = os.environ.get('cs_client_secret')

        self.conn = None
        self.max_retry = max_retry

        if not (self.cs_client_id or self.cs_client_secret):
            raise ValueError("Necessary environment variables have not been sourced.")

    def __enter__(self):
        '''
            Enter method for the class. Same as snowflakeqe.
        '''
        for attempt in range(self.max_retry):
            try:
                self.conn = APIHarnessV2(
                            client_id= self.cs_client_id,
                            client_secret= self.cs_client_secret,
                            ssl_verify=False
                            )

                return self
            except Exception as e:
                print(f"Attempt failed connecting to CrowdStrike:  {e}")
                if attempt == self.max_retry-1:
                    raise ConnectionError(f"Failed to connect to CrowdStrike after {self.max_retry} attempts.")
                continue

    def __exit__(self, e_type, e_val, e_tb):
        '''
            Exit method for the class. Cleanups connection. This simply deletes the connection object.
        '''
        if self.conn:
            del self.conn
        return False


    # ------------------------------------------------------------------------
    # Get IOAs (all, or by id)
    # ------------------------------------------------------------------------

    def get_all_ioa_data(self, filter:str=None):
        '''
            Grabs all CrowdStrike IOA Rule Groups and each corresponding rule.
            OPTIONAL: FQL Filter in the form of a string
            WARNING: Large data set
            Comes in the form of a LIST of DICTIONARYs
        '''

        try:
            response = self.conn.command("query_rule_groups_full", filter=filter)
            # print(response)
            # response = self.conn.query_rule_groups_full(filter=filter)

            # Check if the API call was successful
            if response["status_code"] in range(200, 208):
                all_ioa_data = response["body"]["resources"]
                print("Rule Groups Retrieved Successfully")

                return all_ioa_data
            else:
                print(f"Failed to retrieve: {response['body']['errors']}")
        except:
            print(f"Failed to retrieve: {response['body']['errors']}")


    def get_ioa_rule(self, ids:list):
        '''
            Grabs CrowdStrike IOA Rules by IOA ID.
            Comes in the form of a LIST of DICTIONARYs
        '''
        try:
            response = self.conn.command("get_rulesMixin0", ids=ids)
            # response = self.conn.get_rules(ids=ids)
                                            # ids="source_rule_id")

            # Check if the API call was successful
            if response["status_code"] in range(200, 208):
                rule_data = response["body"]["resources"]
                print("Rule Groups Retrieved Successfully")

                return rule_data
            else:
                print(f"Failed to retrieve: {response['body']['errors']}")
        except:
            print(f"Failed to retrieve: {response['body']['errors']}")


    # ------------------------------------------------------------------------
    # Rule CRUD Operations
    # ------------------------------------------------------------------------

    def create_rule(self, rulegroup_id: str,rule_payload:dict):

        try:
            response = self.conn.command("create_rule", body=rule_payload)

            # Check if the API call was successful
            if response["status_code"] in range(200, 208):
                rule_data = response["body"]["resources"]
                print("Rule Groups Retrieved Successfully")

                return rule_data
            else:
                print(f"Failed to Create: {response}")
                # print(f"Failed to Create: {response['body']['errors']}")
        except:
            print(f"Failed to Create: {response['body']['errors']}")


    def update_rule(self, rulegroup_id: str, instance_id: str, rule_payload: dict) -> dict:

        """
        Update an existing Custom IOA rule.

        Args:
        rulegroup_id: The rule group UUID.
        instance_id:  The existing CrowdStrike rule ID.
        instance_version: Current version (required by CS for optimistic locking).
        rule_payload: Updated rule payload dict.

        Returns:
        dict with keys: success (bool), instance_version (int), errors (list)
        """

        try:
            response = self.conn.command("update_rules", body=rule_payload)

            # Check if the API call was successful
            if response["status_code"] in range(200, 208):
                rule_data = response["body"]["resources"]
                print("Rule Groups Retrieved Successfully")

                return rule_data
            else:
                print(f"Failed to Create: {response}")
                # print(f"Failed to Create: {response['body']['errors']}")
        except:
            print(f"Failed to Create: {response['body']['errors']}")


def main():

    data = None
    with CrowdStrikeClient() as cs:
        data = cs.get_all_ioa_data()

    # print(data)

    import json
    with open('data.json', 'w', encoding='utf-8') as f:
        json.dump(data, f)


if __name__=="__main__":
    import sys
    sys.exit(main())