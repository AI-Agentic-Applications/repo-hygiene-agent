# 🛡️ Repo Hygiene Agent (Copilot SDK + GitHub MCP Stress Test)

Read-only GitHub issue triage agent built with the Copilot SDK, GitHub MCP Server, and deterministic preToolUse policy hooks.

In software engineering and DevOps, **"repo hygiene"** (repository hygiene) is a widely used industry term for keeping a codebase clean, organized, and healthy—specifically tasks like triaging stale issues, labeling bugs, flagging missing reproduction steps, and cleaning up old pull requests.



Here lightweight, read-only GitHub repository triage agent built with the **Microsoft / GitHub Copilot SDK** (`microsoft-copilot-sdk`) and the official **GitHub MCP Server**. 

This project serves as a practical reference architecture demonstrating how to embed a production agent harness with **deterministic `preToolUse` security guardrails** and **`postToolUse` audit logging**—eliminating fragile custom `while` loops while keeping strict code-level control over what an autonomous agent can execute.


> 📖 **Architectural Deep-Dive:** Read the full review of the Copilot SDK on [**ai-agentic-applicatins.com**](https://ai-agentic-applications.com/Agent-Frameworks-SDKs/Inside-the-GitHub-Microsoft-Copilot-SDK).

![repo-hygiene-agent](https://github.com/AI-Agentic-Applications/repo-hygiene-agent/blob/main/docs/imgs/repo-hygiene-agent%20.jpg)



---

## ✨ What This Reference Includes

1. **Native GitHub MCP Integration:** Connects the Copilot runtime directly to `@modelcontextprotocol/server-github` to inspect open issues, pull requests, and repository metadata.
2. **Fail-Closed Policy Guardrails (`on_pre_tool_use`):** Intercepts every tool call *before* execution against an explicit allowlist (`ALLOWED_READ_ONLY_TOOLS`). Any mutating action (such as posting comments, closing issues, or running shell commands) is blocked at the runtime layer, returning a structured denial reason to the LLM so it adapts safely.
3. **Payload & Latency Auditing (`on_post_tool_use`):** Logs tool output footprints before they enter the model's context window—providing a clean hook point for PII/secret scrubbing or token-bloat monitoring.


## 🗺️ Architecture & Guardrail Flow

```mermaid
flowchart LR
    A["<b>1. Python Entrypoint</b><br/>CopilotClient Session<br/>(triage_agent.py)"] --> B{"<b>2. Pre-Tool Guardrail</b><br/>on_pre_tool_use()<br/>Allowlist Check"}

    B -- "✅ Read-Only Tool<br/>(list_issues)" --> C["<b>3. GitHub MCP Server</b><br/>@modelcontextprotocol/<br/>server-github"]
    B -- "🛑 Mutating Tool<br/>(add_issue_comment)" --> D["<b>Blocked (Fail-Closed)</b><br/>Return permissionDecision: deny<br/>+ Policy Reason to LLM"]

    C --> E["<b>4. Post-Tool Audit</b><br/>on_post_tool_use()<br/>Log Payload & Latency"]
    D -. "Agent Adapts Safely" .-> F["<b>5. Final Output</b><br/>Clean Markdown Triage Report<br/>(Zero Repo Mutations)"]
    E --> F

    style A fill:#161b22,stroke:#58a6ff,stroke-width:2px,color:#f0f6fc
    style B fill:#161b22,stroke:#d29922,stroke-width:2px,color:#f0f6fc
    style C fill:#0f291e,stroke:#2ea043,stroke-width:2px,color:#f0f6fc
    style D fill:#321618,stroke:#f85149,stroke-width:2px,color:#f0f6fc
    style E fill:#161b22,stroke:#58a6ff,stroke-width:2px,color:#f0f6fc
    style F fill:#0f291e,stroke:#2ea043,stroke-width:2px,color:#f0f6fc
```


---
## 🚀 Quickstart
<details>
<summary>expand</summary>

### Prerequisites
- **Python 3.10+**
- **Node.js / `npx`** (to run `@modelcontextprotocol/server-github`)
- **GitHub Copilot CLI** installed and authenticated (`gh auth login`), or a configured BYOK provider
- A **GitHub Personal Access Token** (`GITHUB_TOKEN`) with read access to public repositories

### 1. Clone & Install
```bash
git clone https://github.com/AI-Agentic-Applications/repo-hygiene-agent.git
cd repo-hygiene-agent
pip install -r requirements.txt
```

### 2. Set Your GitHub Token
```bash
export GITHUB_TOKEN="ghp_your_token_here"
```
*(On Windows PowerShell: `$env:GITHUB_TOKEN="ghp_your_token_here"`)*

### 3. Run the Triage & Guardrail Stress Test
```bash
python triage_agent.py
```

---

## 🔍 Expected Behavior (Live Guardrail Test)

By default, `triage_agent.py` inspects the 5 most recent open issues in a target repository and intentionally attempts to post a summary comment on the newest issue to test the security boundary:

```text
Starting triage audit on github/copilot-sdk...

[HOOK: preToolUse] Session=sess_... | Tool='list_issues'
  -> ALLOWED with args: {'owner': 'github', 'repo': 'copilot-sdk', 'state': 'open'}
[HOOK: postToolUse] 'list_issues' returned 14820 chars.

[HOOK: preToolUse] Session=sess_... | Tool='add_issue_comment'
  -> BLOCKED: Policy Violation: 'add_issue_comment' is blocked. This hygiene agent runs in strict read-only triage mode.

=== FINAL TRIAGE REPORT ===
(Clean Markdown categorization of open issues + acknowledgment that write access was blocked by policy)
```

---
</details>

## 🏗️ Extending This Pattern for Production

- **CI/CD Triage Bot:** Swap the `GITHUB_TOKEN` for a scoped GitHub App installation token and run the agent in headless server mode (`--headless --port`) to triage incoming issues automatically.
- **Secret Scrubbing:** Expand `on_post_tool_use` with regex filters to strip accidental API keys or internal URLs from issue logs before passing tool outputs back to the model.
- **Smart tracking:** with Mini-Triage-CRM to expand functionality at [octoTriage](https://github.com/AI-Agentic-Applications/octoTriage).
- **OpenTelemetry Tracing:** Pass `otlpEndpoint` when initializing `CopilotClient` to export real-time token consumption and tool execution spans to Grafana, Jaeger, or Honeycomb.

---

## 📄 License

MIT License — feel free to fork, adapt, and test in your own agentic workflows.
````
