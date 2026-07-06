import os
import requests
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

TESTRAIL_URL = os.environ["TESTRAIL_URL"].rstrip("/")
TESTRAIL_USER = os.environ["TESTRAIL_USER"]
TESTRAIL_KEY = os.environ["TESTRAIL_KEY"]
PORT = int(os.environ.get("PORT", 8000))

API_BASE = f"{TESTRAIL_URL}/index.php?/api/v2"

mcp = FastMCP(
    "TestRail",
    host="0.0.0.0",
    port=PORT,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    ),
)


def _get(endpoint: str, extra: str = ""):
    url = f"{API_BASE}/{endpoint}{extra}"
    r = requests.get(
        url,
        auth=(TESTRAIL_USER, TESTRAIL_KEY),
        headers={"Content-Type": "application/json"},
        allow_redirects=False,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def _unwrap(data, key: str) -> list:
    if isinstance(data, dict):
        return data.get(key, [])
    return data


def _get_all(endpoint: str, key: str, extra: str = "") -> list:
    items: list = []
    offset = 0
    limit = 250
    while True:
        page = _get(endpoint, f"{extra}&limit={limit}&offset={offset}")
        if isinstance(page, list):
            items.extend(page)
            break
        batch = page.get(key, [])
        items.extend(batch)
        links = page.get("_links") or {}
        if not links.get("next") or len(batch) < limit:
            break
        offset += limit
        if offset > 100000:
            break
    return items


@mcp.tool()
def list_projects() -> list:
    """List all TestRail projects with their ids and names."""
    projects = _get_all("get_projects", "projects")
    return [
        {"id": p["id"], "name": p["name"], "is_completed": p.get("is_completed", False)}
        for p in projects
    ]


@mcp.tool()
def list_runs(project_id: int, include_completed: bool = True) -> list:
    """List test runs for a project. Set include_completed=False for active runs only."""
    extra = "" if include_completed else "&is_completed=0"
    runs = _get_all(f"get_runs/{project_id}", "runs", extra)
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "is_completed": r.get("is_completed", False),
            "passed": r.get("passed_count", 0),
            "failed": r.get("failed_count", 0),
            "blocked": r.get("blocked_count", 0),
            "retest": r.get("retest_count", 0),
            "untested": r.get("untested_count", 0),
        }
        for r in runs
    ]


@mcp.tool()
def get_run_summary(run_id: int) -> dict:
    """Get pass/fail/blocked counts and pass rate for a single test run."""
    r = _get(f"get_run/{run_id}")
    passed = r.get("passed_count", 0)
    failed = r.get("failed_count", 0)
    blocked = r.get("blocked_count", 0)
    retest = r.get("retest_count", 0)
    untested = r.get("untested_count", 0)
    total = passed + failed + blocked + retest + untested
    executed = passed + failed + blocked + retest
    pass_rate = round(passed / executed * 100, 1) if executed else 0.0
    return {
        "id": r["id"],
        "name": r["name"],
        "is_completed": r.get("is_completed", False),
        "total": total,
        "executed": executed,
        "passed": passed,
        "failed": failed,
        "blocked": blocked,
        "retest": retest,
        "untested": untested,
        "pass_rate_percent": pass_rate,
    }


@mcp.tool()
def get_results_for_run(run_id: int) -> list:
    """Get all test results for a run (paginated). status_id: 1=passed 2=blocked 3=untested 4=retest 5=failed."""
    results = _get_all(f"get_results_for_run/{run_id}", "results")
    return [
        {
            "test_id": r.get("test_id"),
            "status_id": r.get("status_id"),
            "comment": r.get("comment"),
            "elapsed": r.get("elapsed"),
            "created_on": r.get("created_on"),
        }
        for r in results
    ]


@mcp.tool()
def list_milestones(project_id: int) -> list:
    """List milestones for a project with due dates and completion state."""
    milestones = _get_all(f"get_milestones/{project_id}", "milestones")
    return [
        {
            "id": m["id"],
            "name": m["name"],
            "is_completed": m.get("is_completed", False),
            "due_on": m.get("due_on"),
        }
        for m in milestones
    ]


@mcp.tool()
def get_test_plan(plan_id: int) -> dict:
    """Get a test plan with its aggregated pass/fail counts and child run entries."""
    p = _get(f"get_plan/{plan_id}")
    return {
        "id": p["id"],
        "name": p["name"],
        "is_completed": p.get("is_completed", False),
        "passed": p.get("passed_count", 0),
        "failed": p.get("failed_count", 0),
        "blocked": p.get("blocked_count", 0),
        "untested": p.get("untested_count", 0),
        "entries": [
            {"name": e.get("name"), "run_ids": [run["id"] for run in e.get("runs", [])]}
            for e in p.get("entries", [])
        ],
    }


@mcp.tool()
def get_case(case_id: int) -> dict:
    """Get one test case with details. 'refs' holds linked references such as Jira issue keys."""
    c = _get(f"get_case/{case_id}")
    return {
        "id": c["id"],
        "title": c.get("title"),
        "refs": c.get("refs"),
        "section_id": c.get("section_id"),
        "suite_id": c.get("suite_id"),
        "priority_id": c.get("priority_id"),
        "type_id": c.get("type_id"),
        "created_on": c.get("created_on"),
        "updated_on": c.get("updated_on"),
    }


@mcp.tool()
def get_cases(project_id: int, suite_id: int | None = None) -> list:
    """List test cases for a project (paginated). Pass suite_id for multi-suite projects. 'refs' holds Jira issue keys."""
    extra = f"&suite_id={suite_id}" if suite_id is not None else ""
    cases = _get_all(f"get_cases/{project_id}", "cases", extra)
    return [
        {
            "id": c["id"],
            "title": c.get("title"),
            "refs": c.get("refs"),
            "section_id": c.get("section_id"),
            "priority_id": c.get("priority_id"),
            "type_id": c.get("type_id"),
        }
        for c in cases
    ]


if __name__ == "__main__":
    mcp.run(transport="streamable-http")