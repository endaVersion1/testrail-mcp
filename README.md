# TestRail → Claude connector

Remote MCP server. Bridges Claude and TestRail. Deploys to Render.

## Tools exposed

- `list_projects` — all projects, ids and names
- `list_runs` — runs for a project, with counts
- `get_run_summary` — pass/fail/blocked counts and pass rate for one run
- `get_results_for_run` — individual test results
- `list_milestones` — milestones, due dates, completion
- `get_test_plan` — plan with aggregated counts and child runs

## Before you deploy

1. Create a **dedicated read-only TestRail user** (Administration > Users & Roles). Do not use your admin login.
2. Log in as that user. My Settings > API Keys > add key. Copy it.
3. Confirm the API is enabled: Administration > Site Settings > API > Enable API.

## Deploy to Render

1. Put these three files in a GitHub repo: `server.py`, `requirements.txt`, `render.yaml`.
2. Render dashboard > New > Blueprint. Point at the repo.
3. Render reads `render.yaml` and creates the service.
4. Set the three environment variables (marked `sync: false`, so you enter them by hand):
   - `TESTRAIL_URL` = `https://dotdigitalhub.testrail.io`
   - `TESTRAIL_USER` = the read-only user email
   - `TESTRAIL_KEY` = that user's API key
5. Deploy. Render gives a URL like `https://testrail-mcp.onrender.com`.
6. Your MCP endpoint is that URL plus `/mcp`:
   `https://testrail-mcp.onrender.com/mcp`

## Connect in Claude

1. Settings > Connectors > **Add custom connector**.
2. Name: `TestRail`. URL: your `/mcp` endpoint.
3. Add. Enable it in a chat via the **+** button > Connectors.

On Team or Enterprise plans an Owner must add it first, then members connect.

## Security note

No OAuth on this server. The URL is the only barrier. Anyone with the URL can read TestRail as the connector user. Two mitigations:

- Use the read-only user (done above). Caps the blast radius.
- Keep the URL private. Do not post it in chat or public repos.

Upgrade path if you need real access control: put the server behind OAuth (Auth0, or Render + an auth proxy). Ask when you reach that point.

## Render free tier caveat

Free services sleep after inactivity. First request after sleep takes ~30 seconds to wake. Fine for reports. Upgrade to paid if you need instant response.

## Cost

- Render free: £0, with the sleep caveat.
- Render starter: ~$7/month, no sleep.
- TestRail: your existing licence. No extra cost.
