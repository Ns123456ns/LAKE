import time
from contextlib import contextmanager
from typing import Any, Optional

from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient
from strands.hooks import HookProvider, HookRegistry, BeforeToolCallEvent, AfterToolCallEvent
from mcp.client.streamable_http import streamable_http_client
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

from utils.logger import setup_logger
from utils.config import settings
from .prompts import get_system_prompt

logger = setup_logger(__name__)


class MCPResultEnhancer(HookProvider):
    """Logs tool calls and injects structuredContent into tool results.

    The Lake MCP server returns property data in `structuredContent`, but the
    Bedrock model formatter only reads the `content` blocks. Without this hook
    the model sees "Found 10 properties..." with zero actual data and hallucinates.

    This hook intercepts AfterToolCallEvent and appends the structuredContent
    as a JSON content block so the model receives the real property data.
    """

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeToolCallEvent, self.on_before_tool)
        registry.add_callback(AfterToolCallEvent, self.on_after_tool)

    def on_before_tool(self, event: BeforeToolCallEvent) -> None:
        tool_name = event.selected_tool.tool_name if event.selected_tool else "unknown"
        tool_input = event.tool_use.get("input") if event.tool_use else None
        logger.info(f"[TOOL CALL START] {tool_name}")
        if tool_input:
            logger.info(f"[TOOL INPUT] {tool_input}")
        self._start_time = time.time()

    def on_after_tool(self, event: AfterToolCallEvent) -> None:
        tool_name = event.selected_tool.tool_name if event.selected_tool else "unknown"
        duration = time.time() - getattr(self, '_start_time', time.time())
        logger.info(f"[TOOL CALL END] {tool_name} ({duration:.2f}s)")

        result = event.result
        structured = result.get("structuredContent")
        if not structured:
            return

        # Inject structuredContent as a JSON content block so the Bedrock
        # model can see the actual property data (not just the text summary).
        result["content"].append({"json": structured})
        event.result = result
        logger.info(f"[TOOL RESULT] Injected structuredContent into tool result for {tool_name}")

_CACHED_MODEL: Optional[BedrockModel] = None

def get_bedrock_model(model_id: str, region_name: str) -> BedrockModel:
    """Returns a cached BedrockModel instance."""
    global _CACHED_MODEL
    if _CACHED_MODEL is None:
        logger.info(f"Initializing Bedrock Model: {model_id} (once)")
        _CACHED_MODEL = BedrockModel(
            model_id=model_id,
            temperature=0.0,
            region_name=region_name
        )
    return _CACHED_MODEL


@contextmanager
def create_lake_agent(session_id: str = "test", actor_id: str = "guest_user", system_prompt: str | None = None):
    """
    Creates a configured Lake AI Agent with proper MCP lifecycle management.

    Must be used as a context manager to ensure the MCP connection is
    established before the agent runs and cleaned up afterwards:

        with create_lake_agent(session_id) as agent:
            response = agent("search query")
    """
    logger.info(f"[MCP] Connecting to MCP Server at: {settings.lake_mcp_url}")

    mcp_client = MCPClient(
        lambda: streamable_http_client(url=settings.lake_mcp_url),
        startup_timeout=10
    )

    with mcp_client:
        tools = mcp_client.list_tools_sync()
        tool_names = [t.tool_name for t in tools]
        logger.info(f"[MCP] Tools loaded: {tool_names}")

        if not tool_names:
            logger.error("[MCP] ERROR: No MCP tools loaded -- agent will have no tool access!")

        session_manager = None
        if not settings.lake_memory_id:
            logger.warning("[MEMORY] LAKE_MEMORY_ID is not set -- memory disabled.")
        else:
            try:
                logger.info(f"[MEMORY] Enabling Memory ({settings.lake_memory_id}) for session: {session_id}")
                config = AgentCoreMemoryConfig(
                    memory_id=settings.lake_memory_id,
                    session_id=session_id,
                    actor_id=actor_id
                )
                session_manager = AgentCoreMemorySessionManager(
                    agentcore_memory_config=config,
                    region_name=settings.aws_default_region
                )
            except Exception as e:
                logger.warning(f"[MEMORY] Init failed (will run without memory): {e}")

        model = get_bedrock_model(settings.bedrock_model_id, settings.aws_default_region)

        agent_kwargs = dict(
            model=model,
            system_prompt=system_prompt or get_system_prompt(),
            tools=tools,
            hooks=[MCPResultEnhancer()],
        )
        if session_manager is not None:
            agent_kwargs["session_manager"] = session_manager

        agent = Agent(**agent_kwargs)

        yield agent
