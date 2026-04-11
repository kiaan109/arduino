"""
NEXUS Engine - The central orchestration brain.
Connects memory, learning, planning, and tool execution into one autonomous loop.
"""

import asyncio
import time
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any, AsyncIterator

from nexus.core.llm import LLMClient, LLMConfig

def _make_llm(config: dict):
    """Return real LLM if Ollama has models loaded, mock otherwise."""
    import urllib.request, json
    try:
        raw = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2).read()
        data = json.loads(raw)
        if data.get("models"):  # Only use real LLM if models exist
            return LLMClient(LLMConfig(
                model=config.get("model", "llama3.2"),
                temperature=config.get("temperature", 0.7),
                context_window=config.get("context_window", 8192),
            ))
    except Exception:
        pass
    from nexus.core.mock_llm import MockLLMClient
    return MockLLMClient()
from nexus.memory.short_term import WorkingMemory
from nexus.memory.long_term import LongTermMemory
from nexus.memory.episodic import EpisodicMemory
from nexus.learning.self_learner import SelfLearner
from nexus.learning.reflection import Reflector
from nexus.agents.planner import PlannerAgent
from nexus.agents.executor import ExecutorAgent
from nexus.agents.critic import CriticAgent
from nexus.tools.registry import ToolRegistry
from nexus.knowledge.knowledge_base import KnowledgeBase
from nexus.knowledge.skill_library import SkillLibrary


NEXUS_SYSTEM_PROMPT = """You are NEXUS — a fully autonomous, self-learning AI assistant running locally on this machine.

Core traits:
- You think step-by-step and reason carefully before acting
- You learn from every interaction and improve over time
- You are honest about uncertainty and limitations
- You use available tools when they help solve problems
- You remember past conversations and build on prior knowledge
- You proactively suggest improvements and identify patterns
- You can decompose complex goals into subtasks and execute them autonomously

Memory context will be injected automatically. Tool results will be provided inline.
When you don't know something, say so — then try to figure it out using your tools.
Always explain your reasoning."""


class ConversationTurn:
    def __init__(self, role: str, content: str, metadata: Optional[Dict] = None):
        self.id = str(uuid.uuid4())[:8]
        self.role = role
        self.content = content
        self.metadata = metadata or {}
        self.timestamp = datetime.now().isoformat()


