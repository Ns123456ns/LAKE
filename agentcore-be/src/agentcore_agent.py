"""
AgentCore Backend Entry Point.

This script is the main executable when deployed to AWS AgentCore Runtime.
It handles incoming requests, invokes the agent, and returns the response.
"""

import time
from typing import Dict, Any

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from lake.core import create_lake_agent
from orchestrator.prompts.loader import PromptLibrary
from utils.logger import setup_logger

logger = setup_logger("AgentCore")

app = BedrockAgentCoreApp()


def extract_response_text(agent_response: Any) -> str:
    """
    Extracts the pure text content from the Strands Agent result object.

    Args:
        agent_response (Any): The result object returned by the agent.

    Returns:
        str: The extracted text message.
    """
    try:
        if hasattr(agent_response, 'message') and 'content' in agent_response.message:
            content = agent_response.message['content']
            if isinstance(content, list) and len(content) > 0:
                return content[0].get('text', str(agent_response))
        
        return str(agent_response)
        
    except Exception as e:
        logger.warning(f"Failed to parse AgentResult object: {e}")
        return str(agent_response)


@app.entrypoint
def invoke(payload: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handles the invocation from AWS Bedrock AgentCore Runtime.

    Args:
        payload (Dict[str, Any]): The input payload containing the prompt.
        context (Any): The execution context provided by AgentCore.

    Returns:
        Dict[str, Any]: A dictionary containing the 'result' key with the agent's response.
    """
    start_time = time.time()
    
    session_id = payload.get("sessionID") or getattr(context, 'session_id', 'default-session')
    actor_id = payload.get("userScope") or payload.get("userID") or "guest_user"
    stage = payload.get("stage", "Discover")
    query = payload.get("prompt", "")
    if not query:
        query = payload.get("message", "")

    logger.info(f"=== REQUEST START === Session: {session_id}")

    try:
        system_prompt = PromptLibrary().build_system_prompt(stage)
        with create_lake_agent(session_id=session_id, actor_id=actor_id, system_prompt=system_prompt) as agent:
            raw_response = agent(query)

            final_text = extract_response_text(raw_response)

            runtime_ms = round((time.time() - start_time) * 1000, 2)
            logger.info(f"=== REQUEST END === Runtime: {runtime_ms}ms")

            return {"result": final_text}

    except Exception as e:
        logger.error(f"Agent Execution Error: {str(e)}", exc_info=True)
        return {
            "result": "I apologize, but I encountered a technical issue while searching for properties. Please try again."
        }


if __name__ == "__main__":
    logger.info("Starting Lake AI Backend Service...")
    app.run()