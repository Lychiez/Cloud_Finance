from aws_cdk import (
    CfnOutput,
    CfnParameter,
    Duration,
    Fn,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_cognito as cognito,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
)
from constructs import Construct


class InfrastructureStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        frontend_origin_parameter = CfnParameter(
            self,
            "FrontendOrigin",
            type="String",
            default="http://localhost:8000",
            description="Frontend origin without a trailing slash; pass the deployed HTTPS origin for production.",
        )
        frontend_origin = frontend_origin_parameter.value_as_string
        callback_url = Fn.join("", [frontend_origin, "/"])

        self.table = dynamodb.Table(
            self, "TransactionsTable",
            partition_key=dynamodb.Attribute(name="userId", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="sk", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.RETAIN,
        )

        user_pool = cognito.UserPool(
            self, "CloudFinanceUserPool",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=True)
            ),
            password_policy=cognito.PasswordPolicy(
                min_length=12,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=True,
            ),
        )

        domain = user_pool.add_domain(
            "CloudFinanceDomain",
            cognito_domain=cognito.CognitoDomainOptions(
                domain_prefix=f"cloud-finance-{self.account.lower()}"
            ),
        )

        app_client = user_pool.add_client(
            "CloudFinanceWebClient",
            generate_secret=False,
            auth_flows=cognito.AuthFlow(user_srp=True),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=[cognito.OAuthScope.OPENID, cognito.OAuthScope.EMAIL, cognito.OAuthScope.PROFILE],
                callback_urls=[callback_url],
                logout_urls=[callback_url],
            ),
            prevent_user_existence_errors=True,
        )

        common_environment = {
            "TABLE_NAME": self.table.table_name,
            "FRONTEND_ORIGIN": frontend_origin,
        }

        hello_fn = _lambda.Function(
            self, "HelloFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="hello.handler",
            code=_lambda.Code.from_asset("../backend/lambdas"),
            environment=common_environment,
            timeout=Duration.seconds(10),
        )
        self.table.grant_read_write_data(hello_fn)

        add_entry = _lambda.Function(
            self, "AddEntryFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="add_entry.handler",
            code=_lambda.Code.from_asset("../backend/lambdas"),
            environment=common_environment,
            timeout=Duration.seconds(10),
        )
        self.table.grant_write_data(add_entry)

        rm_entry = _lambda.Function(
            self, "RemoveEntryFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="rm_entry.handler",
            code=_lambda.Code.from_asset("../backend/lambdas"),
            environment=common_environment,
            timeout=Duration.seconds(10),
        )
        self.table.grant_write_data(rm_entry)

        sum_all = _lambda.Function(
            self, "SumAllFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="sum_all.handler",
            code=_lambda.Code.from_asset("../backend/lambdas"),
            environment=common_environment,
            timeout=Duration.seconds(10),
        )
        self.table.grant_read_data(sum_all)

        get_entries = _lambda.Function(
            self, "GetEntriesFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="get_entries.handler",
            code=_lambda.Code.from_asset("../backend/lambdas"),
            environment=common_environment,
            timeout=Duration.seconds(10),
        )
        self.table.grant_read_data(get_entries)

        api = apigw.RestApi(
            self, "FinanceApi",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=[frontend_origin],
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Authorization", "Content-Type"],
            ),
        )

        authorizer = apigw.CognitoUserPoolsAuthorizer(
            self, "FinanceCognitoAuthorizer",
            cognito_user_pools=[user_pool],
        )

        api.root.add_resource("hello").add_method(
            "GET",
            apigw.LambdaIntegration(hello_fn),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        entries = api.root.add_resource("entries")
        entries.add_method(
            "GET",
            apigw.LambdaIntegration(get_entries),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )
        entries.add_method(
            "POST",
            apigw.LambdaIntegration(add_entry),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        entry_date = entries.add_resource("{date}")
        entry = entry_date.add_resource("{transactionId}")
        entry.add_method(
            "DELETE",
            apigw.LambdaIntegration(rm_entry),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        entries.add_resource("sum").add_method(
            "GET",
            apigw.LambdaIntegration(sum_all),
            authorization_type=apigw.AuthorizationType.COGNITO,
            authorizer=authorizer,
        )

        CfnOutput(self, "ApiUrl", value=api.url)
        CfnOutput(self, "UserPoolId", value=user_pool.user_pool_id)
        CfnOutput(self, "UserPoolClientId", value=app_client.user_pool_client_id)
        CfnOutput(self, "CognitoDomain", value=domain.domain_name)
        CfnOutput(self, "CognitoRegion", value=self.region)
        CfnOutput(self, "FrontendOriginOutput", value=frontend_origin)
