FROM public.ecr.aws/docker/library/python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV LAKE_MCP_URL="https://mcp.lake.com/mcp"
ENV LAKE_MEMORY_ID="LakeAgentMemory-dnArv78ZXB" 

EXPOSE 8080

CMD ["python", "agentcore_agent.py"]