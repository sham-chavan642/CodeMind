from typing import TypedDict, List, Dict, Any, Optional


class ResearchStep(TypedDict):
    step_number: int
    thought: str
    action: str
    tool_name: Optional[str]
    tool_input: Optional[Dict[str, Any]]
    observation: Optional[str]
    status: str  # "thinking", "acting", "observed", "completed"


class AgentState(TypedDict):
    """
    Agent state tracking for the ReAct Research & Competitor Tracking agent.
    Maintains the user research goal, message history, tool observations,
    reasoning steps, structured competitor data, patent findings, research papers,
    historical change deltas, prioritized insights, and final answer.
    """
    user_goal: str
    messages: List[Any]
    observations: List[Dict[str, Any]]
    research_steps: List[Dict[str, Any]]
    competitor_data: Dict[str, Any]
    patent_findings: List[Dict[str, Any]]
    research_papers: List[Dict[str, Any]]
    change_delta: Dict[str, Any]
    prioritized_insights: List[Dict[str, Any]]
    recommendations: List[str]
    final_answer: str
    task_completed: bool
    iteration_count: int
    max_iterations: int
    current_competitor: Optional[str]
    target_competitors: List[str]
    monitor_mode: bool
    intent: Dict[str, Any]
    search_queries: List[str]
    source_records: List[Dict[str, Any]]
    verified_findings: List[Dict[str, Any]]
    retrieved_urls: List[str]
    verification_notes: List[str]
    business_context: Dict[str, Any]
    business_dashboard: Dict[str, Any]
    agent_pipeline: List[Dict[str, Any]]
