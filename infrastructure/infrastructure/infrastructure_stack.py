from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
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
        hello_fn = _lambda.Function(
            self, "HelloFunction",
            runtime = _lambda.Runtime.PYTHON_3_12,
            handler = "hello.handler",
            code = _lambda.Code.from_asset("../backend/lambdas"),
            environment = {"TABLE_NAME": self.table.table_name},
            timeout = Duration.seconds(10),
        )
        self.table.grant_read_write_data(hello_fn)   # the IAM permission

        api = apigw.RestApi(
            self, "FinanceApi",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
            ),
        )
        api.root.add_resource("hello").add_method("GET", apigw.LambdaIntegration(hello_fn))

        CfnOutput(self, "ApiUrl", value=api.url)
        # example resource
        # queue = sqs.Queue(
        #     self, "InfrastructureQueue",
        #     visibility_timeout=Duration.seconds(300),
        # )
        
