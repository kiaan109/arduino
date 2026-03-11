"""Streamlit UI for OmniAI Studio."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from executor import ExecutionEngine
from router import AIRouter


PROJECTS_ROOT = Path("projects")
PROJECTS_ROOT.mkdir(parents=True, exist_ok=True)


def _list_projects() -> list[Path]:
    return sorted([p for p in PROJECTS_ROOT.iterdir() if p.is_dir()])


def render() -> None:
    st.set_page_config(page_title="OmniAI Studio", layout="wide")
    st.title("OmniAI Studio")
    st.caption("Local AI assistant + coding agent + game generator")

    model_name = st.sidebar.text_input("Ollama model", value="llama3.1")
    router = AIRouter(model_name=model_name)
    executor = ExecutionEngine(projects_root=str(PROJECTS_ROOT))

    tab_chat, tab_app, tab_game, tab_pm = st.tabs(
        ["Chat", "Generate App", "Generate Game", "Project Manager"]
    )

    with tab_chat:
        chat_prompt = st.text_area("Ask OmniAI anything", height=160)
        if st.button("Send", key="chat-send") and chat_prompt.strip():
            with st.spinner("Thinking..."):
                answer = router.handle_chat(chat_prompt)
            st.markdown(answer)

    with tab_app:
        app_name = st.text_input("Project name", value="my_app", key="app-name")
        app_prompt = st.text_area("Describe the app", key="app-prompt", height=140)
        if st.button("Generate App", key="app-generate") and app_prompt.strip():
            with st.spinner("Generating app and auto-fixing runtime issues..."):
                result = router.generate_app(app_prompt, app_name)
            st.success(f"Project created: {result['project_path']}")
            st.json(result)

    with tab_game:
        game_name = st.text_input("Game project name", value="my_game", key="game-name")
        game_prompt = st.text_area("Describe the game", key="game-prompt", height=140)
        if st.button("Generate Game", key="game-generate") and game_prompt.strip():
            with st.spinner("Generating pygame game..."):
                result = router.generate_game(game_prompt, game_name)
            st.success(f"Game created: {result['project_path']}")
            st.json(result)

    with tab_pm:
        st.subheader("Generated Projects")
        projects = _list_projects()
        if not projects:
            st.info("No projects yet.")
        else:
            selected = st.selectbox(
                "Select project", options=projects, format_func=lambda p: p.name
            )
            entrypoint = st.text_input("Entrypoint", value="main.py")
            if st.button("Run Project", key="pm-run"):
                with st.spinner("Running project..."):
                    result = executor.run_python_file(selected, entrypoint=entrypoint)
                if result["success"]:
                    st.success("Project ran successfully.")
                else:
                    st.error("Project run failed.")
                st.code(result["stdout"] or "", language="text")
                st.code(result["stderr"] or "", language="text")


if __name__ == "__main__":
    render()
