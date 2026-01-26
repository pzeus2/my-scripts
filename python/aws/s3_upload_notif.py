import boto3
from datetime import datetime, timezone, timedelta

bucket_name = '<bucket name>'
message = ""
no_upload_msg = ""
SNS_TOPIC_ARN = "<sns topic arn>"
subject = "New S3 File Upload Notification"
region = ""

s3_client = boto3.client('s3', region_name=region)
sns_client = boto3.client('sns')

response = s3_client.list_objects_v2(
    Bucket = bucket_name
)
current_time = datetime.now(timezone.utc)
time_threshold = current_time - timedelta(hours=24)

for details in response['Contents']:
    file = details['Key']
    upload_date = details['LastModified']
    if upload_date >= time_threshold:
        if 'zeus.marzon@kroll.com' in file:
            user = 'zeus.marzon@kroll.com'
        #print(f'File {file} was uploaded at {upload_date}')
        message+=f"File {file} was uploaded at {upload_date} by {user}\n"
if len(message) == 0:
    message = "No new files uploaded in the last 24 hours"
else:
    print(message)