from bedrock_agentcore.memory import MemoryClient


def setup_memory_resource(region_name="us-east-1"):
    client = MemoryClient(region_name=region_name)

    print("Creating Memory Resource in AWS...")
    try:
        memory = client.create_memory(
            name="LakeAgentMemory",
            description="Short-term context storage for Lake Concierge"
        )
        mem_id = memory.get('id')
        print("\nSUCCESS! Created Memory Resource.")
        print(f"MEMORY_ID: {mem_id}")
        print("\nSet this MEMORY_ID as LAKE_MEMORY_ID in your .env file or Dockerfile.")
        return mem_id
    except Exception as e:
        print(f"Error creating memory: {e}")


if __name__ == "__main__":
    setup_memory_resource()