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

        # The code that defines your stack goes here.

        # DynamoDB Table:
        self.table = dynamodb.Table(
            self, "TransactionsTable",
            partition_key = dynamodb.Attribute(name = "userId", type = dynamodb.AttributeType.STRING),
            sort_key = dynamodb.Attribute(name = "sk", type = dynamodb.AttributeType.STRING),  # "date#transactionId"
            billing_mode = dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy = RemovalPolicy.DESTROY,  # cdk destroy removes it
        )

        # Lambda Functions:
        hello_fn = _lambda.Function(
            self, "HelloFunction",
            runtime = _lambda.Runtime.PYTHON_3_12,
            handler = "hello.handler",
            code = _lambda.Code.from_asset("../backend/lambdas"),
            environment = {"TABLE_NAME": self.table.table_name},
            timeout = Duration.seconds(10),
        )
        self.table.grant_read_write_data(hello_fn)   # the IAM permission
        
        add_entry = _lambda.Function(
            self, "AddEntryFunction",
            runtime = _lambda.Runtime.PYTHON_3_12,
            handler = "add_entry.handler",
            code = _lambda.Code.from_asset("../backend/lambdas"),
            environment = {"TABLE_NAME": self.table.table_name},
            timeout = Duration.seconds(10)
        )
        self.table.grant_write_data(add_entry)

        rm_entry = _lambda.Function(
            self, "RemoveEntryFunction",
            runtime = _lambda.Runtime.PYTHON_3_12,
            handler = "rm_entry.handler",
            code = _lambda.Code.from_asset("../backend/lambdas"),
            environment = {"TABLE_NAME": self.table.table_name},
            timeout = Duration.seconds(10)
        )
        self.table.grant_write_data(rm_entry)

        sum_all = _lambda.Function(
            self, "SumAllFunction",
            runtime = _lambda.Runtime.PYTHON_3_12,
            handler = "sum_all.handler",
            code = _lambda.Code.from_asset("../backend/lambdas"),
            environment = {"TABLE_NAME": self.table.table_name},
            timeout = Duration.seconds(10)
        )
        self.table.grant_read_data(sum_all)

        # API Gateway + Routes to other AWS Services:
        api = apigw.RestApi(
            self, "FinanceApi",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
            ),
        )
        api.root.add_resource("hello").add_method("GET", apigw.LambdaIntegration(hello_fn))
        entries = api.root.add_resource("entries")
        entries.add_method("POST", apigw.LambdaIntegration(add_entry))
        entry_date = entries.add_resource("{date}")
        entry = entry_date.add_resource("{transactionId}")
        entry.add_method("DELETE", apigw.LambdaIntegration(rm_entry))
        sum_resource = entries.add_resource("sum")
        sum_resource.add_method("GET", apigw.LambdaIntegration(sum_all))
        CfnOutput(self, "ApiUrl", value=api.url)

        # example resource
        # queue = sqs.Queue(
        #     self, "InfrastructureQueue",
        #     visibility_timeout=Duration.seconds(300),
        # )
        
