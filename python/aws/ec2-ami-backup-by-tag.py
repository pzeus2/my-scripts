import json
import os
import boto3
from datetime import datetime, date, timedelta
from botocore.exceptions import ClientError

# Configuration - use environment variables for Lambda
REGION = os.environ.get('AWS_REGION', 'us-east-1')
RETENTION_DAYS = int(os.environ.get('RETENTION_DAYS', '7'))
TARGET_ENVIRONMENT = os.environ.get('TARGET_ENVIRONMENT', 'test')
MAX_INSTANCES = int(os.environ.get('MAX_INSTANCES', '100'))

# Global client for Lambda container reuse
ec2_client = None

def initialize_client():
    """Initialize EC2 client once per Lambda container"""
    global ec2_client
    if ec2_client is None:
        ec2_client = boto3.client('ec2', region_name=REGION)

def get_timestamp():
    """Generate timestamp for AMI naming"""
    return datetime.now().strftime("_%Y.%m.%d_%H.%M.%S")

def get_instances_to_backup():
    """Get instances with pagination to handle large numbers"""
    instances = []
    
    try:
        paginator = ec2_client.get_paginator('describe_instances')
        custom_filter = [
            {"Name": "tag:Environment", "Values": [TARGET_ENVIRONMENT]},
            {"Name": "instance-state-name", "Values": ["running", "stopped"]}
        ]
        
        page_iterator = paginator.paginate(
            Filters=custom_filter,
            PaginationConfig={'MaxItems': MAX_INSTANCES}
        )
        
        for page in page_iterator:
            for reservation in page['Reservations']:
                instances.extend(reservation['Instances'])
        
        print(f"Found {len(instances)} instances to backup")
        return instances
        
    except ClientError as e:
        print(f"Error getting instances: {e}")
        raise

def create_ami_backup(instance):
    """Create AMI backup for a single instance"""
    instance_id = instance['InstanceId']
    instance_type = instance['InstanceType']
    
    # Get instance name from tags
    instance_name = 'unnamed'
    for tag in instance.get('Tags', []):
        if tag['Key'] == 'Name':
            instance_name = tag['Value']
            break
    
    timestamp = get_timestamp()
    ami_name = f"AutoBackup_{instance_name}{timestamp}"
    
    try:
        # Check if AMI with same name already exists
        existing_images = ec2_client.describe_images(
            Filters=[{'Name': 'name', 'Values': [ami_name]}],
            Owners=['self']
        )
        
        if existing_images['Images']:
            print(f"AMI {ami_name} already exists, skipping {instance_id}")
            return None
        
        print(f"Creating backup for {instance_name} ({instance_id})...")
        
        # Create AMI
        response = ec2_client.create_image(
            InstanceId=instance_id,
            Name=ami_name,
            NoReboot=True,
            Description=f"Automated backup of {instance_name}"
        )
        
        ami_id = response['ImageId']
        
        # Prepare tags for AMI
        delete_date = date.today() + timedelta(days=RETENTION_DAYS)
        ami_tags = [
            {'Key': 'Name', 'Value': ami_name},
            {'Key': 'InstanceID', 'Value': instance_id},
            {'Key': 'InstanceType', 'Value': instance_type},
            {'Key': 'Environment', 'Value': TARGET_ENVIRONMENT},
            {'Key': 'DeleteOn', 'Value': str(delete_date)},
            {'Key': 'BackupBeforeOSPatching', 'Value': 'Yes'},
            {'Key': 'CreatedBy', 'Value': 'LambdaAutoBackup'}
        ]
        
        # Tag the AMI
        ec2_client.create_tags(Resources=[ami_id], Tags=ami_tags)
        
        print(f"Successfully created backup: {ami_name} - {ami_id}")
        return {'ami_id': ami_id, 'ami_name': ami_name, 'instance_id': instance_id}
        
    except ClientError as e:
        print(f"Error creating backup for {instance_id}: {e}")
        return None

def lambda_handler(event, context):
    """Lambda handler function"""
    initialize_client()
    
    results = {
        'total_instances': 0,
        'successful_backups': 0,
        'failed_backups': 0,
        'backup_details': []
    }
    
    try:
        # Get instances to backup
        instances = get_instances_to_backup()
        results['total_instances'] = len(instances)
        
        if not instances:
            print("No instances found for backup")
            return {
                'statusCode': 200,
                'body': json.dumps(results)
            }
        
        # Process each instance
        for instance in instances:
            # Check remaining time (stop if less than 2 minutes left)
            if context.get_remaining_time_in_millis() < 120000:
                print("Stopping due to Lambda timeout approaching")
                break
                
            backup_result = create_ami_backup(instance)
            
            if backup_result:
                results['successful_backups'] += 1
                results['backup_details'].append(backup_result)
            else:
                results['failed_backups'] += 1
        
        print(f"Backup completed - Success: {results['successful_backups']}, Failed: {results['failed_backups']}")
        
        return {
            'statusCode': 200,
            'body': json.dumps(results)
        }
        
    except Exception as e:
        print(f"Lambda execution failed: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }