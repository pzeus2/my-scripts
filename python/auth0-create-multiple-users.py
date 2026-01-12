emails = ["<email1>", "<email2>", "<email3>"] 
# Add additional emails as needed

role_ids = ["<role_id1>", "<role_id2>"] 
# e.g. rol_ptPOxJKv43UZP14C, Add roles as needed

tenant_url = "https://<tenant>.<region>.auth0.com/api/v2/" 
# e.g. https://kbs-dev.eu.auth0.com/api/v2/

token = "<token>" 
# Get from Applications > APIs > Auth0 Management API > API Explorer > Token

import requests
import json
import time

def AddUserToRoles(user_id,role_ids):
    for role_id in role_ids:
        url = f"{tenant_url}roles/{role_id}/users"
    
        payload = json.dumps({
          "users": [
            f"{user_id}"
          ]
        })
        headers = {
          'Content-Type': 'application/json',
          'Authorization': f'Bearer {token}'  
        }
        
        response = requests.request("POST", url, headers=headers, data=payload)
        time.sleep(0.5) # throttle for token limitations
        
        if response.status_code == 200 :
            print(f"\tAssigned role ID {role_id} to user")
        else:
            print(f"\tFailed to Assign role ID {role_id} to user")
        print(response.text)
# End AddUserToRoles

failed_emails = []
for email in emails:
    payload = json.dumps(
        {
            "email": email,
            "blocked": False,
            "email_verified": False,
            "connection": "Username-Password-Authentication",
            "password": "XGgiNoQqNPntR*0&"
        }
    )
    
    headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    'Authorization': f'Bearer {token}'
    }
    
    response = requests.request("POST", tenant_url + "users", headers=headers, data=payload)
    time.sleep(0.5)  # throttle for token limitations

    print(response.text)

    if response.status_code == 201 :
        if len(role_ids) > 0: 
            AddUserToRoles(response.json()['user_id'],role_ids)
        else:
            print(f"Added {email} to tenant")
    else:
        failed_emails.append(email)

if(len(failed_emails) > 0):
    print("\nFailed to create the following emails:")
    print(failed_emails)
