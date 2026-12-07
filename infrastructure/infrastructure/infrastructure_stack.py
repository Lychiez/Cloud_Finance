# CLAUDE-REVIEW: this whole file was reworked; each changed section below is marked.
import json

from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_cloudwatch as cloudwatch,
    aws_cognito as cognito,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
    aws_lambda as _lambda,
    aws_logs as logs,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
)
from constructs import Construct

LAMBDA_CODE_DIR = "../backend/lambdas"
FRONTEND_DIR = "../frontend"


class InfrastructureStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # CLAUDE-REVIEW: NEW - S3 bucket + CloudFront distribution for the website (was made by hand in the console)
        # ---------------------------------------------------------------
        # Website hosting: private S3 bucket served only through CloudFront
        # ---------------------------------------------------------------
        site_bucket = s3.Bucket(
            self, "WebsiteBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,  # empties the bucket so cdk destroy can delete it
        )

        distribution = cloudfront.Distribution(
            self, "WebsiteDistribution",
            default_root_object="index.html",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(site_bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
            ),
            price_class=cloudfront.PriceClass.PRICE_CLASS_100,
        )

        # CLAUDE-REVIEW: replaces the FrontendOrigin CfnParameter (defaulted to localhost); now the real CloudFront URL
        frontend_origin = f"https://{distribution.distribution_domain_name}"
        callback_url = f"{frontend_origin}/"

        # ---------------------------------------------------------------
        # Data
        # ---------------------------------------------------------------
        self.table = dynamodb.Table(
            self, "TransactionsTable",
            partition_key=dynamodb.Attribute(name="userId", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="sk", type=dynamodb.AttributeType.STRING),  # "date#transactionId"
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,  # CLAUDE-REVIEW: was RETAIN; cdk destroy must remove it
        )

        # ---------------------------------------------------------------
        # Authentication
        # ---------------------------------------------------------------
        user_pool = cognito.UserPool(
            self, "CloudFinanceUserPool",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            # CLAUDE-REVIEW: added auto_verify, account_recovery and removal_policy=DESTROY
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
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
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=RemovalPolicy.DESTROY,
        )

        domain_prefix = f"cloud-finance-{self.account}"  # CLAUDE-REVIEW: removed .lower(), which broke the CDK token
        user_pool.add_domain(
            "CloudFinanceDomain",
            cognito_domain=cognito.CognitoDomainOptions(domain_prefix=domain_prefix),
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

        # CLAUDE-REVIEW: NEW - per-function IAM role + log group (replaces table.grant_* calls)
        # ---------------------------------------------------------------
        # Lambda functions: one role per function, granted only the
        # DynamoDB actions that function performs, plus writing to its
        # own log group. No AWS managed policies.
        # ---------------------------------------------------------------
        common_environment = {
            "TABLE_NAME": self.table.table_name,
            "FRONTEND_ORIGIN": frontend_origin,
        }

        # CLAUDE-NAMES: added function_name parameter -> fixed Lambda + log group names in the console
        def make_function(construct_id: str, function_name: str, handler: str,
                          table_actions: list[str]) -> _lambda.Function:
            log_group = logs.LogGroup(
                self, f"{construct_id}Logs",
                log_group_name=f"/aws/lambda/{function_name}",  # CLAUDE-NAMES
                retention=logs.RetentionDays.ONE_WEEK,
                removal_policy=RemovalPolicy.DESTROY,
            )
            role = iam.Role(
                self, f"{construct_id}Role",
                assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            )
            log_group.grant_write(role)
            if table_actions:
                role.add_to_policy(iam.PolicyStatement(
                    actions=table_actions,
                    resources=[self.table.table_arn],
                ))
            return _lambda.Function(
                self, construct_id,
                function_name=function_name,  # CLAUDE-NAMES
                runtime=_lambda.Runtime.PYTHON_3_12,
                handler=handler,
                code=_lambda.Code.from_asset(LAMBDA_CODE_DIR),
                environment=common_environment,
                timeout=Duration.seconds(10),
                role=role,
                log_group=log_group,
            )

        # CLAUDE-NAMES: Lambda names as they appear in the console
        hello_fn = make_function("HelloFunction", "cloud-finance-hello", "hello.handler", [])
        add_entry = make_function("AddEntryFunction", "cloud-finance-add-entry", "add_entry.handler",
                                  ["dynamodb:PutItem"])
        rm_entry = make_function("RemoveEntryFunction", "cloud-finance-remove-entry", "rm_entry.handler",
                                 ["dynamodb:DeleteItem"])
        sum_all = make_function("SumAllFunction", "cloud-finance-sum-all", "sum_all.handler",
                                ["dynamodb:Query"])
        get_entries = make_function("GetEntriesFunction", "cloud-finance-get-entries", "get_entries.handler",
                                    ["dynamodb:Query"])

        # ---------------------------------------------------------------
        # API Gateway
        # ---------------------------------------------------------------
        api = apigw.RestApi(
            self, "FinanceApi",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=[frontend_origin],
                allow_methods=["GET", "POST", "DELETE", "OPTIONS"],  # CLAUDE-REVIEW: was ALL_METHODS
                allow_headers=["Authorization", "Content-Type"],
            ),
        )

        # CLAUDE-REVIEW: NEW - CORS headers on API Gateway's own error responses
        # Errors produced by API Gateway itself (e.g. 401 from the Cognito
        # authorizer) need CORS headers too, or the browser hides the status
        # and the frontend cannot detect an expired session.
        cors_error_headers = {
            "Access-Control-Allow-Origin": f"'{frontend_origin}'",
            "Access-Control-Allow-Headers": "'Authorization,Content-Type'",
        }
        api.add_gateway_response("Default4xx", type=apigw.ResponseType.DEFAULT_4_XX,
                                 response_headers=cors_error_headers)
        api.add_gateway_response("Default5xx", type=apigw.ResponseType.DEFAULT_5_XX,
                                 response_headers=cors_error_headers)

        authorizer = apigw.CognitoUserPoolsAuthorizer(
            self, "FinanceCognitoAuthorizer",
            cognito_user_pools=[user_pool],
        )

        # CLAUDE-REVIEW: authorizer passed as keyword (main uses authorization_type + authorizer; same result)
        api.root.add_resource("hello").add_method("GET", apigw.LambdaIntegration(hello_fn), authorizer=authorizer)

        entries = api.root.add_resource("entries")
        entries.add_method("GET", apigw.LambdaIntegration(get_entries), authorizer=authorizer)
        entries.add_method("POST", apigw.LambdaIntegration(add_entry), authorizer=authorizer)
        entries.add_resource("sum").add_method("GET", apigw.LambdaIntegration(sum_all), authorizer=authorizer)
        entries.add_resource("{date}").add_resource("{transactionId}").add_method(
            "DELETE", apigw.LambdaIntegration(rm_entry), authorizer=authorizer
        )

        # CLAUDE-REVIEW: NEW - uploads frontend/ and generates aws-exports.js (replaces the manual S3 sync)
        # ---------------------------------------------------------------
        # Upload the frontend, with aws-exports.js generated from the real
        # resource values so no manual copy/paste is needed after deploy.
        # ---------------------------------------------------------------
        frontend_config = {
            "apiUrl": api.url,
            "cognitoDomain": domain_prefix,
            "userPoolClientId": app_client.user_pool_client_id,
            "cognitoRegion": self.region,
        }
        aws_exports_js = (
            "// Generated by CDK at deploy time. Do not edit in the bucket.\n"
            "window.CLOUD_FINANCE_CONFIG = Object.assign("
            + json.dumps(frontend_config)
            + ', { redirectUri: window.location.origin + "/" });\n'
        )

        s3deploy.BucketDeployment(
            self, "DeployWebsite",
            sources=[
                s3deploy.Source.asset(FRONTEND_DIR, exclude=["aws-exports.js", "temp.txt"]),
                s3deploy.Source.data("aws-exports.js", aws_exports_js),
            ],
            destination_bucket=site_bucket,
            distribution=distribution,
            distribution_paths=["/*"],
            log_group=logs.LogGroup(
                self, "DeployWebsiteLogs",
                retention=logs.RetentionDays.ONE_DAY,
                removal_policy=RemovalPolicy.DESTROY,
            ),
        )

        # CLAUDE-REVIEW: new CloudWatch dashboard (bonus credit: metrics + dashboards)
        # ---------------------------------------------------------------
        # CloudWatch dashboard: traffic, errors and latency for every layer
        # ---------------------------------------------------------------
        functions = {
            "AddEntry": add_entry,
            "RemoveEntry": rm_entry,
            "GetEntries": get_entries,
            "SumAll": sum_all,
            "Hello": hello_fn,
        }
        five_min = Duration.minutes(5)
        table_operations = [dynamodb.Operation.PUT_ITEM, dynamodb.Operation.QUERY, dynamodb.Operation.DELETE_ITEM]

        def lambda_graph(title: str, metric_name: str, statistic: str) -> cloudwatch.GraphWidget:
            return cloudwatch.GraphWidget(
                title=title,
                width=8,
                left=[
                    fn.metric(metric_name, statistic=statistic, period=five_min, label=name)
                    for name, fn in functions.items()
                ],
            )

        # CloudFront publishes its metrics in us-east-1 with Region=Global.
        def cloudfront_metric(metric_name: str, statistic: str) -> cloudwatch.Metric:
            return cloudwatch.Metric(
                namespace="AWS/CloudFront",
                metric_name=metric_name,
                dimensions_map={"DistributionId": distribution.distribution_id, "Region": "Global"},
                statistic=statistic,
                period=five_min,
                region="us-east-1",
            )

        dashboard = cloudwatch.Dashboard(
            self, "FinanceDashboard",
            dashboard_name="CloudFinance-Dashboard",  # CLAUDE-NAMES: dashboard name in CloudWatch
            default_interval=Duration.hours(3),
        )
        dashboard.add_widgets(
            cloudwatch.TextWidget(
                markdown="# Cloud Finance\nWebsite (CloudFront) → API Gateway → Lambda → DynamoDB. "
                         "All services scale automatically; see README › Scaling.",
                width=24, height=2,
            ),
        )
        dashboard.add_widgets(
            cloudwatch.GraphWidget(
                title="API requests",
                width=8,
                left=[api.metric_count(period=five_min, label="Requests")],
            ),
            cloudwatch.GraphWidget(
                title="API errors",
                width=8,
                left=[
                    api.metric_client_error(period=five_min, label="4XX"),
                    api.metric_server_error(period=five_min, label="5XX"),
                ],
            ),
            cloudwatch.GraphWidget(
                title="API latency (ms)",
                width=8,
                left=[
                    api.metric_latency(period=five_min, statistic="Average", label="Average"),
                    api.metric_latency(period=five_min, statistic="p99", label="p99"),
                ],
            ),
        )
        dashboard.add_widgets(
            lambda_graph("Lambda invocations", "Invocations", "Sum"),
            lambda_graph("Lambda errors", "Errors", "Sum"),
            lambda_graph("Lambda duration (ms, p95)", "Duration", "p95"),
        )
        dashboard.add_widgets(
            cloudwatch.GraphWidget(
                title="DynamoDB consumed capacity",
                width=6,
                left=[
                    self.table.metric_consumed_read_capacity_units(period=five_min, label="Read units"),
                    self.table.metric_consumed_write_capacity_units(period=five_min, label="Write units"),
                ],
            ),
            cloudwatch.GraphWidget(
                title="DynamoDB throttled requests",
                width=6,
                left=[self.table.metric_throttled_requests_for_operations(
                    operations=table_operations, period=five_min, label="Throttled")],
            ),
            cloudwatch.GraphWidget(
                title="DynamoDB system errors",
                width=6,
                left=[self.table.metric_system_errors_for_operations(
                    operations=table_operations, period=five_min, label="System errors")],
            ),
            cloudwatch.GraphWidget(
                title="Website (CloudFront)",
                width=6,
                left=[cloudfront_metric("Requests", "Sum")],
                right=[cloudfront_metric("4xxErrorRate", "Average"),
                       cloudfront_metric("5xxErrorRate", "Average")],
            ),
        )
        dashboard.add_widgets(
            cloudwatch.LogQueryWidget(
                title="Recent Lambda errors",
                width=24,
                log_group_names=[fn.log_group.log_group_name for fn in functions.values()],
                query_lines=[
                    "fields @timestamp, @log, @message",
                    "filter @message like /(?i)(error|exception|traceback)/",
                    "sort @timestamp desc",
                    "limit 50",
                ],
            ),
        )

        # ---------------------------------------------------------------
        # Outputs
        # ---------------------------------------------------------------
        CfnOutput(
            self, "DashboardUrl",  # CLAUDE-REVIEW: new output linking to the dashboard
            value=f"https://{self.region}.console.aws.amazon.com/cloudwatch/home"
                  f"?region={self.region}#dashboards:name={dashboard.dashboard_name}",
        )
        # CLAUDE-REVIEW: outputs changed: added WebsiteUrl, TableName; removed CognitoRegion, FrontendOriginOutput
        CfnOutput(self, "WebsiteUrl", value=callback_url)
        CfnOutput(self, "ApiUrl", value=api.url)
        CfnOutput(self, "UserPoolId", value=user_pool.user_pool_id)
        CfnOutput(self, "UserPoolClientId", value=app_client.user_pool_client_id)
        CfnOutput(self, "CognitoDomain", value=domain_prefix)
        CfnOutput(self, "TableName", value=self.table.table_name)
