# NEXUS — Self-Learning Autonomous AI

A fully local, self-improving AI system that runs entirely on your laptop.
No cloud. No API keys. No data leaving your machine.

```
 ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗
 ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝
 ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗
 ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║
 ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║
 ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝
```

## What is NEXUS?

NEXUS is a locally-running autonomous AI assistant with:

- **Self-Learning** — learns from every conversation, extracts patterns, builds skills
- **Persistent Memory** — remembers across sessions using a vector database
- **Autonomous Planning** — decomposes complex goals into executable steps
- **Tool Use** — searches the web, runs Python code, reads/writes files, does math
- **Self-Reflection** — evaluates its own performance and improves over time
- **No Internet Required** — runs 100% locally via [Ollama](https://ollama.ai)

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      NEXUS Engine                        │
│                                                          │
│  ┌──────────┐  ┌────────────┐  ┌──────────────────────┐ │
│  │ LLM Core │  │   Agents   │  │   Self-Learning      │ │
│  │ (Ollama) │  │  Planner   │  │   - SelfLearner      │ │
│  │          │  │  Executor  │  │   - Reflector        │ │
│  │ llama3.2 │  │  Critic    │  │   - PatternRecognizer│ │
│  └──────────┘  └────────────┘  └──────────────────────┘ │
│                                                          │
│  ┌──────────────────────┐  ┌──────────────────────────┐ │
│  │     Memory System    │  │      Knowledge           │ │
│  │  - Working Memory    │  │  - Knowledge Base        │ │
│  │  - Long-Term (Chroma)│  │  - Skill Library         │ │
│  │  - Episodic Store    │  └──────────────────────────┘ │
│  └──────────────────────┘                               │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │                    Tools                          │   │
│  │  calculator | code_executor | web_search          │   │
│  │  file_reader | file_writer | system_info          │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1. Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai) installed

### 2. Setup (One Command)

```bash
chmod +x setup.sh
./setup.sh
```

Or manually:

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Ollama (Linux)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull a model (pick one)
ollama pull llama3.2     # Recommended (fast, good quality)
ollama pull mistral      # Alternative
ollama pull phi3         # Lightweight for low-RAM systems

# Start NEXUS
python main.py
```

### 3. Recommended Models (by RAM)

| RAM  | Recommended Model | Command                    |
|------|-------------------|----------------------------|
| 4GB  | phi3              | `ollama pull phi3`         |
| 8GB  | llama3.2          | `ollama pull llama3.2`     |
| 16GB | llama3.1:8b       | `ollama pull llama3.1:8b`  |
| 32GB | llama3.1:70b      | `ollama pull llama3.1:70b` |

---

## Usage

```bash
# Interactive mode (recommended)
python main.py

# Use a specific model
python main.py --model mistral

# Single question
python main.py --chat "Explain neural networks"

# Check status
python main.py --status
```

### CLI Commands

Once running, use these commands:

| Command         | Description                            |
|-----------------|----------------------------------------|
| `/help`         | Show help                              |
| `/status`       | System status and stats                |
| `/memory`       | Memory usage overview                  |
| `/knowledge`    | Knowledge base stats                   |
| `/skills`       | List learned skills                    |
| `/tools`        | List available tools                   |
| `/clear`        | Clear conversation context             |
| `/reflect`      | Trigger self-reflection                |
| `/learn`        | Manual learning from history           |
| `/model <name>` | Switch LLM model                       |
| `/exit`         | Exit NEXUS                             |

---

## How Self-Learning Works

NEXUS improves itself continuously:

1. **Episode Storage** — Every conversation is stored in `data/experiences/`
2. **Pattern Extraction** — Every 5 turns, NEXUS analyzes recent episodes for patterns
3. **Knowledge Consolidation** — Facts, insights, and strategies are stored in `data/knowledge/`
4. **Skill Building** — Successful task patterns become reusable skills in `data/skills/`
5. **Self-Reflection** — At session end, NEXUS evaluates its own performance and generates improvement notes
6. **Memory Retrieval** — Relevant memories are injected into context before each response

---

## Data & Privacy

All data is stored locally:

```
data/
├── memories/      # Vector DB (long-term semantic memory)
├── experiences/   # Raw episode log (conversations)
├── knowledge/     # Learned facts, patterns, insights
└── skills/        # Procedural skill library
```

Nothing is sent to external servers. Ollama runs the LLM locally.

---

## Extending NEXUS

### Add a Custom Tool

```python
# nexus/tools/my_tool.py
def my_custom_tool(input: str) -> str:
    return f"Processed: {input}"

# Register in nexus/tools/registry.py
self.register("my_tool", my_custom_tool, "Description of what it does")
```

### Add Domain Knowledge

```python
engine.knowledge_base.store(
    "Your custom fact or knowledge entry",
    category="domain_knowledge",
    importance=0.9,
)
```

---

## License

MIT License — Use freely, learn from it, build on it.
