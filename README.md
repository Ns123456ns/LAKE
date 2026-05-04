# Lake AI Concierge

An AI-powered vacation property search assistant built with AWS Bedrock AgentCore Runtime. Users interact via a Streamlit chat UI; the backend uses Strands Agents SDK to call Lake's property-search MCP server for real-time property data.

## Architecture

```
Internet
   |
Application Load Balancer (Internet-Facing, us-east-1)
   |
   +-- /              --> ECS Fargate (Streamlit Frontend, port 8501)
   +-- /chat, /health --> AgentCore Runtime (Strands Agent, port 8080)
                              |
                       Bedrock (claude-haiku-4-5)
                              |
                       MCP Server (lake.com/mcp) -- property search tools
```

### Components

1. **Frontend (ECS Fargate)** - Streamlit chat UI in private subnets, calls AgentCore via `boto3.client('bedrock-agentcore')`
2. **Backend (AgentCore Runtime)** - Strands Agents SDK + MCP client, connects to Lake's MCP server for property search
3. **ALB** - Internet-facing load balancer routing to frontend and backend
4. **MCP Server** - External Lake.com property search API (search, details, booking)

## Project Structure

```
lake-ai-agentcore-poc/
|-- agentcore-be/                 # Backend (AgentCore Runtime container)
|   |-- src/
|   |   |-- agentcore_agent.py    # AgentCore entry point (@app.entrypoint handler)
|   |   |-- lake/
|   |   |   |-- core.py           # create_lake_agent() - Bedrock + MCP + memory wiring
|   |   |   +-- prompts.py        # System prompt (brand voice, tool docs, error scripts)
|   |   |-- utils/
|   |   |   |-- config.py         # Settings singleton (pydantic-settings)
|   |   |   +-- logger.py         # Logging setup
|   |   |-- setup_memory.py       # One-off: create AgentCore Memory resource
|   |   +-- test_local.py         # Local MCP connection test
|   |-- Dockerfile                # ARM64 container for AgentCore
|   |-- buildspec.yml             # CodeBuild spec
|   |-- deploy-agentcore-runtime.sh  # Manual deployment script
|   +-- requirements.txt
|
|-- ui-frontend/                  # Frontend (ECS Fargate container)
|   |-- src/
|   |   |-- app.py                # Streamlit UI
|   |   +-- utils/
|   |       |-- config.py         # FrontendSettings (AGENTCORE_RUNTIME_ARN)
|   |       +-- logger.py
|   |-- Dockerfile
|   |-- buildspec.yml
|   |-- ecs-task-definition.json
|   +-- requirements_streamlit.txt
|
|-- infrastructure/               # CloudFormation templates
|   |-- vpc-stack.yaml            # VPC, subnets, NAT, routing
|   |-- app-stack.yaml            # ALB, ECS, ECR, IAM, security groups
|   +-- deploy.sh                 # Deployment automation
|
|-- cicd/                         # CI/CD pipeline
|   +-- cicd-stack.yaml           # CodeBuild projects for frontend + backend
|
+-- .claude/CLAUDE.md             # Claude Code project instructions
```

## Local Development

### MVP Orchestrator

The MVP adds a wrapper/orchestrator layer around the existing AgentCore POC. The orchestrator owns request validation, idempotency, semantic cache lookup, playbook stage classification, persona inference, response validation, signed callbacks, and funnel telemetry.

Required local configuration lives in `.env.example`:

```bash
SEMANTIC_CACHE_TABLE=concierge-cache-ai-dev
SESSIONS_TABLE=concierge-sessions-ai-dev
USER_CACHE_TABLE=concierge-user-cache-ai-dev
IDEMPOTENCY_TABLE=concierge-idempotency-ai-dev
ENVIRONMENT=dev
AWS_REGION=us-east-1
```

Run local tests:

```bash
PYTHONPATH=agentcore-be/src python -m unittest discover -s agentcore-be/tests
```

### Backend

```bash
cd agentcore-be
pip install -r requirements.txt

# Create .env with:
# LAKE_MCP_URL=https://mcp.lake.com/mcp
# LAKE_MEMORY_ID=LakeAgentMemory-dnArv78ZXB
# BEDROCK_MODEL_ID=us.anthropic.claude-haiku-4-5-20251001-v1:0

PYTHONPATH=src python src/agentcore_agent.py
```

