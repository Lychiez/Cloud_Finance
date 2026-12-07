# CLAUDE-REVIEW: replaced the empty placeholder test with real checks of the template
import aws_cdk as core
import aws_cdk.assertions as assertions
import pytest

from infrastructure.infrastructure_stack import InfrastructureStack


@pytest.fixture(scope="module")
def template():
    app = core.App()
    stack = InfrastructureStack(app, "infrastructure")
    return assertions.Template.from_stack(stack)


def test_website_is_hosted_by_cloudfront_from_private_bucket(template):
    template.resource_count_is("AWS::CloudFront::Distribution", 1)
    template.has_resource_properties("AWS::S3::Bucket", {
        "PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True,
            "BlockPublicPolicy": True,
            "IgnorePublicAcls": True,
            "RestrictPublicBuckets": True,
        },
    })
    template.resource_count_is("Custom::CDKBucketDeployment", 1)


def test_stateful_resources_are_deleted_on_destroy(template):
    for resource_type in ("AWS::DynamoDB::Table", "AWS::S3::Bucket", "AWS::Cognito::UserPool", "AWS::Logs::LogGroup"):
        for resource in template.find_resources(resource_type).values():
            assert resource.get("DeletionPolicy") == "Delete", resource_type


def test_app_function_roles_have_no_managed_policies(template):
    roles = template.find_resources("AWS::IAM::Role")
    app_roles = [r for logical_id, r in roles.items()
                 if logical_id.startswith(("Hello", "AddEntry", "RemoveEntry", "SumAll", "GetEntries"))]
    assert len(app_roles) == 5
    for role in app_roles:
        assert "ManagedPolicyArns" not in role["Properties"]


def test_no_wildcard_dynamodb_actions(template):
    for policy in template.find_resources("AWS::IAM::Policy").values():
        for statement in policy["Properties"]["PolicyDocument"]["Statement"]:
            actions = statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]]
            assert "dynamodb:*" not in actions


def test_each_function_gets_only_its_table_action(template):
    expected = {
        "AddEntryFunctionRole": "dynamodb:PutItem",
        "RemoveEntryFunctionRole": "dynamodb:DeleteItem",
        "SumAllFunctionRole": "dynamodb:Query",
        "GetEntriesFunctionRole": "dynamodb:Query",
    }
    policies = template.find_resources("AWS::IAM::Policy")
    for role_prefix, action in expected.items():
        matching = [p for logical_id, p in policies.items() if logical_id.startswith(role_prefix)]
        assert len(matching) == 1, role_prefix
        dynamo_actions = [
            s["Action"] for s in matching[0]["Properties"]["PolicyDocument"]["Statement"]
            if str(s["Action"]).startswith("dynamodb")
        ]
        assert dynamo_actions == [action], role_prefix


def test_every_api_method_except_preflight_requires_cognito(template):
    for method in template.find_resources("AWS::ApiGateway::Method").values():
        props = method["Properties"]
        if props["HttpMethod"] == "OPTIONS":
            continue
        assert props["AuthorizationType"] == "COGNITO_USER_POOLS"


# CLAUDE-REVIEW: new test for the CloudWatch dashboard
def test_cloudwatch_dashboard_exists(template):
    template.resource_count_is("AWS::CloudWatch::Dashboard", 1)