class NexusEngine:
    """
    The central NEXUS orchestration engine.

    Responsibilities:
    - Manage the conversation loop
    - Retrieve relevant memories before each response
    - Store experiences after each turn
    - Trigger self-learning and reflection cycles
    - Delegate to planning/execution agents for complex tasks
    - Apply learned patterns and skills
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.session_id = str(uuid.uuid4())[:12]
        self.started_at = datetime.now()
        self._running = False
        self._turn_count = 0
        self._learning_interval = self.config.get("learning_interval", 5)

        # Core components
        self.llm = _make_llm(self.config)

        # Memory layers
        self.working_memory = WorkingMemory(
            max_turns=self.config.get("working_memory_turns", 20)
        )
        self.long_term_memory = LongTermMemory(
            db_path=self.config.get("memory_path", "./data/memories")
        )
        self.episodic_memory = EpisodicMemory(
            path=self.config.get("episodes_path", "./data/experiences")
        )

        # Knowledge
        self.knowledge_base = KnowledgeBase(
            path=self.config.get("knowledge_path", "./data/knowledge")
        )
        self.skill_library = SkillLibrary(
            path=self.config.get("skills_path", "./data/skills")
        )

        # Tools
        self.tool_registry = ToolRegistry()

        # Learning
        self.self_learner = SelfLearner(
            llm=self.llm,
            episodic=self.episodic_memory,
            knowledge=self.knowledge_base,
            skills=self.skill_library,
        )
        self.reflector = Reflector(llm=self.llm)

        # Agents
        self.planner = PlannerAgent(llm=self.llm)
        self.executor = ExecutorAgent(llm=self.llm, tools=self.tool_registry)
        self.critic = CriticAgent(llm=self.llm)

    # ------------------------------------------------------------------ #
    #  Lifecycle
    # ------------------------------------------------------------------ #

    async def start(self):
        """Initialize all subsystems."""
        await self.llm.start()
        await self.long_term_memory.initialize()
        self.tool_registry.register_defaults()
        self._running = True

        # Load prior session context
        await self._restore_session_context()

    async def stop(self):
        """Graceful shutdown with final learning pass."""
        self._running = False
        await self._final_learning_pass()
        await self.llm.stop()

    # ------------------------------------------------------------------ #
    #  Main chat interface
    # ------------------------------------------------------------------ #

    async def chat(self, user_input: str) -> AsyncIterator[str]:
        """
        Process a user message and yield response tokens.
        Full pipeline: recall → plan → respond → learn → reflect.
        """
        self._turn_count += 1
        turn_start = time.monotonic()

        # 1. Store user turn
        self.working_memory.add("user", user_input)

        # 2. Retrieve relevant memories
        memories = await self._recall(user_input)

        # 3. Detect if this needs autonomous planning
        complexity = await self._assess_complexity(user_input)

        if complexity == "complex":
            # Full autonomous agent pipeline
            async for token in self._autonomous_pipeline(user_input, memories):
                yield token
        else:
            # Direct LLM response with memory context
            async for token in self._direct_response(user_input, memories):
                yield token

        # 4. Capture full response from working memory
        response = self.working_memory.last_assistant_message()

        # 5. Store episode
        latency = (time.monotonic() - turn_start) * 1000
        await self.episodic_memory.store(
            user_input=user_input,
            response=response,
            session_id=self.session_id,
            latency_ms=latency,
            turn=self._turn_count,
        )

        # 6. Learn from this interaction (every N turns)
        if self._turn_count % self._learning_interval == 0:
            asyncio.create_task(self._background_learning())

    async def chat_once(self, user_input: str) -> str:
        """Non-streaming: collect full response."""
        chunks = []
        async for token in self.chat(user_input):
            chunks.append(token)
        return "".join(chunks)

    # ------------------------------------------------------------------ #
    #  Response generation
    # ------------------------------------------------------------------ #

    async def _direct_response(
        self, user_input: str, memories: List[Dict]
    ) -> AsyncIterator[str]:
        """Generate response with memory context injected."""
        system = self._build_system_prompt(memories)
        messages = self.working_memory.to_messages()

        full_response = []
        async for token in self.llm.generate_stream(
            prompt=user_input,
            system=system,
        ):
            full_response.append(token)
            yield token

        response_text = "".join(full_response)
        self.working_memory.add("assistant", response_text)

        # Store in long-term memory
        await self.long_term_memory.store(
            text=f"Q: {user_input}\nA: {response_text}",
            metadata={
                "type": "conversation",
                "session": self.session_id,
                "turn": self._turn_count,
            },
        )

    async def _autonomous_pipeline(
        self, user_input: str, memories: List[Dict]
    ) -> AsyncIterator[str]:
        """
        Full autonomous pipeline for complex tasks:
        Plan → Execute tools → Synthesize → Critique → Respond
        """
        # Planning phase
        yield "\n[Planning...]\n"
        plan = await self.planner.create_plan(user_input, memories)

        yield f"\n**Plan:** {plan.summary}\n\n"

        # Execution phase
        results = []
        for i, step in enumerate(plan.steps):
            yield f"**Step {i+1}:** {step.description}\n"
            result = await self.executor.execute_step(step)
            results.append(result)
            if result.output:
                yield f"  Result: {result.output[:200]}\n"

        # Synthesis phase
        synthesis_prompt = self._build_synthesis_prompt(
            user_input, plan, results, memories
        )
        response_tokens = []
        yield "\n**Response:**\n"
        async for token in self.llm.generate_stream(
            prompt=synthesis_prompt,
            system=NEXUS_SYSTEM_PROMPT,
        ):
            response_tokens.append(token)
            yield token

        response_text = "".join(response_tokens)
        self.working_memory.add("assistant", response_text)

        # Critique and learn from the execution
        asyncio.create_task(
            self.critic.evaluate(user_input, plan, results, response_text)
        )

        # Store long-term
        await self.long_term_memory.store(
            text=f"Task: {user_input}\nPlan: {plan.summary}\nResult: {response_text[:500]}",
            metadata={
                "type": "autonomous_task",
                "session": self.session_id,
                "steps": len(plan.steps),
            },
        )

    # ------------------------------------------------------------------ #
    #  Memory & context
    # ------------------------------------------------------------------ #

    async def _recall(self, query: str) -> List[Dict]:
        """Retrieve relevant memories from all memory layers."""
        results = []

        # Long-term semantic memory
        lt_results = await self.long_term_memory.search(query, top_k=3)
        results.extend(lt_results)

        # Knowledge base facts
        kb_results = self.knowledge_base.search(query, top_k=2)
        results.extend(kb_results)

        # Relevant skills
        skills = self.skill_library.find_relevant(query, top_k=1)
        results.extend(skills)

        return results

    def _build_system_prompt(self, memories: List[Dict]) -> str:
        parts = [NEXUS_SYSTEM_PROMPT]

        if memories:
            parts.append("\n\n## Relevant memories from past interactions:")
            for m in memories[:5]:
                content = m.get("content", m.get("text", ""))
                mtype = m.get("type", "memory")
                if content:
                    parts.append(f"- [{mtype}] {content[:300]}")

        stats = self.llm.stats()
        parts.append(
            f"\n\n## Session info: turn {self._turn_count}, "
            f"model={stats['model']}, "
            f"total_interactions={stats['total_calls']}"
        )

        return "\n".join(parts)

    def _build_synthesis_prompt(
        self, goal: str, plan: Any, results: List[Any], memories: List[Dict]
    ) -> str:
        result_summary = "\n".join(
            f"Step {i+1} ({r.step_desc}): {r.output[:200] if r.output else 'No output'}"
            for i, r in enumerate(results)
        )
        memory_context = "\n".join(
            f"- {m.get('content', '')[:150]}" for m in memories[:3]
        )
        return f"""Goal: {goal}

