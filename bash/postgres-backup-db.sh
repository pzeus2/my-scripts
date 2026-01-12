now=$(date +%d%m%Y%H%M%S)
echo $now
db_name=""
db_server=""
db_user_name=""
db_passwd=""
echo "backing up $db_name database"
pg_dump --dbname="postgresql://$db_user_name:$db_passwd@$db_server/$db_name" | gzip > "/home/ec2-user/db_backups/$db_name-$now.gz"