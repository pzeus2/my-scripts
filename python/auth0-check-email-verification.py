import requests
import pandas
import concurrent.futures
import time
import threading

max_concurrent_requests = 5
rate_limiter = threading.Semaphore(max_concurrent_requests)

# Define your Auth0 tenant URL and the API endpoint
role_id = "<role id>"
tenant_host = "<auth0 tenant endpoint>"
endpoint = f'https://{tenant_host}/api/v2/roles/{role_id}/users'  # Replace with your actual Auth0 domain and API endpoint

# Replace with your Management API token
access_token = "<bearer token>"

# Headers for Authorization
headers = {
    'Authorization': f'Bearer {access_token}',
    'Content-Type': 'application/json',
}

# Function to fetch user details with verification status
def fetch_user_details(user_id):
    verify_url = f"https://{tenant_host}/api/v2/users/{user_id}"
    max_retries = 3
    retry_delay = 1  # seconds

    for attempt in range(max_retries):
        try:
            with rate_limiter:
                response = requests.get(verify_url, headers=headers)
                response.raise_for_status()
                verification_info = response.json()
                is_verified = "Verified" if verification_info.get('email_verified', False) else "Not Verified"
                return is_verified
        except requests.exceptions.HTTPError as http_err:
            if response.status_code == 429:
                # Too Many Requests – honor Retry-After if provided
                retry_after = int(response.headers.get('Retry-After', retry_delay))
                print(f"Rate limit hit. Retrying after {retry_after} seconds...")
                time.sleep(retry_after)
            elif attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2
            else:
                print(f"Failed to fetch verification status for user {user_id}: {http_err}")
                return "Unknown"
        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2
            else:
                print(f"Request error for user {user_id}: {e}")
                return "Unknown"

# Lists to hold user data
user_list = []
user_id_list = []
email_verified_list = []
count = 0

# Initial parameters
params = {'take': 100}
has_more = True

print("Fetching users from Auth0...")
start_time = time.time()

# Get all users from the role
while has_more:
    try:
        response = requests.get(endpoint, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Extract basic user info
        batch_users = data.get('users', [])
        
        # Add users to our lists
        for user in batch_users:
            user_list.append(user.get('email', ''))
            user_id_list.append(user.get('user_id', ''))
            count += 1
        
        # Check if there are more pages
        if 'next' in data and data['next']:
            params = {
                'take': 100,
                'from': data['next']
            }
        else:
            has_more = False
            
    except requests.exceptions.RequestException as e:
        print(f"Error fetching users: {e}")
        break

print(f"Found {count} users. Fetching verification status...")

# Use concurrent.futures to fetch verification status in parallel
max_workers = 5  # Lower is safer for Auth0 rate limits
email_verified_list = [""] * len(user_id_list)

with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
    future_to_index = {
        executor.submit(fetch_user_details, user_id): i
        for i, user_id in enumerate(user_id_list)
    }

    for future in concurrent.futures.as_completed(future_to_index):
        index = future_to_index[future]
        try:
            result = future.result()
            email_verified_list[index] = result
        except Exception as e:
            print(f"Error fetching verification for {user_id_list[index]}: {e}")
            email_verified_list[index] = "Error"

end_time = time.time()
print(f"Total users: {count}")
print(f"Processing time: {end_time - start_time:.2f} seconds")

# Create DataFrame and save to CSV
data = {
    'Email': user_list,
    'User ID': user_id_list,
    'Email Verification Status': email_verified_list
}
output = pandas.DataFrame(data)
output.to_csv('auth0-terra-users.csv')
print(f"Data saved to auth0-terra-users.csv")