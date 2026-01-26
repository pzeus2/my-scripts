import json
import os
import boto3
from datetime import datetime
from botocore.exceptions import ClientError, WaiterError

# Configuration - use environment variables for Lambda
MASTER_INSTANCE = os.environ.get('MASTER_INSTANCE')
LAUNCH_TEMPLATE = os.environ.get('LAUNCH_TEMPLATE')
AUTOSCALING_GROUP = os.environ.get('AUTOSCALING_GROUP')
MIN_HEALTHY_PERCENTAGE = int(os.environ.get('MIN_HEALTHY_PERCENTAGE', '50'))
AMI_WAIT_TIMEOUT = int(os.environ.get('AMI_WAIT_TIMEOUT', '600'))  # 10 minutes default
DRY_RUN = os.environ.get('DRY_RUN', 'false').lower() == 'true'

# Global clients for Lambda container reuse
ec2_client = None
ec2_resource = None
asg_client = None

def initialize_clients():
    """Initialize AWS clients once per Lambda container"""
    global ec2_client, ec2_resource, asg_client
    
    if ec2_client is None:
        ec2_client = boto3.client('ec2')
        ec2_resource = boto3.resource('ec2')
        asg_client = boto3.client('autoscaling')

def validate_configuration():
    """Validate required environment variables"""
    missing = []
    
    if not MASTER_INSTANCE:
        missing.append('MASTER_INSTANCE')
    if not LAUNCH_TEMPLATE:
        missing.append('LAUNCH_TEMPLATE')
    if not AUTOSCALING_GROUP:
        missing.append('AUTOSCALING_GROUP')
    
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
    
    print(f"Configuration validated - ASG: {AUTOSCALING_GROUP}, Instance: {MASTER_INSTANCE}")

def get_instance_name(instance_id):
    """Get instance name from tags"""
    try:
        instance = ec2_resource.Instance(instance_id)
        
        for tag in instance.tags or []:
            if tag['Key'] == 'Name':
                return tag['Value']
        
        return 'unnamed'
        
    except ClientError as e:
        print(f"Error getting instance name: {e}")
        return 'unnamed'

def create_ami_from_instance(instance_id, timestamp):
    """Create AMI from master instance"""
    try:
        instance_name = get_instance_name(instance_id)
        ami_name = f"RefreshAutoScaling-{timestamp}-{instance_name}"
        
        print(f"Creating AMI from instance: {instance_name} ({instance_id})")
        
        if DRY_RUN:
            print(f"DRY RUN: Would create AMI {ami_name}")
            return 'ami-dryrun'
        
        # Create AMI
        instance = ec2_resource.Instance(instance_id)
        image = instance.create_image(
            Name=ami_name,
            Description=f"RefreshAutoScaling {instance_name} {timestamp} {instance_id}",
            NoReboot=True
        )
        
        ami_id = image.image_id
        print(f"AMI creation started: {ami_id}")
        
        # Wait for AMI to be available with timeout
        waiter = ec2_client.get_waiter('image_available')
        waiter.wait(
            ImageIds=[ami_id],
            WaiterConfig={
                'Delay': 15,
                'MaxAttempts': AMI_WAIT_TIMEOUT // 15
            }
        )
        
        print(f"AMI creation completed: {ami_id}")
        
        # Tag the AMI
        ec2_client.create_tags(
            Resources=[ami_id],
            Tags=[
                {'Key': 'Name', 'Value': f"AMI-RefreshAutoScaling-{timestamp}-{instance_name}"},
                {'Key': 'CreatedBy', 'Value': 'ASG-Refresh-Lambda'},
                {'Key': 'CreatedAt', 'Value': datetime.now().isoformat()},
                {'Key': 'SourceInstance', 'Value': instance_id}
            ]
        )
        
        print(f"Tags applied to AMI: {ami_id}")
        return ami_id
        
    except WaiterError as e:
        print(f"Timeout waiting for AMI to be available: {e}")
        raise
    except ClientError as e:
        print(f"Error creating AMI: {e}")
        raise

