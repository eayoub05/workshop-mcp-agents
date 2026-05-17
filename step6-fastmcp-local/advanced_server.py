"""
Step 6: Advanced FastMCP Server — Inspector Walkthrough
=========================================================
A richer local server to explore in the MCP Inspector.
Demonstrates multiple tools, error handling, and typed inputs/outputs.

Tools:
  - get_weather(location)         — simulated weather lookup
  - translate_sentiment(score)    — convert polarity score to label
  - count_words(text)             — word/character count
  - summarize_text(text, max_words) — naive extractive summarizer

Resources:
  - config://settings             — server configuration metadata

Run:
  mcp dev advanced_server.py
  → Open http://127.0.0.1:6274
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Workshop Advanced Server")


# ── Tool 1: Weather (simulated) ───────────────────────────────────────────────
@mcp.tool()
def get_weather(location: str, unit: str = "celsius") -> dict:
    """
    Get simulated current weather for a location.

    Args:
        location: City name (e.g. "Beirut", "Paris", "Tokyo")
        unit: Temperature unit — "celsius" or "fahrenheit" (default: celsius)

    Returns:
        A dict with temperature, conditions, humidity, wind.
    """
    # Simulated responses per city
    weather_db = {
        "beirut": {"temp_c": 28, "conditions": "Sunny", "humidity": 65, "wind_kmh": 15},
        "paris":  {"temp_c": 18, "conditions": "Partly Cloudy", "humidity": 72, "wind_kmh": 12},
        "tokyo":  {"temp_c": 22, "conditions": "Clear", "humidity": 58, "wind_kmh": 8},
        "london": {"temp_c": 14, "conditions": "Overcast", "humidity": 80, "wind_kmh": 20},
    }

    city_key = location.lower().strip()
    data = weather_db.get(city_key, {"temp_c": 20, "conditions": "Unknown", "humidity": 60, "wind_kmh": 10})

    temp = data["temp_c"]
    if unit.lower() == "fahrenheit":
        temp = round(temp * 9 / 5 + 32, 1)
        unit_label = "°F"
    else:
        unit_label = "°C"

    return {
        "location": location.title(),
        "temperature": f"{temp}{unit_label}",
        "conditions": data["conditions"],
        "humidity": f"{data['humidity']}%",
        "wind": f"{data['wind_kmh']} km/h",
    }


# ── Tool 2: Sentiment Label Translator ────────────────────────────────────────
@mcp.tool()
def translate_sentiment(polarity: float) -> dict:
    """
    Convert a TextBlob polarity score to a human-readable label.

    Args:
        polarity: Float from -1.0 (very negative) to 1.0 (very positive)

    Returns:
        dict with label, emoji, and description.
    """
    if not -1.0 <= polarity <= 1.0:
        return {"error": "Polarity must be between -1.0 and 1.0"}

    if polarity >= 0.5:
        return {"label": "Very Positive", "emoji": "😄", "description": "Strongly positive sentiment"}
    elif polarity >= 0.1:
        return {"label": "Positive", "emoji": "🙂", "description": "Mildly positive sentiment"}
    elif polarity > -0.1:
        return {"label": "Neutral", "emoji": "😐", "description": "No clear sentiment detected"}
    elif polarity > -0.5:
        return {"label": "Negative", "emoji": "😕", "description": "Mildly negative sentiment"}
    else:
        return {"label": "Very Negative", "emoji": "😠", "description": "Strongly negative sentiment"}


# ── Tool 3: Text Statistics ───────────────────────────────────────────────────
@mcp.tool()
def count_words(text: str) -> dict:
    """
    Count words, sentences, and characters in text.

    Args:
        text: Any block of text to analyze.

    Returns:
        dict with word_count, sentence_count, char_count, avg_word_length.
    """
    if not text.strip():
        return {"error": "Empty text provided"}

    words = text.split()
    sentences = [s.strip() for s in text.replace("!", ".").replace("?", ".").split(".") if s.strip()]

    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "char_count": len(text),
        "char_count_no_spaces": len(text.replace(" ", "")),
        "avg_word_length": round(sum(len(w) for w in words) / len(words), 1) if words else 0,
    }


# ── Tool 4: Naive Summarizer ──────────────────────────────────────────────────
@mcp.tool()
def summarize_text(text: str, max_words: int = 30) -> dict:
    """
    Return a naive extractive summary by taking the first N words.

    Args:
        text: The text to summarize.
        max_words: Maximum number of words in the summary (default: 30).

    Returns:
        dict with summary and truncated flag.
    """
    words = text.split()
    truncated = len(words) > max_words
    summary = " ".join(words[:max_words])
    if truncated:
        summary += "..."

    return {
        "summary": summary,
        "truncated": truncated,
        "original_word_count": len(words),
        "summary_word_count": min(max_words, len(words)),
    }


# ── Resource: Server Config ───────────────────────────────────────────────────
@mcp.resource("config://settings")
def server_config() -> str:
    """Server configuration and capabilities metadata."""
    return (
        "Server: Workshop Advanced MCP Server\n"
        "Version: 1.0.0\n"
        "Tools: get_weather, translate_sentiment, count_words, summarize_text\n"
        "Transport: stdio\n"
        "Protocol: MCP / JSON-RPC 2.0\n"
        "Purpose: Workshop demonstration — AI Agents & MCP, May 2026"
    )


# ── Prompt: Analysis Template ─────────────────────────────────────────────────
@mcp.prompt()
def full_text_analysis(text: str) -> str:
    """
    Generate a comprehensive prompt asking for full text analysis.

    Args:
        text: The text to analyze.
    """
    return (
        f"Please perform a complete analysis of the following text:\n\n"
        f"'{text}'\n\n"
        f"Include:\n"
        f"1. Word and sentence count\n"
        f"2. Sentiment analysis (positive/negative/neutral)\n"
        f"3. A brief summary\n"
        f"4. Key observations about writing style\n"
        f"Format your response clearly with numbered sections."
    )


if __name__ == "__main__":
    mcp.run()
