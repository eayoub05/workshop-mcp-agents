"""
Step 5: smolagents MCP Client (Python)
========================================
Use smolagents to connect to an MCP server and run an agent entirely in Python.
No JSON config file needed — full programmatic control.

This demonstrates:
  - MCPClient connecting to a Gradio MCP server
  - smolagents CodeAgent using the MCP tools
  - Gradio ChatInterface wrapping the agent as a web UI

Prerequisites:
  - Step 2 sentiment server must be running (python ../step2-sentiment-server/app.py)
  - HF_TOKEN env var must be set

Run:
  export HF_TOKEN=hf_your_token_here
  python client.py
  # → Opens chat UI at http://localhost:7861
"""

import os
import gradio as gr
from smolagents import InferenceClientModel, CodeAgent, MCPClient

# ── Config ────────────────────────────────────────────────────────────────────
MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:7860/gradio_api/mcp/sse"   # local sentiment server
)
HF_TOKEN = os.getenv("HF_TOKEN")
if not HF_TOKEN:
    raise EnvironmentError(
        "Set HF_TOKEN environment variable.\n"
        "Get your token at https://huggingface.co/settings/tokens"
    )

# ── Build the agent with MCP tools ────────────────────────────────────────────
print(f"Connecting to MCP server: {MCP_SERVER_URL}")

try:
    mcp_client = MCPClient(
        {"url": MCP_SERVER_URL, "transport": "sse"}
    )
    tools = mcp_client.get_tools()
    print(f"✓ Connected! Found {len(tools)} tool(s): {[t.name for t in tools]}")

    model = InferenceClientModel(token=HF_TOKEN)

    agent = CodeAgent(
        tools=[*tools],
        model=model,
        additional_authorized_imports=["json", "ast"],
    )

    # ── Gradio Chat UI ────────────────────────────────────────────────────────
    demo = gr.ChatInterface(
        fn=lambda message, history: str(agent.run(message)),
        type="messages",
        title="🤖 Agent with MCP Tools",
        description=(
            f"Agent connected to MCP server at `{MCP_SERVER_URL}`\n\n"
            "Try: _Analyze the sentiment of 'This workshop is incredible!'_"
        ),
        examples=[
            "Analyze the sentiment of: 'I love working with AI agents!'",
            "What is the sentiment score for: 'This is a neutral statement.'",
            "Is this text positive or negative: 'The product completely failed to work.'",
        ],
    )

    demo.launch(server_port=7861)

finally:
    mcp_client.disconnect()
    print("MCP client disconnected.")
