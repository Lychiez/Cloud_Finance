The API URL is: https://n1a7ihcyid.execute-api.us-east-1.amazonaws.com/prod/
The region is: us-east-1
The DynamoDB table name is: TransactionsTable
the partition key is: userId
the sort key is: sk

The lambda code is now all hosted in the backend folder, please don't move it back into the infrastructure folder because it might break some linking stuff.

hello.py is used as a sample to talk with, in this area you'll have to deal with the handlers @khang

in the temp folder you'll see what commands I've used to deploy, check changes, and and everything to create stuff.