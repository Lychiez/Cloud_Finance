# Cognito setup (Cognito branch)

The `Cognito` branch adds a Cognito User Pool, a public browser app client using OAuth authorization code + PKCE, API Gateway authorization, and DynamoDB partitioning by the authenticated Cognito `sub`.

## Deploy

1. In `infrastructure/infrastructure/infrastructure_stack.py`, supply the intended Cognito domain prefix if `cloud-finance-<AWS account id>` is already in use globally. Cognito domain prefixes must be unique within the AWS partition.
2. From the `infrastructure` directory, install the CDK requirements, bootstrap the target account/region if needed, and deploy. Pass the real HTTPS frontend origin as the `FrontendOrigin` CloudFormation parameter for production; the default `http://localhost:8000` is for local development only.
3. Note the deployment outputs: `ApiUrl`, `UserPoolClientId`, `CognitoDomain`, `CognitoRegion`, and `FrontendOriginOutput`.
4. Copy the API URL, Cognito domain prefix, client ID, and region into `frontend/aws-exports.js`. Use the domain prefix only (not the full `https://` URL). The callback is the frontend origin followed by `/`.
5. Host the contents of `frontend/` at that exact origin. For local testing, serve the directory on `http://localhost:8000` (do not open `index.html` via `file://`).

The Cognito client has no client secret. The frontend stores the short-lived token response in `sessionStorage` and sends the ID token to API Gateway's Cognito authorizer. It never supplies a `userId`; every Lambda reads the authenticated `sub` claim and uses it as the DynamoDB partition key.

## Important

- Configure the actual hosting origin before deploying. CORS and Cognito callback/logout URLs must match it exactly.
- The current `CognitoDomain` output is the prefix, so the Hosted UI hostname is `<prefix>.auth.<region>.amazoncognito.com`.
- Existing DynamoDB data keyed by a previous user ID is not automatically migrated to Cognito `sub` values.
- The table uses `RemovalPolicy.RETAIN` so stack removal does not delete users' transaction data.
- Review and run the project's CDK synth/deployment and frontend/API tests in your AWS account before using it with real financial data.
