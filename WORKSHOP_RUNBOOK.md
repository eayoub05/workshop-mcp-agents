# Workshop Runbook — AI Agents & MCP Servers
### Step-by-step instructions for running each project

---

## Pushing to GitHub — Baby Steps

### 1. Create a new repo on GitHub

1. Go to [github.com](https://github.com) → click **New repository**
2. Name it (e.g. `workshop-mcp-agents`)
3. Set visibility: Public or Private
4. **Do NOT** check "Add a README" or "Add .gitignore" — the repo must be empty
5. Click **Create repository**
6. Copy the repo URL shown (e.g. `https://github.com/your-username/workshop-mcp-agents.git`)

### 2. Initialize git locally (if not already a git repo)

```bash
cd C:/Users/Elie/Downloads/workshop-mcp-agents
git init
git branch -M main
```

### 3. Make sure .env is not tracked

```bash
git rm --cached .env 2>/dev/null || true
```

This removes `.env` from git's index if it was ever staged. The `.gitignore` will keep it out going forward.

### 4. Stage all files

```bash
git add .
```

Double-check what will be committed — confirm `.env` is NOT in the list:

```bash
git status
```

### 5. Commit

```bash
git commit -m "Initial commit — MCP agents workshop"
```

### 6. Connect to GitHub and push

```bash
git remote add origin https://github.com/your-username/workshop-mcp-agents.git
git push -u origin main
```

Replace the URL with your actual repo URL from step 1.

### 7. Verify

Open your repo on GitHub and confirm:
- All step folders are there
- `.env` is **not** visible in the file list
- `WORKSHOP_RUNBOOK.md` and `WORKSHOP_CONCEPTS.md` appear at the root

---

## What students should do when they clone it

```bash
git clone https://github.com/your-username/workshop-mcp-agents.git
cd workshop-mcp-agents
cp .env.example .env   # if you add an example file (see note below)
# then fill in their own API key in .env
```

> **Tip:** Create a `.env.example` file with placeholder values so students know what variables are needed:
> ```
> OPEN_AI_KEY="sk-proj-your-key-here"
> ```

---

## Prerequisites

Before starting, make sure the following are installed:
- Python 3.11+
- Node.js 18+
- `pip install mcp[cli] fastmcp gradio smolagents`
- `npm install -g @huggingface/tiny-agents`

Set up your PATH (Windows PowerShell, run once per session):
```powershell
$env:Path += ";C:\Users\Elie\AppData\Roaming\Python\Python313\Scripts"
```

Your `.env` file at the repo root must contain:
```
OPEN_AI_KEY="sk-proj-..."
```

---

## Step 1 — Weather MCP Server (FastMCP)

**What it is:** A standalone MCP server with a Tool, a Resource, and a Prompt.

**Requirements:**
```bash
pip install -r step1-weather-server/requirements.txt
```

**Run it:**
```bash
cd step1-weather-server
mcp dev server.py
```

**What happens:** The MCP Inspector opens in your browser at `http://localhost:5173`.

**What to show:**

1. Click **Tools** tab → select `get_weather` → enter a city name (e.g. `Paris`) → click Run
   - You get back a fake weather object with temperature, condition, humidity
2. Click **Resources** tab → select `weather://` → click Read
   - Returns the raw weather data as a resource (read-only, no side effects)
3. Click **Prompts** tab → select `weather_report` → enter a city → click Run
   - Returns a pre-built prompt template the model can use to write a weather report

**Key point to show:** Three different MCP primitives — Tool, Resource, Prompt — all in one server.

---

## Step 2 — Sentiment MCP Server (Gradio)

**What it is:** A Gradio web app that automatically exposes itself as an MCP server.

**Requirements:**
```bash
pip install -r step2-sentiment-server/requirements.txt
```

**Run it:**
```bash
cd step2-sentiment-server
python app.py
```

**What happens:**
- Gradio UI opens at `http://localhost:7860`
- MCP server is exposed at `http://localhost:7860/gradio_api/mcp/sse`

**What to show:**

1. Open `http://localhost:7860` in the browser
2. Type a sentence like "I love this workshop!" → click Submit
   - Returns: `POSITIVE (0.98)`
3. Try a negative sentence: "This is frustrating and broken."
   - Returns: `NEGATIVE (0.91)`
4. Open `http://localhost:7860/gradio_api/mcp/sse` in browser
   - Show that it's a live SSE endpoint — this is what agents connect to

**Keep this running** — Step 3 and Step 4 depend on it.

---

## Step 3 — Tiny Agent (JSON-configured agent)

**What it is:** A zero-code agent defined entirely in a JSON file. It connects to the Step 2 MCP server and uses OpenAI to reason.

**Requirements:**
```bash
pip install -r step3-tiny-agent/requirements.txt
npm install -g @huggingface/tiny-agents
```

**Requires:** Step 2 must be running at `localhost:7860`.

**Run it:**
```bash
cd step3-tiny-agent
npx @huggingface/tiny-agents run agent.json
```

**What happens:** The agent loads, connects to the sentiment MCP server, and discovers its tools. You get a `>` prompt.

**What to show:**

Type these prompts one by one:
```
> What is the sentiment of "I love building AI agents!"
> Is "This workshop is confusing and too long" positive or negative?
> Analyze the sentiment of: "The weather today is okay I guess"
```

Watch the agent:
1. Think (prints reasoning)
2. Call the `sentiment_analysis` tool
3. Get the result back
4. Formulate a natural language answer

**Key point to show:** No Python code — the agent behavior is fully defined by `agent.json` and the MCP server.

---

## Step 4 — Multi-Server Agent

**What it is:** An agent connected to TWO MCP servers simultaneously — Playwright (web browsing) and the sentiment server (Step 2).

**Requirements:**
```bash
npm install -g @huggingface/tiny-agents
npx playwright install
```

**Requires:** Step 2 must still be running.

**Run it:**
```bash
cd step4-multi-agent
npx @huggingface/tiny-agents run multi-agent.json
```

**What to show:**

Try a query that chains both tools:
```
> Go to https://www.bbc.com/news and tell me the top 3 headlines, then analyze the sentiment of each one
```

Watch the agent:
1. Use Playwright to navigate to BBC News
2. Extract the headlines
3. Call sentiment analysis on each headline
4. Return a combined result

**Key point to show:** One agent, two MCP servers, zero glue code — the agent figures out which tool to use for each step.

---

## Step 5 — Custom MCP Client (smolagents)

**What it is:** A Python script that uses `smolagents` to programmatically connect to MCP servers and run an agent loop in code.

**Requirements:**
```bash
pip install -r step5-smolagents-client/requirements.txt
```

**Run it:**
```bash
cd step5-custom-client
python client.py
```

**What to show:**
- The Python code that builds the agent, connects to tools, and runs the loop
- Contrast with Step 3: same idea, but now you have full programmatic control
- You can customize prompts, add logic between steps, log results, etc.

---

## Step 6 — MCP Sampling

**What it is:** Demonstrates the MCP Sampling primitive — the server asks the client (the model) to generate text, reversing the usual direction.

**Requirements:**
```bash
pip install -r step6-fastmcp-local/requirements.txt
```

**Run it:**
```bash
cd step6-mcp-sampling
mcp dev server.py
```

**What to show:**
- In the Inspector, trigger the sampling tool
- The server sends a request to the client (Claude/model) asking it to complete something
- The model responds, and the server uses that response in its logic

**Key point:** In normal MCP, the model calls tools. In Sampling, the tool calls the model back. It's bidirectional.

---

## Step 7 — HR Screener Agent (Full Agentic Pipeline)

**What it is:** A complete autonomous agent that reads resumes, scores candidates against a job description, ranks them, and sends an email report — all without human intervention.

**Requirements:**
```bash
pip install -r step7-hr-screener-agent/requirements.txt
npm install -g @huggingface/tiny-agents
```

**Run it:**
```bash
cd step7-hr-screener-agent
npx @huggingface/tiny-agents run agent.json
```

**What to show:**

Type this single prompt and then watch the agent work autonomously:
```
> Screen all candidates and send me the report
```

The agent will automatically:
1. Call `list_resumes` — discover all resume files in the folder
2. Call `read_resume` on `job_description.md` — read the JD itself (no asking)
3. For each resume: call `read_resume` then `score_candidate` with the JD text
4. Call `rank_candidates` — produce a ranked table of all candidates
5. Call `send_email` — print the full report (demo mode, no SMTP needed)

**Expected ranking output:**
| Rank | Candidate | Score | Recommendation |
|------|-----------|-------|----------------|
| 1 | Carol | 64 | Invite |
| 2 | Eve | 62 | Invite |
| 3 | Alice | 61 | Invite |
| 4 | David | 34 | Reject |
| 5 | Bob | 32 | Reject |
| 6 | Frank | 20 | Reject |

**Key points to show:**
- The agent reads the JD on its own — you never tell it where the file is
- The agent loops through all 6 candidates without being asked
- The agent decides the threshold (60+ = invite, below 40 = reject)
- Everything is orchestrated by the PROMPT.md system prompt + 5 MCP tools
- No hardcoded business logic in the agent — only in the tools and the prompt

---

## Quick Reference — What Stays Running

| Step | Keep running? | Why |
|------|---------------|-----|
| Step 1 | No | Self-contained, Inspector session |
| Step 2 | YES | Step 3 and 4 need it |
| Step 3 | No | Talks to Step 2 |
| Step 4 | No | Talks to Step 2 |
| Step 5 | No | Self-contained |
| Step 6 | No | Self-contained |
| Step 7 | No | Uses stdio server (spawns automatically) |