### Frontend

```bash
cd ui-frontend
pip install -r requirements_streamlit.txt

# Create .env with:
# AGENTCORE_RUNTIME_ARN=arn:aws:bedrock-agentcore:us-east-1:<ACCOUNT>:runtime/<RUNTIME_ID>

streamlit run src/app.py
```

### Build Images (ARM64 required for backend)

```bash
docker buildx build --platform linux/arm64 -t lake-backend:local agentcore-be/
docker buildx build --platform linux/arm64 -t lake-frontend:local ui-frontend/
```

## Environment Variables

### Backend (AgentCore Runtime)

| Variable | Default | Description |
|----------|---------|-------------|
| `LAKE_MCP_URL` | `https://mcp.lake.com/mcp` | MCP server endpoint |
| `LAKE_MEMORY_ID` | `LakeAgentMemory-dnArv78ZXB` | AgentCore memory resource ID |
| `BEDROCK_MODEL_ID` | `us.anthropic.claude-haiku-4-5-20251001-v1:0` | Bedrock model ID |
| `AWS_DEFAULT_REGION` | `us-east-1` | AWS region |
| `LOG_LEVEL` | `INFO` | Logging level |

### Frontend (ECS)

| Variable | Default | Description |
|----------|---------|-------------|
| `AGENTCORE_RUNTIME_ARN` | *(required)* | AgentCore Runtime ARN |
| `AWS_DEFAULT_REGION` | `us-east-1` | AWS region |
| `LOG_LEVEL` | `INFO` | Logging level |

## MCP Tools

The agent has access to Lake's MCP server with these tools:

1. **`search_properties`** - Search by city + dates; optional: adults, children, pets, infants, radius (km), limit
2. **`get_more_properties`** - Paginate search results
3. **`get_property_details`** - Full property details by propertyId or slug (amenities, policies, pricing, images)
4. **`book_property`** - Generate booking link by propertyId

## Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for the full deployment guide.

**Phased deploy order:** vpc-stack -> app-stack -> frontend image -> backend image -> cicd-stack

### Quick Deploy

```bash
# Phase 1: VPC
aws cloudformation deploy --template-file infrastructure/vpc-stack.yaml \
  --stack-name lake-poc-vpc \
  --parameter-overrides ProjectName=lake Environment=poc VpcCidr=10.142.16.0/20 \
  --capabilities CAPABILITY_NAMED_IAM --region us-east-1

# Phase 2: App
aws cloudformation deploy --template-file infrastructure/app-stack.yaml \
  --stack-name lake-poc-app \
  --parameter-overrides ProjectName=lake Environment=poc VPCStackName=lake-poc-vpc \
  --capabilities CAPABILITY_NAMED_IAM --region us-east-1
```

## Monitoring

```bash
# Frontend logs
aws logs tail /ecs/lake-poc-frontend --region us-east-1 --follow

# Backend logs
aws logs tail /aws/agentcore/lake-poc-backend --region us-east-1 --follow

# Health check
curl http://<ALB_DNS>/health
```

## Documentation

- [DEPLOYMENT.md](./DEPLOYMENT.md) - Full deployment guide
- [AGENTCORE_README.md](./AGENTCORE_README.md) - AgentCore implementation details
- [AGENTCORE_API_REFERENCE.md](./AGENTCORE_API_REFERENCE.md) - API invocation reference
- [AWS-NAMING-CONVENTION.md](./AWS-NAMING-CONVENTION.md) - AWS naming standards
- [WORKPLAN.md](./WORKPLAN.md) - Deployment phases workplan

## Security

- ALB in public subnets (internet-facing)
- ECS tasks and AgentCore Runtime in private subnets
- NAT Gateway for outbound internet access
- IAM roles with least privilege
- No hardcoded credentials (IAM roles for AWS service access)

## Cost (Low Traffic Estimate)

| Resource | Monthly |
|----------|---------|
| VPC/Networking (NAT GW) | ~$32 |
| ECS Fargate (1 task) | ~$15 |
| ALB | ~$20 |
| AgentCore Runtime | ~$2-5 |
| CloudWatch Logs | ~$1-3 |
| **Total** | **~$70-75** |
