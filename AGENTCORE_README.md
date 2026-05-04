# Lake AI - AgentCore Implementation

This backend uses AWS Bedrock AgentCore Runtime with the Strands Agents SDK to power a vacation property search assistant. The agent connects to Lake's MCP server for real-time property data.

## Architecture

```
Frontend (Streamlit on ECS Fargate)
  |
AWS Bedrock AgentCore Runtime (ARM64)
  |
Backend Container (Strands Agents SDK)
  |
  +-- Bedrock Model (claude-haiku-4-5)
  +-- MCP Server (lake.com/mcp) -- property search tools
  +-- AgentCore Memory (conversation persistence)
```

## Key Components

### Backend (`agentcore-be/`)

| File | Purpose |
|------|---------|
| `src/agentcore_agent.py` | AgentCore entry point - `@app.entrypoint` handler |
| `src/lake/core.py` | `create_lake_agent()` - wires Bedrock model + MCP client + memory |
| `src/lake/prompts.py` | System prompt - brand voice, tool docs, error handling scripts |
| `src/utils/config.py` | `settings` singleton (pydantic-settings, reads env vars) |
| `src/utils/logger.py` | Structured logging with emoji prefixes |
| `Dockerfile` | ARM64 container for AgentCore Runtime |

### Frontend (`ui-frontend/`)

| File | Purpose |
|------|---------|
| `src/app.py` | Streamlit UI - calls `boto3.client('bedrock-agentcore').invoke_agent_runtime()` |
| `src/utils/config.py` | `FrontendSettings` - requires `AGENTCORE_RUNTIME_ARN` |
| `Dockerfile` | Container for ECS Fargate |

### Infrastructure (`infrastructure/`)

| File | Purpose |
|------|---------|
| `vpc-stack.yaml` | VPC, subnets, NAT gateway, routing |
| `app-stack.yaml` | ALB, ECS cluster, ECR, IAM, security groups |

## ARM64 Requirement

**Amazon Bedrock AgentCore requires ARM64 architecture for all deployed agents.**

```bash
docker buildx build --platform linux/arm64 -t lake-backend:arm64 agentcore-be/
```

## Agent Design

The agent uses:
- **Strands Agents SDK** for agent orchestration
- **MCP Client** (`streamable_http_client`) connecting to Lake's property search MCP server
- **MCPResultEnhancer hook** that injects `structuredContent` from MCP responses into tool results so the model sees actual property data (not just summaries)
- **AgentCore Memory** for conversation persistence across sessions
- **Cached BedrockModel** singleton to avoid cold-start overhead

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LAKE_MCP_URL` | `https://mcp.lake.com/mcp` | MCP server endpoint |
| `LAKE_MEMORY_ID` | `LakeAgentMemory-dnArv78ZXB` | AgentCore memory resource ID |
| `BEDROCK_MODEL_ID` | `us.anthropic.claude-haiku-4-5-20251001-v1:0` | Bedrock model |
| `AWS_DEFAULT_REGION` | `us-east-1` | AWS region |
| `LOG_LEVEL` | `INFO` | Logging level |

## Deployment

### Build and Push Backend (ARM64)

```bash
cd agentcore-be

# Build
BUILD_ID=$(git rev-parse --short HEAD)-$(date +%Y%m%d%H%M%S)
docker buildx build --platform linux/arm64 -t <ECR_URI>:${BUILD_ID} .
docker push <ECR_URI>:${BUILD_ID}
```

### Create/Update AgentCore Runtime

Via AWS Console:
1. Navigate to Bedrock -> AgentCore -> Runtimes
2. Create/update runtime with ARM64 image, execution role, ports 8080/8000
3. Copy Runtime ARN for frontend configuration

Or use the deployment script:
```bash
./deploy-agentcore-runtime.sh
```

## IAM Roles

**AgentCore Runtime Role:**
- Trust policy: `bedrock-agentcore.amazonaws.com`
- Permissions: Bedrock model access, CloudWatch logs, ECR pull

**ECS Task Role (Frontend):**
- Permissions: `bedrock-agentcore:InvokeAgentRuntime` on the runtime ARN

## Monitoring

```bash
# Backend logs
aws logs tail /aws/agentcore/lake-poc-backend --region us-east-1 --follow
```

## Key Differences from Standard Lambda/ECS Backend

1. **Framework**: Strands Agents SDK (not FastAPI or Flask)
2. **Architecture**: ARM64 required for AgentCore compatibility
3. **Data Source**: MCP server (not S3/RDS) - all property data comes from Lake's external MCP API
4. **Deployment**: AgentCore Runtime managed by AWS Bedrock (not Lambda or ECS)

## References

- [AWS Bedrock AgentCore Documentation](https://docs.aws.amazon.com/bedrock/)
- [Strands Agents SDK](https://github.com/strands-ai/strands)
