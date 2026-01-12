#!/bin/bash
echo $(pwd)
PROJECT=$(pwd)

# Create root folder files
touch $PROJECT/main.tf $PROJECT/variables.tf $PROJECT/providers.tf && \
echo "Created main.tf, variables.tf and providers.tf in root folder." && \
mkdir $PROJECT/modules
# Create Terraform modules
read -p "Enter service name: " SERVICE
mkdir $PROJECT/modules/$SERVICE && \
touch $PROJECT/modules/$SERVICE/main.tf $PROJECT/modules/$SERVICE/variables.tf $PROJECT/modules/$SERVICE/outputs.tf && \
echo "Created $SERVICE folder and files"
read -p "Would you like to add another service (Y/N)? " RESPONSE
while [ "$RESPONSE" = "Y" ]
do
    read -p "Enter service name: " SERVICE
    mkdir -p "$PROJECT/modules/$SERVICE" && \
    touch "$PROJECT/modules/$SERVICE/main.tf" "$PROJECT/modules/$SERVICE/variables.tf" "$PROJECT/modules/$SERVICE/outputs.tf"
    read -p "Would you like to add another service (Y/N)? " RESPONSE
done
echo "Folder structure has been created"