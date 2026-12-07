window.CLOUD_FINANCE_CONFIG = {
    // Fill these values from the CDK deployment outputs. Do not put AWS credentials here.
    apiUrl: "",
    // Use the Cognito domain prefix output, e.g. "cloud-finance-123456789012".
    cognitoDomain: "",
    userPoolClientId: "",
    cognitoRegion: "us-east-1",
    // Must exactly match the callback/logout URL configured for the Cognito app client.
    redirectUri: window.location.origin + "/",
};
