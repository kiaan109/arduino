# AI Assistant

A simple web-based chat assistant powered by the [Claude API](https://docs.claude.com).

## Setup

```bash
npm install
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY to your real key
npm start
```

Then open http://localhost:3000.

## How it works

- `server.js` — Express server exposing `POST /api/chat`, which forwards the
  conversation to the Anthropic Messages API and returns the assistant's reply.
- `public/` — static chat UI (HTML/CSS/vanilla JS) that keeps the conversation
  history in the browser and posts it to `/api/chat` on each turn.

Your API key stays server-side; it is read from the `ANTHROPIC_API_KEY`
environment variable and never sent to the browser.
