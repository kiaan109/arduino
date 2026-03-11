# OmniAI Studio

OmniAI Studio is a local AI platform that combines:
- AI Assistant (chat, explanations, debugging help)
- Autonomous Coding Agent (project generation + execution + auto-fix loops)
- AI Game Generator (pygame project generation)

## Architecture

User -> Streamlit UI -> AI Router -> Assistant / Coder / Game agents -> Ollama local model

## Project Structure

```
omniai/
  main.py
  router.py
  assistant_agent.py
  coder_agent.py
  game_agent.py
  executor.py
  ui.py
  requirements.txt
  projects/
```

## Installation

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Notes

- Ensure Ollama is installed and running locally.
- Pull a model (example): `ollama pull llama3.1`
- Generated projects are stored inside `projects/` sandbox folder.
