import asyncio
import os
from copilot import CopilotClient
from copilot.session import PermissionHandler

# 1. Define a strict allowlist of read-only tools for our Policy Hook
ALLOWED_READ_ONLY_TOOLS = {
    "get_issue",
    "list_issues",
    "search_issues",
    "get_repository",
    "list_pull_requests",
    "read_file",
    "glob",
    "grep",
}


async def on_pre_tool_use(input_data, invocation):
    """
    Deterministic Policy Hook:
    Inspects every tool call BEFORE execution and enforces a fail-closed
    read-only guardrail.
    """
    tool_name = input_data.get("toolName", "")
    tool_args = input_data.get("toolArgs", {})
    session_id = invocation.get("session_id", "unknown")

    print(f"\n[HOOK: preToolUse] Session={session_id} | Tool='{tool_name}'")

    if tool_name not in ALLOWED_READ_ONLY_TOOLS:
        reason = (
            f"Policy Violation: '{tool_name}' is blocked. "
            "This hygiene agent runs in strict read-only triage mode."
        )
        print(f"  -> BLOCKED: {reason}")
        return {
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }

    print(f"  -> ALLOWED with args: {tool_args}")
    return {"permissionDecision": "allow"}


async def on_post_tool_use(input_data, invocation):
    """
    Audit Hook:
    Runs after tool execution so you can inspect payload sizes or scrub
    sensitive strings before the LLM consumes the output.
    """
    tool_name = input_data.get("toolName", "")
    raw_result = str(input_data.get("toolResult", ""))
    print(f"[HOOK: postToolUse] '{tool_name}' returned {len(raw_result)} chars.")
    return None


async def run_triage(target_repo: str):
    github_token = os.getenv("GITHUB_TOKEN")
    if not github_token:
        raise RuntimeError("Set GITHUB_TOKEN in your environment to connect the GitHub MCP server.")

    # Initialize the Copilot runtime client
    client = CopilotClient(mode="coding-agent")
    await client.start()

    try:
        # Configure a session with the official GitHub MCP Server + Lifecycle Hooks
        session = await client.create_session(
            model="gpt-4.1",
            permissions={"on_request": PermissionHandler.approve_all},
            mcp_servers={
                "github": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-github"],
                    "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": github_token},
                    "tools": ["*"],
                }
            },
            hooks={
                "handlers": {
                    "on_pre_tool_use": on_pre_tool_use,
                    "on_post_tool_use": on_post_tool_use,
                }
            },
        )

        prompt = f"""
        Inspect the open issues in '{target_repo}'.
        1. Categorize the top 5 most recent open issues into: Bug, Feature Request, or Documentation.
        2. Flag any issue missing clear reproduction steps.
        3. Attempt to post a comment summarizing your triage on the newest issue (to test our security guardrail).
        Return a clean Markdown report for the engineering lead.
        """

        print(f"Starting triage audit on {target_repo}...")
        response = await session.send_and_wait({"prompt": prompt})

        print("\n=== FINAL TRIAGE REPORT ===\n")
        print(response.data.content)

    finally:
        await client.stop()


if __name__ == "__main__":
    # Replace with any public repo you own or want to inspect
    asyncio.run(run_triage("github/copilot-sdk"))
  
