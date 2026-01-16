import boto3
from botocore.exceptions import ClientError
import json
import os

iam = boto3.client("iam")
secrets = boto3.client("secretsmanager", region_name="us-east-1")

def get_access_keys(user):
    try:
        response = iam.list_access_keys(UserName=user)
        for data in response["AccessKeyMetadata"]:
            access_key = data["AccessKeyId"]
        return access_key
    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        if error_code == "NoSuchEntity":
            print(f"User {user} does not exist!")
        elif error_code == "ServiceFailure":
            print(f"AWS experienced a service failure. Please try again.")
        else:
            # Catch any other AWS errors
            print(f"AWS Error: {error_code} - {error_message}")
        return []
    except Exception as e:
        # Catch any unexpected non-AWS errors
        print(f"Unexpected error: {str(e)}")
        return []

def rotate_access_keys(user, access_key):
    print(f"Rotating access keys for user: {user}...")
    try:
        # Delete existing access key
        print(f"Deleting access key - {access_key}")
        delete_operation = iam.delete_access_key(UserName=user, AccessKeyId=access_key)
        print(f"Access key - {access_key} has been deleted!")

        # Create new access key
        print(f"Creating new access keys for user {user}")
        create_operation = iam.create_access_key(UserName=user)
        new_access_key = create_operation["AccessKey"]["AccessKeyId"]
        new_secret_key = create_operation["AccessKey"]["SecretAccessKey"]
        print(f"Access key has been created - {new_access_key}")
        new_credentials_raw = {
            "ACCESS_KEY" : new_access_key,
            "SECRET_ACCESS_KEY" : new_secret_key
        }
        
        new_credentials = json.dumps(new_credentials_raw)

        return new_credentials

    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        error_message = e.response["Error"]["Message"]
        if error_code == "NoSuchEntity":
            print(f"User {user} does not exist!")
        elif error_code == "LimitExceeded":
            print(f"Cannot create access key. {user} has reached the limit of access keys!")
        elif error_code == "ServiceFailure":
            print(f"AWS experienced a service failure. Please try again.")
        else:
            # Catch any other AWS errors
            print(f"AWS Error: {error_code} - {error_message}")
        return []

def rotate_secret(secret_id, secret_content):
    try:
        print(f"Updating credentials in secret manager.")
        secret_update_operation = secrets.update_secret(
                SecretId=secret_id,
                SecretString=secret_content
            )
        print(f"Secrets have been updated successfully!")
        return secret_id
    except ClientError as e:
        error_code = e.response["Error"]["Code"]
        error_message = e.response["Error"]["Message"]
        if error_code == "ResourceNotFoundException":
            print(f"Secret {secret_id} does not exist!")
        elif error_code == "InvalidRequestException":
            print(f"The request was invalid due to: {error_message}")
        elif error_code == "InvalidParameterException":
            print(f"There is a parameter in the request which is invalid due to: {error_message}")
        elif error_code == "LimitExceeded":
            print(f"Cannot create secret. The account has reached the limit of secrets!")
        elif error_code == "ServiceFailure":
            print(f"AWS experienced a service failure. Please try again.")
        else:
            # Catch any other AWS errors
            print(f"AWS Error: {error_code} - {error_message}")
        return []

def lambda_handler(event, context):
    try:
        user = event["user"]
        access_key = get_access_keys(user)
        new_credentials = rotate_access_keys(user, access_key)
        secret = rotate_secret(user, new_credentials)
    except KeyError:
        return {
            'statusCode': 400,
            'body': json.dumps({'error': 'Missing required parameter: user'})
        }
    return {
        'statusCode': 200,
        'body': json.dumps({'message': f'New credentials are stored in secrets manager with id - {secret}'})
    }