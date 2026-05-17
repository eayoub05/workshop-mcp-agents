# Step 6 — Advanced FastMCP Server & Inspector Walkthrough

A richer server with 4 tools for live exploration in the MCP Inspector.  
Great for teaching the protocol interactively.

## Run

```bash
pip install -r requirements.txt
mcp dev advanced_server.py
# → Open http://127.0.0.1:6274
```

## Inspector Walkthrough (for the workshop presenter)

### 1. Connect
- Click **"Connect"** button top-right
- Status shows "Connected" in green

### 2. Explore Tools tab
Try each tool:

| Tool | Input | Expected output |
|------|-------|----------------|
| `get_weather` | `location: "Beirut"` | temp, conditions, humidity |
| `get_weather` | `location: "Beirut", unit: "fahrenheit"` | Fahrenheit temperature |
| `translate_sentiment` | `polarity: 0.8` | Very Positive 😄 |
| `translate_sentiment` | `polarity: -0.3` | Negative 😕 |
| `count_words` | `text: "The quick brown fox"` | word/char stats |
| `summarize_text` | `text: "Long paragraph...", max_words: 10` | truncated summary |

### 3. Explore Resources tab
- Browse `config://settings` — see server metadata

### 4. Explore Prompts tab
- Run `full_text_analysis` with any text
- See the rendered prompt the LLM would receive

### 5. Show JSON-RPC messages (Advanced)
Open browser DevTools → Network tab → filter `mcp`  
Watch the raw JSON-RPC 2.0 request/response messages in real time.

## Tools in This Server

```
get_weather(location, unit)
  → Simulated weather data for Beirut, Paris, Tokyo, London

translate_sentiment(polarity)
  → Converts -1.0..1.0 score to human label + emoji

count_words(text)
  → word_count, sentence_count, char_count, avg_word_length

summarize_text(text, max_words)
  → Extractive summary up to N words
```
