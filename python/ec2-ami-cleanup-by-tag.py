import boto3
import json
import datetime
from dateutil import parser
import dateutil

OWNER_ID = "632312106023"

ec2_client = boto3.client('ec2')

image_counter=0

source_describe_images = ec2_client.describe_images(
    Owners = [
        OWNER_ID
    ]
)

source_images = source_describe_images['Images']

for source_image in source_images:
    
    ami_id = source_image['ImageId']
    ami_name = source_image['Name']
    
    if 'Tags' in source_image.keys():
        
        source_tags = source_image['Tags']
        
        for source_tag in source_tags:
            
            if source_tag['Key'] == "DeleteOn":
                
                #checks if DeleteOn value from tags is equal to the current date
                delete_on_date=parser.parse(source_tag['Value']) 
                if delete_on_date.date() <= (datetime.datetime.today()).date():
                    
                    image_counter += 1
                    
                    #deregisters AMI
                    print("Deregistering AMI: " + ami_name + " - " + ami_id)
                    image_deregister = ec2_client.deregister_image(
                        ImageId = ami_id
                    )

                    import time
                    time.sleep(0.05)
                    
                    #deletes attached snapshot
                    image_block_device_mappings = source_image['BlockDeviceMappings']
                    for device in image_block_device_mappings:
                        if 'Ebs' in device.keys():
                            if 'SnapshotId' in device['Ebs'].keys():
                                snapshot_id=device['Ebs']['SnapshotId']
                                print("Deleting attached snapshot of " + ami_name + " - " + ami_id + ": " + snapshot_id)
                                snapshot_delete = ec2_client.delete_snapshot(
                                    SnapshotId=snapshot_id
                                )
                            else:
                                print("Snapshot not available for {} - {}.".format(ami_name, ami_id))
                        else:
                            print("Snapshot not available for {} - {}.".format(ami_name, ami_id))
                
if image_counter==0:
    print("No images to be deregistered today")
else:
    print('Num Delete Images:', image_counter)
    
print("Auto-delete AMI for DeleteOn period Finished")
    