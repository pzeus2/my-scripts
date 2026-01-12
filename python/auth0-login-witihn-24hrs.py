import requests
import json
from datetime import datetime, timezone, timedelta
import pandas

tenant_domain = '<auth0 tenant endpoint>'
token = '<bearer token>'
client_id = '<auth0 app client id>'
url = f"https://{tenant_domain}/api/v2/logs?q=client_id%{client_id}"

current_time = datetime.now(timezone.utc)
time_threshold = current_time - timedelta(hours=24)

users = []
login_dates = []

payload = {}
headers = {
  'Accept': 'application/json',
  'Authorization': f'Bearer {token}'
}

response = requests.request("GET", url, headers=headers, data=payload)

data = response.json()

for details in data:
    # Convert ISO 8601 format with Z timezone indicator to datetime
    date_str = details['date'].replace('Z', '+00:00')
    login_date = datetime.fromisoformat(date_str)
    if login_date >= time_threshold:
        login_dates.append(login_date)
        users.append(details['user_name'])

report = {
    'Login Time' : login_dates,
    'User' : users
}
output = pandas.DataFrame(report)
output.to_csv('<app>-daily-logins.csv')