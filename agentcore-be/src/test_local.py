"""
Local test script -- verifies MCP connection and tool usage without AgentCore Runtime.

Usage:
    cd agentcore-be
    PYTHONPATH=src python src/test_local.py
    PYTHONPATH=src python src/test_local.py "Show me properties in Big Bear for 6 guests"
"""

import sys
from lake.core import create_lake_agent
from utils.logger import setup_logger

logger = setup_logger("LocalTest")

TEST_QUERIES = [
    "Show me properties in Lake Como for 4 people",
]


def main():
    query = TEST_QUERIES[0] if len(sys.argv) < 2 else " ".join(sys.argv[1:])

    logger.info(f"[TEST] Query: {query}")
    logger.info("=" * 60)

    try:
        with create_lake_agent(session_id="local-test") as agent:
            logger.info("[TEST] Agent created successfully with MCP tools")
            logger.info("[TEST] Sending query to agent...")

            response = agent(query)

            # Extract text
            if hasattr(response, 'message') and 'content' in response.message:
                content = response.message['content']
                for block in content:
                    if 'text' in block:
                        print("\n" + "=" * 60)
                        print("AGENT RESPONSE:")
                        print("=" * 60)
                        print(block['text'])
            else:
                print(f"\nRaw response: {response}")

    except Exception as e:
        logger.error(f"[TEST] Failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
