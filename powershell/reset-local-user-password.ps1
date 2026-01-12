$username = "userA"
$password = ConvertTo-SecureString "StrongPassword123!@#" -AsPlainText -Force
$username | Set-LocalUser -Password $password