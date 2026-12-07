// CLAUDE-REVIEW: hardcoded IDs removed; CDK generates the real file at deploy time
// Template only. `cdk deploy` replaces this file in the website bucket with the
// real API URL and Cognito IDs (see DeployWebsite in infrastructure_stack.py).
// Do not put AWS credentials here.
window.CLOUD_FINANCE_CONFIG = {
    apiUrl: "",
    cognitoDomain: "",
    userPoolClientId: "",
    cognitoRegion: "us-east-1",
    redirectUri: window.location.origin + "/",
};