def create_launch_template_version(image_id, timestamp):
    """Create new launch template version with updated AMI"""
    try:
        if DRY_RUN:
            print(f"DRY RUN: Would create launch template version with AMI {image_id}")
            return
        
        response = ec2_client.create_launch_template_version(
            LaunchTemplateId=LAUNCH_TEMPLATE,
            SourceVersion="$Latest",
            VersionDescription=timestamp,
            LaunchTemplateData={
                "ImageId": image_id
            }
        )
        
        version_number = response['LaunchTemplateVersion']['VersionNumber']
        print(f"Created launch template version: {version_number}")
        
    except ClientError as e:
        print(f"Error creating launch template version: {e}")
        raise

def set_default_launch_template_version():
    """Set latest launch template version as default"""
    try:
        if DRY_RUN:
            print("DRY RUN: Would set launch template default to $Latest")
            return
        
        ec2_client.modify_launch_template(
            LaunchTemplateId=LAUNCH_TEMPLATE,
            DefaultVersion="$Latest"
        )
        
        print("Default launch template set to $Latest")
        
    except ClientError as e:
        print(f"Error setting default launch template: {e}")
        raise

def start_instance_refresh():
    """Start Auto Scaling Group instance refresh"""
    try:
        if DRY_RUN:
            print(f"DRY RUN: Would start instance refresh for ASG {AUTOSCALING_GROUP}")
            return None
        
        response = asg_client.start_instance_refresh(
            AutoScalingGroupName=AUTOSCALING_GROUP,
            Preferences={
                'MinHealthyPercentage': MIN_HEALTHY_PERCENTAGE,
                'InstanceWarmup': 300
            }
        )
        
        refresh_id = response['InstanceRefreshId']
        print(f"Instance refresh started: {refresh_id}")
        return refresh_id
        
    except ClientError as e:
        print(f"Error starting instance refresh: {e}")
        raise

def lambda_handler(event, context):
    """Lambda handler function"""
    
    result = {
        'success': False,
        'ami_id': None,
        'refresh_id': None,
        'timestamp': None,
        'error': None
    }
    
    try:
        # Initialize clients
        initialize_clients()
        
        # Validate configuration
        validate_configuration()
        
        # Override DRY_RUN from event if provided
        global DRY_RUN
        if event.get('dry_run') is not None:
            DRY_RUN = event['dry_run']
        
        # Generate timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        result['timestamp'] = timestamp
        
        print(f"Starting ASG refresh process - Timestamp: {timestamp}")
        
        # Step 1: Create AMI from master instance
        ami_id = create_ami_from_instance(MASTER_INSTANCE, timestamp)
        result['ami_id'] = ami_id
        
        # Check remaining time before proceeding
        if context.get_remaining_time_in_millis() < 120000:
            raise Exception("Insufficient time remaining for remaining operations")
        
        # Step 2: Create new launch template version
        create_launch_template_version(ami_id, timestamp)
        
        # Step 3: Set new version as default
        set_default_launch_template_version()
        
        # Step 4: Start instance refresh
        refresh_id = start_instance_refresh()
        result['refresh_id'] = refresh_id
        
        result['success'] = True
        print("ASG refresh process completed successfully!")
        
        return {
            'statusCode': 200,
            'body': json.dumps(result)
        }
        
    except ValueError as e:
        # Configuration error
        error_msg = f"Configuration error: {str(e)}"
        print(error_msg)
        result['error'] = error_msg
        
        return {
            'statusCode': 400,
            'body': json.dumps(result)
        }
        
    except Exception as e:
        # General error
        error_msg = f"ASG refresh failed: {str(e)}"
        print(error_msg)
        result['error'] = error_msg
        
        return {
            'statusCode': 500,
            'body': json.dumps(result)
        }

# For running outside Lambda (backwards compatibility)
if __name__ == "__main__":
    class MockContext:
        def get_remaining_time_in_millis(self):
            return 900000  # 15 minutes
    
    result = lambda_handler({}, MockContext())
    print(json.dumps(result, indent=2))
