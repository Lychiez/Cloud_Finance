window.CLOUD_FINANCE_CONFIG = {
    // Public frontend configuration from the deployed CDK stack.
    apiUrl: "https://n1qe4p738i.execute-api.us-east-1.amazonaws.com/prod/",
    cognitoDomain: "cloud-finance-620339869704",
    userPoolClientId: "76i3h3fohcp85ublst4t49a4kv",
    cognitoRegion: "us-east-1",
    // Must match the Cognito callback/logout URL configured by CDK.
    redirectUri: window.location.origin + "/",
};
