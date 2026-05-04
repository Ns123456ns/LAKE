# AgentCore Invocation - API Reference

## boto3 Client and Method

```python
import boto3
import json

# Initialize client
client = boto3.client('bedrock-agentcore', region_name='us-east-1')

# Invoke AgentCore Runtime
response = client.invoke_agent_runtime(
    agentRuntimeArn='arn:aws:bedrock-agentcore:us-east-1:<ACCOUNT_ID>:runtime/<RUNTIME_ID>',
    payload=json.dumps({"prompt": "Show me properties in Lake Como"}).encode('utf-8'),
    runtimeSessionId='unique-session-id',
    contentType='application/json',
    accept='application/json'
)

# Parse response
response_body = json.loads(response['response'].read().decode('utf-8'))
result = response_body.get('result', '')
```

## Common Mistakes

### Service Name
```python
# WRONG
client = boto3.client('bedrock-agentcore-runtime')

# CORRECT
client = boto3.client('bedrock-agentcore')
```

### Method Name
```python
# WRONG
response = client.invoke_runtime(...)

# CORRECT
response = client.invoke_agent_runtime(...)
```

### Parameters
```python
# CORRECT - use payload + runtimeSessionId
response = client.invoke_agent_runtime(
    agentRuntimeArn=arn,
    payload=json.dumps({"prompt": query}).encode('utf-8'),
    runtimeSessionId=session_id,
    contentType='application/json',
    accept='application/json'
)
```

## Full Working Example

```python
import json
import uuid
import boto3

AGENTCORE_RUNTIME_ARN = "arn:aws:bedrock-agentcore:us-east-1:<ACCOUNT_ID>:runtime/<RUNTIME_ID>"
AWS_REGION = "us-east-1"

client = boto3.client('bedrock-agentcore', region_name=AWS_REGION)

def invoke_agent(query: str, session_id: str = None) -> str:
    """Invoke the Lake AI Concierge agent."""
    if not session_id:
        session_id = str(uuid.uuid4())

    payload = json.dumps({"prompt": query}).encode('utf-8')

    response = client.invoke_agent_runtime(
        agentRuntimeArn=AGENTCORE_RUNTIME_ARN,
        payload=payload,
        runtimeSessionId=session_id,
        contentType='application/json',
        accept='application/json'
    )

    response_body = json.loads(response['response'].read().decode('utf-8'))
    return response_body.get('result', '')

# Usage
result = invoke_agent("Find me a vacation home in Lake Como for 4 people")
print(result)
```

## Available Methods

Key methods on `bedrock-agentcore` client:
- `invoke_agent_runtime` - Invoke the AgentCore runtime
- `stop_runtime_session` - Stop a runtime session

## Testing from CLI

```bash
aws bedrock-agentcore invoke-agent-runtime \
  --agent-runtime-arn arn:aws:bedrock-agentcore:us-east-1:<ACCOUNT_ID>:runtime/<RUNTIME_ID> \
  --payload '{"prompt": "Show me properties in London"}' \
  --runtime-session-id "test-session-123" \
  --content-type "application/json" \
  --accept "application/json" \
  --region us-east-1
```

## Required IAM Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock-agentcore:InvokeAgentRuntime"
      ],
      "Resource": "arn:aws:bedrock-agentcore:us-east-1:<ACCOUNT_ID>:runtime/*"
    }
  ]
}
```
