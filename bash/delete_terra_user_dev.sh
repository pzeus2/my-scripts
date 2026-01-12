#!/bin/bash

# Define Variables
TABLE_NAME="Terraform-Registration-Dev-UsersTable9725E9C8-WOYCOLLDXPFK"  # Replace with your actual table name
AUTH0_DOMAIN="kbs-uat.eu.auth0.com"  # Replace with your Auth0
CLIENT_ID="qa96ysuoaONkQPIFiLNkNiGcPThZQWUg"
CLIENT_SECRET="7es7RQSNL_WvytVyaASy5su4SKQwVoVMjPaaXV5opgEvHlcV48GTmL_4R4Nw7JS9"
AUDIENCE="https://$AUTH0_DOMAIN/api/v2/"
EMAIL=$1  # Email is the first argument

# Check if email is provided
if [ -z "$EMAIL" ]; then
  echo "Usage: ./delete_user.sh <email>"
  exit 1
fi

# Convert email to lowercase
EMAIL_LOWER=$(echo "$EMAIL" | tr '[:upper:]' '[:lower:]')

echo "Searching for email: $EMAIL_LOWER in DynamoDB..."

# Step 1: Scan DynamoDB and filter email case-insensitively
DYNAMO_USER_JSON=$(aws dynamodb scan \
    --table-name "$TABLE_NAME" \
    --region "eu-west-1" \
    --output json)

# Extract the exact email that matches (case-insensitive search)
DYNAMO_EMAIL=$(echo "$DYNAMO_USER_JSON" | jq -r --arg email "$EMAIL_LOWER" \
  '.Items[] | select(.email.S | ascii_downcase == $email) | .email.S')

if [ -z "$DYNAMO_EMAIL" ] || [ "$DYNAMO_EMAIL" == "null" ]; then
  echo "❌ Email not found in DynamoDB"
  exit 1
fi

echo "✅ Found matching email in DynamoDB: $DYNAMO_EMAIL"

# Step 2: Delete the user using the exact key found
aws dynamodb delete-item \
    --table-name "$TABLE_NAME" \
    --key "{\"email\": {\"S\": \"$DYNAMO_EMAIL\"}}" \
    --region "eu-west-1"

if [ $? -eq 0 ]; then
  echo "✅ Successfully deleted from DynamoDB"
else
  echo "❌ Failed to delete from DynamoDB"
  exit 1
fi

# Step 3: Get Auth0 Access Token
echo "Fetching Auth0 access token..."
TOKEN_RESPONSE=$(curl -s --request POST \
  --url "https://$AUTH0_DOMAIN/oauth/token" \
  --header 'content-type: application/json' \
  --data "{
    \"client_id\": \"$CLIENT_ID\",
    \"client_secret\": \"$CLIENT_SECRET\",
    \"audience\": \"$AUDIENCE\",
    \"grant_type\": \"client_credentials\"
  }")

ACCESS_TOKEN=$(echo "$TOKEN_RESPONSE" | jq -r '.access_token')

if [ -z "$ACCESS_TOKEN" ] || [ "$ACCESS_TOKEN" == "null" ]; then
  echo "❌ Failed to get Auth0 access token"
  exit 1
fi

echo "✅ Auth0 token retrieved"

# Step 4: Get Auth0 User ID
echo "Searching for Auth0 user..."
USER_RESPONSE=$(curl -s --request GET \
  --url "https://$AUTH0_DOMAIN/api/v2/users?q=email%3A$EMAIL_LOWER&search_engine=v3" \
  --header "Authorization: Bearer $ACCESS_TOKEN")

USER_ID=$(echo "$USER_RESPONSE" | jq -r '.[0].user_id')

if [ -z "$USER_ID" ] || [ "$USER_ID" == "null" ]; then
  echo "❌ User not found in Auth0"
  exit 1
fi

echo "✅ Found Auth0 User ID: $USER_ID"

# Step 5: Delete User from Auth0
echo "Deleting user from Auth0..."
DELETE_RESPONSE=$(curl -s --request DELETE \
  --url "https://$AUTH0_DOMAIN/api/v2/users/$USER_ID" \
  --header "Authorization: Bearer $ACCESS_TOKEN")

echo "✅ Successfully deleted from Auth0"

