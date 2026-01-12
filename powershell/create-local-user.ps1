$username = "userA"
$password = ConvertTo-SecureString "StrongPassword123!@#" -AsPlainText -Force
New-LocalUser -Name "$username" -Password $password
Add-LocalGroupMember -Group Administrators -Member "$username"