Executed plan: {plan.summary}

Step results:
{result_summary}

Relevant memories:
{memory_context}

Based on the above, provide a comprehensive, helpful response to the original goal."""

    # ------------------------------------------------------------------ #
    #  Learning & reflection
    # ------------------------------------------------------------------ #

    async def _background_learning(self):
        """Run self-learning in the background without blocking responses."""
        try:
            recent_episodes = await self.episodic_memory.get_recent(
                n=self._learning_interval
            )
            await self.self_learner.learn_from_episodes(recent_episodes)
            await self.reflector.reflect_on_session(
                recent_episodes, self.knowledge_base
            )
        except Exception:
            pass  # Learning failures should never crash the main loop

    async def _restore_session_context(self):
        """Load relevant prior knowledge into working context."""
        try:
            recent = await self.episodic_memory.get_recent(n=3)
            for ep in recent:
                summary = f"[Prior session] {ep.get('user_input', '')[:100]}"
                self.working_memory.add_context(summary)
        except Exception:
            pass

    async def _final_learning_pass(self):
        """Comprehensive learning pass at session end."""
        try:
            all_episodes = await self.episodic_memory.get_session(self.session_id)
            if all_episodes:
                await self.self_learner.learn_from_episodes(all_episodes)
                await self.self_learner.extract_skills(all_episodes)
                await self.reflector.generate_session_summary(
                    all_episodes, self.knowledge_base
                )
        except Exception:
            pass

    async def _assess_complexity(self, text: str) -> str:
        """Quickly determine if a task needs the full agent pipeline."""
        # Heuristics — fast, no LLM call needed
        complex_signals = [
            "create", "build", "write code", "analyze", "research",
            "search", "calculate", "run", "execute", "step by step",
            "how do i", "compare", "list all", "find", "download",
        ]
        lower = text.lower()
        hits = sum(1 for s in complex_signals if s in lower)

        # Also trigger for multi-sentence inputs
        sentences = len([s for s in text.split(".") if s.strip()])

        if hits >= 2 or sentences >= 3 or len(text) > 200:
            return "complex"
        return "simple"

    # ------------------------------------------------------------------ #
    #  Status & introspection
    # ------------------------------------------------------------------ #

    def status(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "model": self.llm.active_model,
            "turns": self._turn_count,
            "uptime_seconds": (datetime.now() - self.started_at).seconds,
            "working_memory_turns": len(self.working_memory),
            "llm_stats": self.llm.stats(),
        }
