<!-- CLAUDE-REVIEW: rewritten; manual setup steps are now done by cdk deploy -->
# Cognito setup

Cognito is fully configured by `cdk deploy`; no manual steps are needed.

- The User Pool, Hosted UI domain (`cloud-finance-<account id>`) and public app
  client (OAuth authorization code + PKCE, no client secret) are created by the stack.
- The callback/logout URL and API CORS origin are set automatically to the
  CloudFront distribution's HTTPS URL.
- `aws-exports.js` is generated with the API URL, domain prefix, client ID and
  region and uploaded with the website.
- Every Lambda reads the authenticated `sub` claim from the Cognito authorizer
  and uses it as the DynamoDB partition key; the browser never sends a `userId`.

Note: Cognito domain prefixes are globally unique. If `cloud-finance-<account id>`
is taken, change `domain_prefix` in `infrastructure/infrastructure/infrastructure_stack.py`.
