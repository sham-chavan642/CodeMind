"""Public research-agent API backed by the generic evidence-first engine."""

from typing import Any, Dict, Generator

from .research_engine import run_generic_research, stream_generic_research
from .tools.competitor_search import competitor_profile_search, compare_competitors
from .tools.database_tool import query_competitor_database, save_competitor_snapshot
from .tools.patents_tool import search_patents
from .tools.research_papers_tool import search_research_papers
from .tools.change_detection_tool import detect_competitor_changes
from .tools.prioritization_engine import prioritize_intelligence
from .tools.web_search import tavily_search, scrape_webpage_content


def execute_tool(tool_name: str, tool_input: Dict[str, Any]) -> Any:
    tools = {
        "tavily_search": tavily_search,
        "scrape_webpage_content": scrape_webpage_content,
        "competitor_profile_search": competitor_profile_search,
        "compare_competitors": compare_competitors,
        "query_competitor_database": query_competitor_database,
        "save_competitor_snapshot": save_competitor_snapshot,
        "search_patents": search_patents,
        "search_research_papers": search_research_papers,
        "detect_competitor_changes": detect_competitor_changes,
        "prioritize_intelligence": prioritize_intelligence,
    }
    tool = tools.get(tool_name)
    if not tool:
        return {"status": "error", "error": f"Tool '{tool_name}' is not recognized."}
    try:
        return tool(**tool_input)
    except Exception as exc:
        return {"status": "error", "error": f"Tool '{tool_name}' failed: {exc}"}


def run_research_agent(user_goal: str, max_iterations: int = 8, context: str = "") -> Dict[str, Any]:
    return run_generic_research(user_goal, max_iterations=max_iterations, context=context)


def stream_research_agent(user_goal: str, max_iterations: int = 8, context: str = "") -> Generator[Dict[str, Any], None, None]:
    yield from stream_generic_research(user_goal, max_iterations=max_iterations, context=context)
