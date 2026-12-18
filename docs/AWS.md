# WinterSense AI · local terminal deployment

**Current route, 18 December 2026 IST** • [Run SAM locally](SAM.md) without AWS credentials. The cloud path remains on hold. A local CLI request to create the empty HTTP API reached API Gateway and was denied. CloudShell and Bedrock were outside this request. A shared account restriction is possible. The available evidence cannot identify the cause.

## Account and spending controls

Deployment remains paused. Verify current plan, applicable products and spending exposure independently before considering any cloud resources.

The disabled-endpoint test has already run once. **Do not repeat it.** The follow-up inventory found no project API. No API deletion is indicated. The local SAM workflow needs no IAM grants. After the optional investigation, the administrator can detach the temporary WinterSenseTerminal policy from hackathon-dev in IAM → Users → Permissions. Leave unrelated grants and shared roles alone. If an API appears later, inspect its ID, project tag, name, routes and stages with an administrator before deciding on cleanup. See the teardown instructions below for any eventual deployment.

**Deployment remains on hold.** Sections 3–5 describe the original Free-plan deployment path for reference only. Do not run those commands on this Paid plan. The spending guard blocks ordinary creation, stack deployment, Lambda publication and the signed client. It does not disable manual actions in AWS. Bedrock remains off. [Paid plan terms](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) permit charges outside credit coverage. [Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) monitor spend with a delay. No personal charges have been authorised.

## 1. Alternative Python rehearsal

Use a new VS Code terminal. This reuses the existing frontend packages, virtual environment and Lambda ZIP. It can run alongside the standard server on port 8787.

```bash
cd ~/Desktop/wintersense-ai
source .venv/bin/activate
unset VITE_API_BASE
npm --prefix frontend run build && python3 -m infrastructure.rehearse
```

