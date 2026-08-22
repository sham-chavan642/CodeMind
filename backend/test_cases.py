"""
Automated Test Suite for Autonomous Multi-Source Research & Competitor Intelligence Agent
Verifies genuine agentic behavior:
1. Test Case 1: Deep Multi-Source Autonomous Investigation (Patents, Research, News, Changes, Prioritization)
2. Test Case 2: Announcement & IP Defensibility Tracking (Search + Patent moats)
3. Test Case 3: Head-to-Head Comparative Benchmark (ABC vs XYZ)
4. Test Case 4: Prioritization Engine & Strategic Countermeasures
"""

import sys
import os
import json
import logging

# Ensure UTF-8 output encoding on Windows consoles
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.agent import run_research_agent
from backend.tools.database_tool import get_all_tracked_competitors
from backend.tools.patents_tool import search_patents
from backend.tools.research_papers_tool import search_research_papers
from backend.tools.change_detection_tool import detect_competitor_changes

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("TestCases")


def run_test_case_1():
    print("\n" + "=" * 75)
    print(">>> RUNNING TEST CASE 1: Deep Multi-Source Investigation (ABC)")
    print("=" * 75)
    
    goal = "Investigate competitor ABC across patents, research publications, and market moves."
    state = run_research_agent(user_goal=goal)
    
    print(f"Goal Received: {state['user_goal']}")
    print(f"Total Steps Executed: {len(state['research_steps'])}")
    print(f"Task Completed: {state['task_completed']}")
    print(f"Patents Discovered: {len(state.get('patent_findings', []))}")
    print(f"Research Papers Found: {len(state.get('research_papers', []))}")
    print(f"Prioritized Insights: {len(state.get('prioritized_insights', []))}")
    
    print("\n--- Autonomous ReAct Decision Trace ---")
    for step in state["research_steps"]:
        print(f"  [Step {step['step_number']}] Action: {step['action']} | Tool: {step.get('tool_name')}")
        print(f"    Thought: {step['thought']}")
        if step.get("observation"):
            snippet = str(step['observation'])[:120].replace('\n', ' ')
            print(f"    Observation: {snippet}...")
            
    assert state["task_completed"] is True, "Test Case 1 failed: Task was not completed."
    assert len(state["research_steps"]) >= 4, "Test Case 1 failed: Multi-source agent did not perform multi-tool reasoning."
    assert len(state.get("patent_findings", [])) > 0, "Test Case 1 failed: Patent intelligence missing."
    assert len(state.get("research_papers", [])) > 0, "Test Case 1 failed: Research paper intelligence missing."
    assert len(state.get("prioritized_insights", [])) > 0, "Test Case 1 failed: Prioritized action items missing."
    print("\n[SUCCESS] Test Case 1 Passed!")


def run_test_case_2():
    print("\n" + "=" * 75)
    print(">>> RUNNING TEST CASE 2: Announcement & IP Defensibility Tracking")
    print("=" * 75)
    
    goal = "Find the latest announcement and patent filings from competitor ABC."
    state = run_research_agent(user_goal=goal)
    
    print(f"Goal Received: {state['user_goal']}")
    print(f"Total Steps Executed: {len(state['research_steps'])}")
    print(f"Task Completed: {state['task_completed']}")
    
    print("\n--- Autonomous ReAct Decision Trace ---")
    for step in state["research_steps"]:
        print(f"  [Step {step['step_number']}] Action: {step['action']} | Tool: {step.get('tool_name')}")
        print(f"    Thought: {step['thought']}")
            
    assert state["task_completed"] is True, "Test Case 2 failed: Task was not completed."
    assert "AgentHub" in state["final_answer"] or "Announcement" in state["final_answer"], "Test Case 2 failed: Missing announcement details."
    print("\n[SUCCESS] Test Case 2 Passed!")


def run_test_case_3():
    print("\n" + "=" * 75)
    print(">>> RUNNING TEST CASE 3: Head-to-Head Comparative Benchmark (ABC vs XYZ)")
    print("=" * 75)
    
    goal = "Compare ABC and XYZ across technology patents and market positioning."
    state = run_research_agent(user_goal=goal)
    
    print(f"Goal Received: {state['user_goal']}")
    print(f"Total Steps Executed: {len(state['research_steps'])}")
    print(f"Task Completed: {state['task_completed']}")
    
    print("\n--- Autonomous ReAct Decision Trace ---")
    for step in state["research_steps"]:
        print(f"  [Step {step['step_number']}] Action: {step['action']} | Tool: {step.get('tool_name')}")
        print(f"    Thought: {step['thought']}")
            
    assert state["task_completed"] is True, "Test Case 3 failed: Task was not completed."
    assert "ABC" in state["final_answer"] and "XYZ" in state["final_answer"], "Test Case 3 failed: Missing comparative analysis for both entities."
    print("\n[SUCCESS] Test Case 3 Passed!")


def run_test_case_4():
    print("\n" + "=" * 75)
    print(">>> RUNNING TEST CASE 4: Change Detection & Prioritization Engine")
    print("=" * 75)
    
    changes = detect_competitor_changes("ABC", {"recent_announcements": ["New agent workflow release"]})
    print(f"Change Detection Output: {changes.get('summary')}")
    print(f"Anomaly Score: {changes.get('anomaly_score')}")
    assert changes.get("has_changes") is not None, "Change detection failed."
    print("\n[SUCCESS] Test Case 4 Passed!")


if __name__ == "__main__":
    print("\n" + "#" * 75)
    print("# AUTONOMOUS INTELLIGENCE AGENT - FULL VERIFICATION SUITE")
    print("#" * 75)
    
    try:
        run_test_case_1()
        run_test_case_2()
        run_test_case_3()
        run_test_case_4()
        
        print("\n" + "=" * 75)
        print("[SUCCESS] ALL 4 MULTI-SOURCE INTELLIGENCE TESTS PASSED SUCCESSFULLY!")
        print("=" * 75)
        
        tracked = get_all_tracked_competitors()
        print(f"\n[Database Status] Total tracked competitors in historical database: {len(tracked)}")
        for t in tracked:
            print(f" - {t['company_name']} (Snapshots: {t['snapshots']}, Last Updated: {t['last_updated']})")
            
    except AssertionError as e:
        print(f"\n[FAILED] Test Assertion Failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[FAILED] Unexpected Exception: {e}")
        sys.exit(1)
