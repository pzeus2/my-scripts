import boto3
import pandas

regions = ['us-east-1', 'us-west-2']

instance_ids = []
instance_state = []
instance_types = []
instance_ips = []
vpc_ids = []
subnet_ids = []
tags_name = []
tags_app_name = []
tags_business_owner = []
tags_service_line = []
tags_environment = []
tags_application_owner = []
tags_business_unit = []
tags_exposure = []
tags_engagement = []
tags_product = []
resource_region = []

for region in regions:

    ec2_client = boto3.client('ec2', region_name=region)

    ec2_list = ec2_client.describe_instances()

    for ec2 in ec2_list['Reservations']:
        found_name = False
        found_app_name = False
        found_business_owner = False
        found_service_line = False
        found_environment = False
        found_application_owner = False
        found_business_unit = False
        found_exposure = False
        found_engagement = False
        found_product = False
        for details in ec2['Instances']:
            #print(details['InstanceId'])
            instance_ids.append(details['InstanceId'])
            instance_state.append(details['State']['Name'])
            #print(details['InstanceType'])
            instance_types.append(details['InstanceType'])
            #print(details['PrivateIpAddress'])
            instance_ips.append(details['PrivateIpAddress'])
            #print(details['VpcId'])
            vpc_ids.append(details['VpcId'])
            #print(details['SubnetId'])
            subnet_ids.append(details['SubnetId'])
            if 'Tags' not in details or not details['Tags']:
                tags_name.append("Untagged")
                tags_app_name.append("Untagged")
                tags_business_owner.append("Untagged")
                tags_service_line.append("Untagged")
                tags_environment.append("Untagged")
                tags_application_owner.append("Untagged")
                tags_business_unit.append("Untagged")
                tags_exposure.append("Untagged")
                tags_engagement.append("Untagged")
                tags_product.append("Untagged")
            else:
                # Loop through existing tags
                for tags in details['Tags']:
                    if tags['Key'] == 'Name':
                        tags_name.append(tags['Value'])
                        found_name = True
                    if tags['Key'] == 'ApplicationName':
                        tags_app_name.append(tags['Value'])
                        found_app_name = True
                    if tags['Key'] == 'BusinessOwner':
                        tags_business_owner.append(tags['Value'])
                        found_business_owner = True
                    if tags['Key'] == 'ServiceLine':
                        tags_service_line.append(tags['Value'])
                        found_service_line = True
                    if tags['Key'] == 'Environment':
                        tags_environment.append(tags['Value'])
                        found_environment = True
                    if tags['Key'] == 'ApplicationOwner':
                        tags_application_owner.append(tags['Value'])
                        found_application_owner = True
                    if tags['Key'] == 'BusinessUnit':
                        tags_business_unit.append(tags['Value'])
                        found_business_unit = True
                    if tags['Key'] == 'Exposure':
                        tags_exposure.append(tags['Value'])
                        found_exposure = True
                    if tags['Key'] == 'Engagement':
                        tags_engagement.append(tags['Value'])
                        found_engagement = True
                    if tags['Key'] == 'Product':
                        tags_product.append(tags['Value'])
                        found_product = True

                # Append "Untagged" for missing tags
                if not found_name:
                    tags_name.append("Untagged")
                if not found_app_name:
                    tags_app_name.append("Untagged")
                if not found_business_owner:
                    tags_business_owner.append("Untagged")
                if not found_service_line:
                    tags_service_line.append("Untagged")
                if not found_environment:
                    tags_environment.append("Untagged")
                if not found_application_owner:
                    tags_application_owner.append("Untagged")
                if not found_business_unit:
                    tags_business_unit.append("Untagged")
                if not found_exposure:
                    tags_exposure.append("Untagged")
                if not found_engagement:
                    tags_engagement.append("Untagged")
                if not found_product:
                    tags_product.append("Untagged")
            resource_region.append(region)


    data = {
        'InstanceId': instance_ids,
        'InstanceState': instance_state,
        'Name': tags_name,
        'InstanceType': instance_types,
        'PrivateIpAddress': instance_ips,
        'VpcId': vpc_ids,
        'SubnetId': subnet_ids,
        'ApplicationName': tags_app_name,
        'Environment': tags_environment,
        'BusinessOwner': tags_business_owner,
        'ServiceLine': tags_service_line,
        'ApplicationOwner': tags_application_owner,
        'BusinessUnit': tags_business_unit,
        'Exposure': tags_exposure,
        'Engagement': tags_engagement,
        'Product': tags_product,
        'Region': resource_region
    }


output = pandas.DataFrame(data)
output.to_csv('kis-ec2-inventory.csv')