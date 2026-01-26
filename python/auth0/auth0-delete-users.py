import requests

access_token = "<bearer token>"
tenant_domain = "<tenant endpoint>"
user_ids = [
    'auth0|abc123',
    'auth0|abc123'
      ]
for id in user_ids:
    url = f"https://{tenant_domain}/api/v2/users/{id}"

    payload = {}
    headers = {
    'Authorization': f'Bearer {access_token}'
    }
    response = requests.request("DELETE", url, headers=headers, data=payload)
    print(f"Deleted user with ID: {id}")

print(response.text)
print(f"User deletion completed.")
