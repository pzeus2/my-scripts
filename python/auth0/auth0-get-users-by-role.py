import requests
import pandas

# Define your Auth0 tenant URL and the API endpoint
role_id = "<role id>"
tenant_host = "<tenant id>"
endpoint = f'https://{tenant_host}/api/v2/roles/{role_id}/users'  # Replace with your actual Auth0 domain and API endpoint

# Replace with your Management API token
access_token = "<bearer token>"

# Headers for Authorization
headers = {
    'Authorization': f'Bearer {access_token}',
    'Content-Type': 'application/json',
}

params = {
    'take' : 100
}

# List to hold user emails
user_list = []
user_id = []
email_verified = []
count = 0
has_more = True

response = requests.get(endpoint, headers=headers, params=params)

if response.status_code == 200:
    data = response.json()
    for user in data['users']:
        user_list.append(user['email'])
        user_id.append(user['user_id'])
        count += 1
        verify_url = f"https://{tenant_host}/api/v2/users/{user['user_id']}"
        verify_response = requests.get(verify_url, headers=headers)
        verify_response.raise_for_status()
        verification_info = verify_response.json()
        if verification_info['email_verified'] == True:
            email_verified.append("Verified")
        else:
            email_verified.append("Not Verified")
    
    while has_more:
        if 'next' in data:
            params = {
                'take' : 100,
                'from' : data['next']
            }
            response = requests.get(endpoint, headers=headers, params=params)
            data = response.json()
            for user in data['users']:
                user_list.append(user['email'])
                user_id.append(user['user_id'])
                count += 1
                verify_url = f"https://{tenant_host}/api/v2/users/{user['user_id']}"
                verify_response = requests.get(verify_url, headers=headers)
                verify_response.raise_for_status()
                verification_info = verify_response.json()
                if verification_info['email_verified'] == True:
                    email_verified.append("Verified")
                else:
                    email_verified.append("Not Verified")
        else:
            print('No more pages')
            has_more = False
            
print("Total users: " + str(count))

data = {
        'Email' : user_list,
        'User ID' : user_id,
        'Email Verification Status' : email_verified
       }
output = pandas.DataFrame(data)
output.to_csv('auth0-terra-users.csv')