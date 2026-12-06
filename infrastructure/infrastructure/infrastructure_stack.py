from aws_cdk import (
    RemovalPolicy,
    Stack,
    aws_dynamodb as dynamodb
)
from constructs import Construct

class InfrastructureStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # The code that defines your stack goes here
        self.table = dynamodb.Table(
            self, "TransactionsTable",
            partition_key = dynamodb.Attribute(name = "userId", type = dynamodb.AttributeType.STRING),
            sort_key = dynamodb.Attribute(name = "sk", type = dynamodb.AttributeType.STRING),  # "date#transactionId"
            billing_mode = dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy = RemovalPolicy.DESTROY,  # fine for a class project; cdk destroy removes it
        )
        # example resource
        # queue = sqs.Queue(
        #     self, "InfrastructureQueue",
        #     visibility_timeout=Duration.seconds(300),
        # )
        
