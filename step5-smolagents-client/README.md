# Step 5 — smolagents Python MCP Client

Full programmatic control using the smolagents library.  
No JSON config — pure Python agent that connects to an MCP server.

## Run

```bash
pip install -r requirements.txt

# Make sure step2 server is running first
cd ../step2-sentiment-server && python app.py &

# Set your HF token
export HF_TOKEN=hf_your_token_here   # Mac/Linux
set HF_TOKEN=hf_your_token_here      # Windows

python client.py
# → Opens at http://localhost:7861
```

## Connect to a Different MCP Server

```bash
# Point to a deployed HF Spaces server
MCP_SERVER_URL=https://YOUR_USERNAME-mcp-sentiment.hf.space/gradio_api/mcp/sse \
python client.py
```

## Architecture

```python
MCPClient(url)          # connects to the SSE endpoint
    → .get_tools()      # discovers available tools via MCP handshake
    → CodeAgent(tools)  # smolagents agent with those tools
    → ChatInterface     # Gradio UI wrapping the agent
```

## Key Difference from Tiny Agents

| | Tiny Agents | smolagents |
|--|-------------|------------|
| Config | JSON file | Python code |
| Customization | Limited | Full control |
| Integration | CLI only | Can embed in any app |
| Gradio UI | No | Yes (this example) |
