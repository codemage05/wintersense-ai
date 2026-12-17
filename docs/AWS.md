# AWS demo setup and review

**Current status** • Laptop identity, template validation and local ZIP confirmed on 17 December 2026. The Free Tier credit covers the core service categories. Stack creation and live AWS checks are pending. This plan replaces the earlier SAM deployment proposal. No SAM CLI, deployment bucket, developer PassRole or developer CloudFormation write permissions are needed.

## 1. Prepare locally now

In the repository root run `bash infrastructure/prepare.sh`. This installs AWS CRT 0.38.0 for the laptop's pinned botocore login support, runs tests, builds Linux x86_64 dependencies in a temporary directory and verifies a replay through the packaged handler. It replaces the generated .aws-sam/planner.zip only on success. It uses PyPI and makes no AWS service calls. The ordinary local UI on port 8787 remains unchanged.

Optional read-only account review with `python3 -m infrastructure.preflight` uses the AWS CLI profile hackathon, confirms hackathon-dev, checks the proposed resource names and simulates one code update permission. Never share credentials, account identifiers or login cache files. A simulation can be inconclusive. Absent resources are expected before creation. Existing resources require ownership review before any change.

## 2. Billing review and the approved scope

Review current credit coverage and service availability privately before considering deployment.

Use only independently verified coverage. Do not enable deployment without separate review.

Any expenditure or change to permissions requires prior review. No cloud actions are part of the local demo.

These read-only checks are optional if console evidence and the local build are current.

```bash
python3 -m infrastructure.credits
.venv/bin/python -m infrastructure.release
```

The first command calls only STS GetCallerIdentity, Free Tier GetAccountPlanState and Billing GetCredits for the active account using the named CLI profile. It reports selected service names, plan status and amounts. It does not expose account numbers, credit identifiers or descriptions. The second command is offline and verifies the local ZIP structure, entry point and tracked backend source contents. It does not authenticate the origin of third-party wheels.

