# AWS review • no cloud resources deployed

## Read-only account review

Keep the server running. From a separate terminal in the project root run `python3 -m infrastructure.preflight`. It needs the AWS CLI and Python standard library only. It uses the existing hackathon profile in us-east-1. It prints fixed descriptions and discards raw account information. Do not send debug logs, credentials, account IDs or the raw CLI replies.

The check stops if the active identity is not the expected IAM user hackathon-dev. If the login has expired, renew it using `aws login --profile hackathon --region us-east-1` and run again. An access denial means the resource state is unknown. An absent resource is expected for a new stack. If a named resource exists, verify ownership before reusing it. The proposed provisioning role is WinterSenseProvisioner. The template expects the separate WinterSenseRuntime role.

The final lines use the [IAM simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html) for two candidate permissions against an example stack ARN and the proposed provisioning role. CreateChangeSet would let the deployer prepare a proposed stack change. PassRole would let the deployer designate that role for CloudFormation. No real change set or role is created or passed. Simulated results can differ from real authorisation. An unavailable simulation does not imply the underlying actions are denied. Do not add permissions solely to run this review. This check cannot establish billing coverage, full deployment access, Bedrock verification or provider connectivity.

## What works now

The same handler handles an API Gateway HTTP API v2 event and the local development server's JSON requests through one dispatcher. The packaged Python 3.12 handler returned the expected Hyderabad replay in isolation. The SAM template passed cfn-lint 1.63.0 in us-east-1. Those are local checks. API Gateway routing, CORS, CloudWatch, identity and actual Lambda execution still require cloud verification.

We verified Amazon DynamoDB Local 3.3.2 using a genuine live Open-Meteo request. One Python process wrote the forecast. A second process read it after a restart. This is an AWS developer tool running locally. Do not present it as a cloud deployment. The normal quick start uses an in-memory cache.

## Optional DynamoDB Local demonstration

Only needed for a local cache demo. With Java 17+ and the [official downloadable tool](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html), check the supplied SHA-256 digest before extracting. Use a trusted network or isolated environment since the tool may listen on all interfaces. From its extracted directory in a separate terminal run

```bash
java -Djava.library.path=./DynamoDBLocal_lib -jar DynamoDBLocal.jar -inMemory -sharedDb -disableTelemetry -port 8000
```

Stop the default planner with Ctrl+C. From the project root run

```bash
source .venv/bin/activate
python -m infrastructure.local_cache
DYNAMODB_LOCAL=1 FORECAST_TABLE=WinterSenseLocal python -m backend.local
```

The setup script pins the endpoint to loopback. The literal dummy signing values for the local simulator cannot authenticate to AWS. Select Live forecast, then open the evidence panel. Restart just the Python server with the same variables and repeat the same city within 15 minutes. Look for DynamoDB Local write followed by DynamoDB Local hit. Ctrl+C stops both processes and discards the simulated table.

## Proposed cloud deployment, pending approval

Use one stack named wintersense in us-east-1. Do not run a deployment or change permissions as part of local setup. Check credit expiry, eligible services, account plan, charge approval and public endpoint exposure first.

| Resource | Purpose and boundary |
|---|---|
| HTTP API and Lambda invocation permissions | Three narrow routes. Allow only the selected frontend origin for browser CORS. Stage target 1 request/second with burst 3. |
| wintersense-planner | Python 3.12 x86_64, 256 MB, 24 s timeout, no VPC or provisioned concurrency. Executes ranking and provider calls. |
| WinterSenseForecast | On-demand DynamoDB, one record per city with application expiry and TTL. No user schedule retained. |
| /aws/lambda/wintersense-planner | CloudWatch log group with three-day retention. Avoid logging request bodies. |
| WinterSenseRuntime | Precreated execution role trusted only by Lambda. No Bedrock grant by default. |
| Deployment artefacts | Use an approved private S3 prefix for packaged code and templates. No public bucket. |

**Public access risk.** A deployed URL would be callable outside a browser. CORS and target throttles are not authentication or cost caps. Do not publish it without approval. For a private judge recording use a short controlled deployment, monitor requests, and delete it afterwards. A longer deployment needs stronger access control, abuse controls and a daily upstream request budget. Bedrock must remain disabled on an unauthenticated endpoint.

**Permissions boundary.** The runtime role and the human deployment identity are separate. After approval, an authorised administrator can use IAM → Roles → Create role → Custom trust policy with infrastructure/runtime-trust.json. Name it WinterSenseRuntime. Add the inline policy in infrastructure/runtime-policy.json after replacing ACCOUNT_ID locally. This is the complete application permission set for the proposed default runtime. It cannot create infrastructure. Never give the development user open IAM rights.

The current read-only user cannot provision this stack. Before any cloud change, agree on an existing deployment bucket, the exact stack and a dedicated provisioning role with the administrator. The deployer would need change-set create/describe/execute/delete, stack description and deletion on the wintersense stack, Get/PutObject for its artefact prefix and iam:PassRole restricted to the provisioning role for CloudFormation. The provisioning role would need stack-scoped lifecycle access to these Lambda, HTTP API, log and DynamoDB resources, plus iam:PassRole on WinterSenseRuntime only for Lambda. This is a review outline, not a ready deployment grant. Review the generated change set and account-specific deployment policy together before execution. No existing user policy needs changing to run locally.

**Cost illustration.** A 1,000-request noncommercial demonstration with no free tier or credit offset, one second billed on average and no Nova calls would cost roughly USD 0.008 for the following components. At US East example prices, HTTP API requests are about $0.001, Lambda requests plus 250 GB-s about $0.00437, 3,000 strongly consistent read units and 120 write units about $0.00045, and 2 MB log ingestion about $0.001. Even at 24 seconds each, the Lambda compute term alone would be about $0.10. These estimates exclude transfer, storage, deployment artefacts, taxes, retries and excess traffic. They are not a maximum. Budgets alert after usage and credit coverage is unconfirmed.

Check [HTTP API pricing](https://aws.amazon.com/api-gateway/pricing/), [Lambda](https://aws.amazon.com/lambda/pricing/), [DynamoDB](https://aws.amazon.com/dynamodb/pricing/) and [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) before approval.

## Packaging and eventual cleanup

Run `bash infrastructure/package.sh` locally after activating the environment. It builds the SAM CodeUri directory with Linux wheels without uploading. The template needs a packaging/upload step before CloudFormation execution. After approved deployment, rebuild the UI using `VITE_API_BASE="$API_URL" npm --prefix frontend run build` with the actual output endpoint and no trailing slash. Serve the frontend on the approved origin. Test GET /health, GET /locations and POST /recommendations twice. Verify the cache hit, exact origin and log retention. Clear VITE_API_BASE and rebuild to switch back.

Only after reviewing the stack ID and confirming deletion, these commands remove this disposable stack and its cache and log data. They do not remove separately provisioned roles or S3 artefacts.

```bash
aws cloudformation describe-stacks --stack-name wintersense --profile hackathon --region us-east-1
aws cloudformation delete-stack --stack-name wintersense --profile hackathon --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name wintersense --profile hackathon --region us-east-1
```

Remove only the identified project objects from the deployment prefix and have the administrator retire dedicated project roles. Do not empty a shared bucket. Verify billing and inventory again.