Open [the local rehearsal](http://127.0.0.1:8789). The server runs the Linux package's actual `index.handler` with simulated API Gateway HTTP v2 events. Replay works offline. Live forecast needs Open-Meteo. A failed forecast offers a dated replay with the current city, duration and limits. The choice is explicit. The process uses deterministic explanations and memory caching by default. It removes AWS environment credentials and disables shared config and metadata lookup. It does not test cloud authorisation, network access from Lambda or production latency.

**Dependencies.** Linux x86_64, Python 3.12, the dependencies in requirements-dev.txt and infrastructure/cloud-requirements.txt (including Boto3, botocore, HTTPX, Pydantic, tzdata and AWS CRT 0.38.0 for the laptop login), a Node.js version compatible with the locked Vite build and npm. Tested with Node 24. The AWS path additionally uses the existing CLI v2 session. No CloudShell, Docker, SAM, Java or Bedrock required for ordinary rehearsal or release. Java is optional for the separate DynamoDB Local exercise.

Only if dependencies are missing, use `python3 -m pip install -r requirements-dev.txt` and `npm --prefix frontend ci --no-audit --no-fund`. If the existing ZIP is missing, corrupt or stale, run `bash infrastructure/prepare.sh` from the project root. Only use packages built from trusted sources. The ZIP check compares the application sources and entry point, not the origin of third-party wheels.

## 2. Review before any AWS write

The former generated script assumed an administrator in CloudShell. It used the default CLI credentials and rejected the developer identity. Its template created an IAM role and a managed policy attached to that developer. Running it as the developer would have required IAM administration. Discard those instructions. Regenerate the local launcher in section 3. The new stack contains **no IAM role or user policy resources**.

The terminal uses the existing identity throughout. One authorised IAM administrator must grant access in the [IAM console](https://console.aws.amazon.com/iam/home). The developer cannot self-grant. Do not create root keys, attach AdministratorAccess, disable verification, modify existing unrelated policies, or upgrade the account. The local script never submits an IAM mutation. Its only IAM call is GetRole. Passing the one role to Lambda is a permission check. CloudFormation uses the caller's temporary session and the supplied list of seven allowed resource types.

### Resource inventory

| Ownership | Name and function |
|---|---|
| Administrator | One customer-managed policy `WinterSenseTerminal` attached only to hackathon-dev. Its default version changes between the creation, deployment and demo phases. |
| Administrator | `WinterSenseRuntime` at path /, trusted only by lambda.amazonaws.com. One inline policy `WinterSenseCacheAndLogs`. |
| Laptop | One HTTP API `wintersense-signed`, tagged Project=WinterSense. Created empty so AWS can supply the exact ID for permissions. This API is outside the stack. API Gateway may automatically create its shared service-linked role AWSServiceRoleForAPIGateway on first use. |
| Stack wintersense | On-demand DynamoDB table WinterSenseForecast with partition key city and expires TTL. The app stores forecast records by city. |
| Stack wintersense | CloudWatch log group /aws/lambda/wintersense-planner with three-day retention. |
| Stack wintersense | Python 3.12 x86_64 Lambda wintersense-planner, 256 MB, 24 seconds, index.handler. A placeholder returns 503 before code upload. |
| Stack wintersense | One HTTP v2 proxy integration, one API-specific Lambda invoke permission, three AWS_IAM routes and demo stage. GET /health, GET /locations and POST /recommendations. Target rate 1 request/second, burst 4. |

Nine stack resources in all. No S3 bucket, EC2, NAT gateway, public frontend hosting or model invocation. The API hostname is internet-reachable. Requests require signed AWS credentials and route authorisation. Keep the loopback signing server private.

### Exact permissions

Inspect both user policy versions and the demo policy **offline**, before granting anything. The preview uses ACCOUNT_ID and API_ID placeholders. The generated files in section 3 contain real local identifiers and are ignored by Git. Never attach the preview.

```bash
python3 -m infrastructure.policies
cat infrastructure/runtime-trust.json infrastructure/runtime-policy.json
```

The following table lists the permissions requested by this design including provision, read, rollback and teardown. The rendered JSON is authoritative for ARN patterns and conditions. These are proposed grants. Effective permissions, provider-dependent reads and service availability still require a live test. Existing policies, explicit denies and account restrictions continue to apply.

| Phase and scope | Exact IAM actions |
|---|---|
| Local preparation | STS GetCallerIdentity needs no grant. ZIP checks and policy preview do not need AWS. |
| Every cloud phase | `freetier:GetAccountPlanState` on * |
| 01 only | `apigateway:GET` for /apis, `apigateway:POST` on /apis constrained by Request/ApiName and Project tag. This authorises creating APIs with that name and tag while attached. The script refuses duplicates. |
| 02 stack | `cloudformation:ValidateTemplate` in us-east-1. On wintersense only, `CreateStack`, `DescribeStacks`, `DescribeStackEvents`, `DeleteStack` in the cloudformation namespace. Creation requires the supplied resource-type allowlist and no execution role. |
| 02 runtime role | `iam:GetRole` and `iam:PassRole` only for WinterSenseRuntime. PassRole is limited to lambda.amazonaws.com. |
| 02 Lambda release | `lambda:GetFunctionConfiguration`, `lambda:UpdateFunctionCode` on wintersense-planner. Changing code can exercise the runtime role's privileges. |
| 02 Lambda via CloudFormation | lambda namespace · CreateFunction, GetFunction, GetPolicy, DeleteFunction, GetFunctionCodeSigningConfig, GetRuntimeManagementConfig, GetFunctionRecursionConfig, TagResource, RemovePermission and AddPermission. AddPermission requires the API Gateway principal. |
| 02 table via CloudFormation | dynamodb namespace · CreateTable, DeleteTable, DescribeTable, TagResource, ListTagsOfResource, UpdateTimeToLive, DescribeTimeToLive, DescribeContinuousBackups, DescribeContributorInsights, DescribeKinesisStreamingDestination and GetResourcePolicy on WinterSenseForecast. |
| 02 logs via CloudFormation | logs namespace · DescribeLogGroups and DescribeResourcePolicies in us-east-1. CreateLogGroup, DeleteLogGroup, PutRetentionPolicy, ListTagsForResource, TagResource, GetDataProtectionPolicy and DescribeIndexPolicies on the named group. |
| 02 HTTP API | apigateway namespace · GET on the saved API and selected child paths. Via CloudFormation, POST for integration, stage and AWS_IAM routes and DELETE for children. Direct DELETE on the exact tagged API for cleanup. |
| 02 and 03 | `execute-api:Invoke` on the exact three demo method/path ARNs. The demo version keeps only these calls, plan read and `cloudformation:DescribeStacks` for wintersense. |
| Lambda runtime | `dynamodb:GetItem`, `dynamodb:PutItem` on the table and `logs:CreateLogStream`, `logs:PutLogEvents` on its log streams. No Bedrock access. |
| Administrator only | IAM lifecycle operations for this policy and role. CreatePolicy, AttachUserPolicy, CreatePolicyVersion with default selected, CreateRole and PutRolePolicy. Teardown uses DetachUserPolicy, DeletePolicyVersion, DeletePolicy, DeleteRolePolicy and DeleteRole. Console navigation can use existing list/read permissions. These actions are excluded from the developer grants. |

If AWS explicitly denies creation of its API Gateway service-linked role, have the existing administrator review the specific `iam:CreateServiceLinkedRole` requirement for ops.apigateway.amazonaws.com. Do not give general role creation privileges to hackathon-dev.

### Billing conditions

Recheck applicable services, eligible usage, taxes and expiry in the account before considering deployment. A credit is never a spending cap.

Avoid unapproved charges. Stop on a paid plan, an upgrade prompt or uncertain personal liability. At 1,000 small HTTP requests, 256 MB for one second each, 3,000 read units, 120 write units and 2 MB log ingestion, the estimate is about $0.007 before credits and free allowances. It excludes storage, extra traffic, retries, transfer and any applicable taxes. No significant extra expenditure is proposed.

## 3. Free-plan reference only · first cloud step from VS Code

Use another terminal while the rehearsal keeps running.

```bash
cd ~/Desktop/wintersense-ai
source .venv/bin/activate
python3 -m infrastructure.stage
```

This checks the local ZIP, reads STS identity once and replaces the old generated launcher. It writes review files locally under `wintersense-iam/`. No AWS resources are changed. Keep this directory private, including target.json.

1. In the authorised administrative IAM console, select **Policies → Create policy → JSON**. Paste the contents of **wintersense-iam/01-start.json**. Choose **Next**, name it **WinterSenseTerminal** and create it.
2. Under **Users → hackathon-dev → Permissions → Add permissions → Attach policies directly**, attach only **WinterSenseTerminal**. Leave existing policies alone.
3. In the laptop terminal, run the following. The first command checks the developer fingerprint and Free plan and inspects existing APIs. The second is the first resource write. No active routes are created yet.

```bash
python3 -I wintersense-stack.py && python3 -I wintersense-stack.py --create-api
```

If AWS reports a verification restriction, stop the AWS portion here. Use section 1. Do not repeatedly request creation or change identities. If AWS returns AccessDenied, identify the failed operation. A generic access denial by itself cannot distinguish an IAM deny from account restrictions. Inspect API Gateway once after an ambiguous timeout. Avoid duplicate creation. If the initial grant is no longer needed, detach it.

## 4. Free-plan reference only · after ordinary API creation

The launcher records the API ID and generates the deployment and demo policies. The first grant alone cannot deploy the remaining resources.

1. In IAM **Roles → Create role → Custom trust policy**, paste **wintersense-iam/runtime-trust.json**. Leave managed permissions empty. Name the role **WinterSenseRuntime**. Confirm its ARN ends in `role/WinterSenseRuntime`. Stop if an unrelated role already has this name.
2. Open that role → **Add permissions → Create inline policy → JSON**. Paste **wintersense-iam/runtime-policy.json**, name it **WinterSenseCacheAndLogs** and save. Do not attach any other policy.
3. Under **Policies → WinterSenseTerminal → Edit → JSON**, replace the whole policy with **wintersense-iam/02-deploy.json** and save as the default version. This removes API creation and confines the subsequent API writes to the returned ID. Do not attach both versions separately.
4. From the same laptop project run the following.

```bash
python3 -I wintersense-stack.py --create
```

Wait for **Stack | CREATE_COMPLETE**. The script checks the saved developer and API, verifies that the API is empty, checks the exact role ARN, validates the template, requests rollback on failure and verifies the resulting stack ID and outputs. Review the role permissions in IAM before use. The script checks the ARN only. If creation stops, open [CloudFormation in N. Virginia](https://us-east-1.console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks) → wintersense → Events. Find the first failed resource, leaving account IDs and ARNs private. Rollback does not remove the API, role or user access.

## 5. Free-plan reference only · release and verify

After CREATE_COMPLETE only, use the laptop with the deployment policy active.

```bash
python3 -m infrastructure.release --upload-and-test
```

This verifies the account, API fingerprint, plan and Lambda configuration, publishes the ZIP only if the code hash differs, and checks the resulting hash. Six signed calls cover health, locations, Hyderabad replay, abstention and two live requests. The second live request must show a DynamoDB hit. A forecast outage can cause a live test failure after a successful upload. Do not recreate the stack in response.

After the tests pass, the administrator can replace WinterSenseTerminal with **wintersense-iam/03-demo.json** to remove the temporary deployment permissions. Then run the following.

```bash
python3 -m infrastructure.cloud
```

Use [the signed local frontend](http://127.0.0.1:8788) after the health check. The user interface remains local. Only the backend runs on AWS. Record evidence of actual live AWS responses before describing the demo as deployed.

## 6. Teardown after the demo

These commands delete project data. Use only when ready for teardown. Stop the signer with Ctrl+C. Verify the stack and target API in the same account. Restore the 02 deployment policy for teardown if 03 is active. Preserve the role and deployment permissions until the stack is gone. Run only the steps for resources that exist.

```bash
aws cloudformation describe-stacks --stack-name wintersense --profile hackathon --region us-east-1 --query 'Stacks[0].StackStatus'
```

After verifying ownership, delete the stack and wait for completion.

```bash
aws cloudformation delete-stack --stack-name wintersense --profile hackathon --region us-east-1 &&
aws cloudformation wait stack-delete-complete --stack-name wintersense --profile hackathon --region us-east-1
```

After successful deletion, or if only the empty API was created, open **API Gateway → APIs → wintersense-signed**. Compare its ID with the local target.json, confirm the Project tag and delete only that API. If only the first grant remains, use the authorised administrator for this cleanup. In IAM, delete the runtime inline policy and role, detach WinterSenseTerminal, remove its non-default versions and delete that policy. Keep hackathon-dev, its pre-existing policies, unrelated APIs and shared service-linked roles. Check billing and resource lists. Remove the generated launcher and private review directory after confirming teardown.

## References

[CloudFormation permissions](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html) · [CreateStack](https://docs.aws.amazon.com/cli/latest/reference/cloudformation/create-stack.html) · [HTTP API authorisation](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-access-control-iam.html) · [Management permissions](https://docs.aws.amazon.com/service-authorization/latest/reference/list_apigatewayv2.html) · [Service-linked role](https://docs.aws.amazon.com/apigateway/latest/developerguide/using-service-linked-roles.html) · [Free plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) · [Lambda pricing](https://aws.amazon.com/lambda/pricing/) · [HTTP API pricing](https://aws.amazon.com/api-gateway/pricing/) · [DynamoDB pricing](https://aws.amazon.com/dynamodb/pricing/) · [CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/)

## Optional DynamoDB Local demonstration

Only needed for a local cache demo. With Java 17+ and the [official downloadable tool](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html), check the supplied SHA-256 digest before extracting. Use a trusted network or isolated environment since the tool may listen on all interfaces. From its extracted directory in a separate terminal run

```bash
java -Djava.library.path=./DynamoDBLocal_lib -jar DynamoDBLocal.jar -inMemory -sharedDb -disableTelemetry -port 8000
```

Stop the rehearsal with Ctrl+C. From the project root run

```bash
source .venv/bin/activate
python -m infrastructure.local_cache
python3 -m infrastructure.rehearse --dynamodb-local
```

The setup script pins the endpoint to loopback. The literal dummy signing values for the local simulator cannot authenticate to AWS. Select Live forecast, then open the evidence panel. Restart just the Python server with the same variables and repeat the same city within 15 minutes. Look for DynamoDB Local write followed by DynamoDB Local hit. Ctrl+C stops both processes and discards the simulated table.

## After the CreateApi denial

The original read-only check found the expected starter policy version on hackathon-dev, no project API, no AWSServiceRoleForAPIGateway and a matching AccessDenied event without a specific explanation.

- The launcher requests HTTP protocol, name `wintersense-signed`, tag `Project=WinterSense` and a disabled execute-api endpoint. It asks for no integration, target or role. The starter permission is `apigateway:POST` on `arn:aws:apigateway:us-east-1::/apis`. The [API Gateway V2 permissions table](https://docs.aws.amazon.com/service-authorization/latest/reference/list_apigatewayv2.html) lists the API name and request tag conditions for that operation. The static request and policy agree.
- AWS describes automatic creation of the [service-linked role](https://docs.aws.amazon.com/apigateway/latest/developerguide/using-service-linked-roles.html). Its absence cannot tell us whether an earlier decision blocked the request or creation of that role failed. Leave permissions unchanged. [Effective permission](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) can depend on more than the attached user policy.
- A paid plan, an authenticated session and successful reads do not establish write access. Account verification across services remains a possibility. The SAM adapter never calls these control planes.

After the local demo works, this optional diagnostic uses the existing profile in us-east-1. It cannot write or invoke AWS resources. Skip it if the session has expired.

```bash
python3 -I infrastructure/diagnose.py --related
```

The existing checks read STS identity, API inventory, IAM policy attachment and default version, role status and up to 50 CreateApi events in the past 48 hours. The new option also checks the recorded Project tag if visible, uses IAM GetUser for a boundary indicator and queries CloudTrail LookupEvents for CreateServiceLinkedRole within two minutes either side of the named request. It filters for the API Gateway service name and the caller or service identity. A nearby event is a lead only. Event fields may be missing. Missing access or lack of a matching event is inconclusive. The old standalone download does not include this option.

Use existing administrator access for [CloudTrail Event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html) in N. Virginia if necessary. Look up the two event names separately. Avoid creating a trail or Lake store. If the original event has aged out of the script's window, inspect it there. Do not share raw events, keys, ARNs, IPs or account details. If the cause remains hidden, an account support request can ask AWS to review the event time and request ID privately and confirm whether an account restriction blocked creation. Do not grant AdministratorAccess, PassRole or broad role creation to work around a generic error.