If the billing read fails, use [Billing and Cost Management](https://console.aws.amazon.com/costmanagement/) → Credits → each relevant credit and check Status, Estimated amount remaining, Duration, Applicable products and any restrictions. Use an existing authorised billing session. Do not add billing access to hackathon-dev just for this check. Check the account plan, current bill and credit sharing. Never share codes, account IDs or credentials. A missing product match, missing end date or an older grant absent from this period needs manual review. An enabled status does not establish sufficient balance or eligibility. Verify coverage through teardown for Lambda, API Gateway, DynamoDB, CloudWatch including logs, and any chargeable data transfer. Review Bedrock separately before any inference.

The [promotion terms](https://aws.amazon.com/awscredits/) exclude applicable transaction taxes. Free account plan limits and paid plan billing are different. A paid account balance is not a hard cap. If any amount may fall on a payment method, stay local until explicit spending approval or verified coverage. This includes the Bedrock retry. Do not upgrade the account.

### Resource scope

The original preflight found the target role, stack, table, log group and Lambda absent. Both proposed deployment permission simulations were inconclusive. Under the new plan the user does not need either simulated permission. The operator creates and removes the dedicated stack through an authorised administrative session. Do not grant AdministratorAccess to hackathon-dev.

The sole infrastructure definition is infrastructure/template.yaml. Review its entire contents before approval. It creates the following in us-east-1.

| Resource | Effect |
|---|---|
| WinterSenseForecast | DynamoDB on demand. Eight city keys, TTL on expires. Lambda enforces age separately. No schedules stored. |
| /aws/lambda/wintersense-planner | CloudWatch Logs with three-day retention. |
| WinterSenseRuntime | Only Lambda may assume it. Grants dynamodb:GetItem and PutItem on that table, logs:CreateLogStream and PutLogEvents on its own log streams. No Bedrock grant. |
| wintersense-planner | Lambda Python 3.12, x86_64, 256 MB, 24 second timeout, deterministic mode. Inline placeholder returns 503 until code is uploaded. |
| wintersense-signed | HTTP API, demo stage, three AWS_IAM routes, integration and API-specific Lambda invoke permission. Target throttle 1 request/second with burst 4. |
| DeveloperAccess | New managed policy attached to the existing hackathon-dev user. Adds lambda:GetFunctionConfiguration and lambda:UpdateFunctionCode on this function, cloudformation:DescribeStacks on this stack and execute-api:Invoke on only its three routes. No existing policy is replaced. |

The API hostname is internet-reachable. All routes require valid SigV4 credentials and IAM authorisation. This is neither an anonymous website nor a private VPC endpoint. A developer allowed to change function code can run code with the runtime role's permissions. Keep that role narrow. Existing account policies still apply. Throttling is best effort. The local signer is intended only for a trusted single-user laptop. Never expose or tunnel its port.

**Cost illustration** • For 1,000 small requests, 256 MB at one second billed on average, 3,000 strongly consistent read units, 120 write units, 2 MB logs and no Nova calls, the main request, compute and log charges total about USD 0.007 before free tier or credits. At 24 seconds each, Lambda compute alone would be about $0.10. This excludes data transfer, storage, taxes, retries and extra traffic. Alerts and throttles do not cap charges. This estimate assumes $0.0000166667 per GB-second, $0.20 per million Lambda invocations, $1 per million small HTTP calls, $0.125 and $0.625 per million DynamoDB read and write units respectively and $0.50 per GB of log ingestion. No continuously running compute or NAT gateway.

[HTTP API prices](https://aws.amazon.com/api-gateway/pricing/) · [Lambda prices](https://aws.amazon.com/lambda/pricing/) · [DynamoDB prices](https://aws.amazon.com/dynamodb/pricing/) · [CloudWatch prices](https://aws.amazon.com/cloudwatch/pricing/) · [IAM for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-access-control-iam.html)

## 3. Create the stack once

On the Pop!_OS laptop, from the updated project root, run the following command. This validates the existing Lambda package and uses only STS GetCallerIdentity on the hackathon profile. If the ZIP is missing or stale, run `bash infrastructure/prepare.sh` and then repeat this step. If the session expired, use `aws login --profile hackathon` on this laptop.

```bash
.venv/bin/python -m infrastructure.stage
```

The generated wintersense-stack.py contains human-readable Python, a fingerprint of the developer account and user, and the reviewed template. It contains no credentials or raw account IDs. Inspect the file in VS Code. Keep it out of the repository.

1. In the same account use an authorised administrative console session. Prefer an existing administrative role. Never create root keys or give AdministratorAccess to hackathon-dev.
2. Open [CloudShell in N. Virginia](https://us-east-1.console.aws.amazon.com/cloudshell/home?region=us-east-1), select **Actions → Upload file**, and choose the generated wintersense-stack.py at the top level of the laptop project. Leave the Lambda ZIP on the laptop.
3. Run the following inside CloudShell. Omitting `--create` runs the checks alone.

```bash
python3 -I "$HOME/wintersense-stack.py" --create
```

CloudShell uses the existing console session and AWS CLI. It checks the current account, compares the existing IAM user to the laptop fingerprint, checks the Free plan status, and validates the pinned template. When AWS reports a plan end time or remaining credit balance, the script also checks those values. It does not modify billing. The only write request is CloudFormation CreateStack with CAPABILITY_NAMED_IAM for the role and developer policy above. Rollback is requested on failure. The script follows the returned stack ID and will not replace an existing stack.

Wait for **Stack | CREATE_COMPLETE** before continuing. For a timeout, inspect [CloudFormation stacks in N. Virginia](https://us-east-1.console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks) and check wintersense → Events. If the stack already exists, verify it before continuing. Stop on failure, rollback or unexpected resources. Keep the plan and IAM policies unchanged while diagnosing. Share only redacted status or error text. Do not create IAM roles manually.

## 4. Approved upload and cloud verification

After CREATE_COMPLETE and the billing review, run this on the laptop in the project directory. No developer IAM or CloudFormation writes are needed. The first command updates only wintersense-planner if the code SHA-256 differs. It checks the identity, stack outputs, fixed runtime settings and revision, waits for a successful update and checks the deployed code hash. It uses six signed API calls to test health, locations, replay, abstention and two live requests with DynamoDB reuse. The local client starts only on success. A failed test may leave the stack and new code in place. Investigate the failure and clean up when finished. The cloud client continues using the deterministic provider.

```bash
.venv/bin/python -m infrastructure.release --upload-and-test && .venv/bin/python -m infrastructure.cloud
```

This upload is outside CloudFormation. After stack changes verify the code hash again. To recover from a code regression, rebuild the previously verified revision locally and use the same revision-guarded release procedure. For a failed stack, check CloudFormation Events before any retry.

The cloud client uses the named hackathon profile, checks the active IAM identity, reads the exact stack output, signs a health request, then serves the built UI on http://127.0.0.1:8788. No credentials enter the browser. The original local planner stays on 8787. Use the standard same-origin frontend build. Do not set VITE_API_BASE for this flow.

Open port 8788 only after the signed health check passes. Verify the labelled replay, then switch to Live forecast and repeat the same city after several seconds. In the evidence panel look for DynamoDB write followed by DynamoDB hit. If the record is already fresh, the first call can also hit. A memory-only result is insufficient evidence of cloud caching. Inspect CloudWatch invocations and verify the application returns an abstention under the restrictive ceiling. Do not record account IDs, credentials or signed HTTP headers. Real AWS routing, costs, IAM propagation, cache behaviour and performance remain unverified until these checks run.

## 5. Cleanup after the demonstration

Stop the local signing client with Ctrl+C. The administrator should first confirm the exact stack and authorise disposal of its cache and logs. From the same administrative CloudShell session run the following only when deletion is intended.

```bash
aws cloudformation describe-stacks --stack-name wintersense --region us-east-1 --query 'Stacks[0].StackStatus'
aws cloudformation delete-stack --stack-name wintersense --region us-east-1
aws cloudformation wait stack-delete-complete --stack-name wintersense --region us-east-1
```

After teardown you can remove the generated script from CloudShell and the laptop. Confirm the generated managed policy was detached, the role, table, log group, API and function are gone, and the existing IAM user remains. Review charges. No deployment bucket was created. Keep the stack while a working live demonstration is required.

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
