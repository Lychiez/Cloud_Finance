#!/usr/bin/env python3
import os

import aws_cdk as cdk

from infrastructure.infrastructure_stack import InfrastructureStack


app = cdk.App()
InfrastructureStack(app, "CloudFinanceStack",  # CLAUDE-NAMES: stack name shown in CloudFormation (was "InfrastructureStack")
    # Specify the AWS account and region from the CDK CLI environment.
    env=cdk.Environment(account=os.getenv('CDK_DEFAULT_ACCOUNT'), region=os.getenv('CDK_DEFAULT_REGION')),
    )

app.synth()
