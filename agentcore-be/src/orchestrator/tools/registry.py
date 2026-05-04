from __future__ import annotations

from dataclasses import dataclass

from orchestrator.models import Stage


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    source: str


KB_RETRIEVE = ToolDefinition("kb_retrieve", "bedrock_kb")
SEARCH_URL_BUILDER = ToolDefinition("search_url_builder", "lake_mcp")
QUERY_LAKE_API = ToolDefinition("query_lake_api", "lake_api")
SEARCH_PROPERTIES = ToolDefinition("search_properties", "lake_mcp")
GET_MORE_PROPERTIES = ToolDefinition("get_more_properties", "lake_mcp")
GET_PROPERTY_DETAILS = ToolDefinition("get_property_details", "lake_mcp")
BOOK_PROPERTY = ToolDefinition("book_property", "lake_mcp")
MCP_REVIEWS = ToolDefinition("mcp_reviews", "lake_mcp")
BUILD_ITINERARY = ToolDefinition("build_itinerary", "native")


def tools_for_stage(stage: Stage) -> list[ToolDefinition]:
    matrix = {
        Stage.WELCOME: [],
        Stage.DISCOVER: [KB_RETRIEVE, SEARCH_URL_BUILDER, QUERY_LAKE_API, SEARCH_PROPERTIES, GET_MORE_PROPERTIES],
        Stage.CONSIDER: [KB_RETRIEVE, SEARCH_PROPERTIES, GET_PROPERTY_DETAILS, BUILD_ITINERARY],
        Stage.COMPARE: [GET_PROPERTY_DETAILS, MCP_REVIEWS],
        Stage.RESERVE: [GET_PROPERTY_DETAILS, BOOK_PROPERTY],
    }
    return matrix[stage]

