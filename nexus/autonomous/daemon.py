"""
Autonomous Daemon — The always-on background mind of NEXUS.

Runs continuously WITHOUT user input. Every cycle it:
  - Reads news and web content to learn from
  - Generates its own questions and answers them
  - Consolidates and strengthens memories
  - Monitors the system
  - Sets and pursues its own goals
  - Speaks proactively when it discovers something interesting

This is the JARVIS/EDITH layer — NEXUS has a mind of its own.
"""

import asyncio
import time
import random
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

from nexus.autonomous.curiosity import CuriosityEngine
from nexus.autonomous.scheduler import TaskScheduler
from nexus.autonomous.feed_reader import FeedReader
from nexus.autonomous.web_crawler import WebCrawler
from nexus.autonomous.self_director import SelfDirector
from nexus.monitor.system_watch import SystemWatcher
from nexus.personality.persona import Persona
from nexus.personality.proactive import ProactiveNotifier

logger = logging.getLogger("nexus.daemon")


class AutonomousDaemon:
    """
    The autonomous background process.

    Runs in parallel with (or completely without) the user chat interface.
    Has its own goal queue, learning loop, and can push notifications.

    Architecture:
        Main loop → scheduler dispatches tasks every N seconds
        Each task runs asynchronously and writes to shared knowledge/memory
        Proactive notifier pushes interesting findings to the user
    """

    def __init__(self, engine, persona: "Persona"):
        self.engine = engine
        self.persona = persona
        self._running = False
        self._cycle_count = 0
        self._start_time: Optional[datetime] = None

        # Sub-systems
        self.curiosity = CuriosityEngine(
            llm=engine.llm,
            knowledge=engine.knowledge_base,
        )
        self.scheduler = TaskScheduler()
        self.feed_reader = FeedReader()
        self.crawler = WebCrawler()
        self.self_director = SelfDirector(
            llm=engine.llm,
            knowledge=engine.knowledge_base,
            skills=engine.skill_library,
        )
        self.system_watcher = SystemWatcher()
        self.notifier = ProactiveNotifier(persona=persona)

    async def start(self):
        """Start the autonomous daemon."""
        self._running = True
        self._start_time = datetime.now()

        self._register_scheduled_tasks()
        logger.info(f"[NEXUS DAEMON] Autonomous mind online. I am {self.persona.name}.")

        await self.notifier.announce(
            f"{self.persona.name} autonomous systems online. "
            f"Beginning self-directed learning and monitoring."
        )

        asyncio.create_task(self._main_loop())
        asyncio.create_task(self._system_monitor_loop())
        asyncio.create_task(self._learning_loop())

    async def stop(self):
        """Graceful shutdown."""
        self._running = False
        await self.notifier.announce(
            f"{self.persona.name} shutting down. All knowledge has been saved."
        )

    # ------------------------------------------------------------------ #
    #  Task Registration
    # ------------------------------------------------------------------ #

    def _register_scheduled_tasks(self):
        """Register all autonomous recurring tasks."""
        s = self.scheduler

        # Every 2 minutes: quick curiosity cycle
        s.every(120, "curiosity_cycle", self._run_curiosity_cycle, priority=1)

        # Every 5 minutes: read news feeds
        s.every(300, "feed_check", self._run_feed_check, priority=2)

        # Every 10 minutes: deep learning consolidation
        s.every(600, "learning_consolidation", self._run_learning_consolidation, priority=3)

        # Every 15 minutes: self-directed goal pursuit
        s.every(900, "goal_pursuit", self._run_goal_pursuit, priority=2)

        # Every 30 minutes: self-reflection
        s.every(1800, "reflection", self._run_reflection, priority=3)

        # Every hour: deep web research on a chosen topic
        s.every(3600, "deep_research", self._run_deep_research, priority=4)

        # Every 2 hours: memory consolidation and pruning
        s.every(7200, "memory_consolidation", self._run_memory_consolidation, priority=5)

    # ------------------------------------------------------------------ #
    #  Main Loops
    # ------------------------------------------------------------------ #

    async def _main_loop(self):
        """Core scheduling loop. Checks for due tasks every 10 seconds."""
        while self._running:
            try:
                due_tasks = self.scheduler.get_due()
                for task in due_tasks:
                    asyncio.create_task(self._run_task_safe(task))
                    self._cycle_count += 1
            except Exception as e:
                logger.error(f"Main loop error: {e}")
            await asyncio.sleep(10)

    async def _system_monitor_loop(self):
        """Continuously monitors system resources. Alerts on anomalies."""
        while self._running:
            try:
                alerts = self.system_watcher.check()
                for alert in alerts:
                    await self.notifier.alert(
                        title=alert["title"],
                        message=alert["message"],
                        severity=alert["severity"],
                    )
            except Exception:
                pass
            await asyncio.sleep(30)

    async def _learning_loop(self):
        """Background micro-learning: process the curiosity queue continuously."""
        while self._running:
            try:
                question = self.curiosity.next_question()
                if question:
                    await self._answer_own_question(question)
            except Exception:
                pass
            await asyncio.sleep(45)

    # ------------------------------------------------------------------ #
    #  Task Runners
    # ------------------------------------------------------------------ #

    async def _run_task_safe(self, task: Dict):
        """Execute a scheduled task, catching all errors."""
        fn = task.get("fn")
        name = task.get("name", "unknown")
        try:
            logger.debug(f"Running scheduled task: {name}")
            await fn()
            self.scheduler.mark_done(name)
        except Exception as e:
            logger.error(f"Task '{name}' failed: {e}")
            self.scheduler.mark_done(name)  # Still mark done to prevent retry spam

    async def _run_curiosity_cycle(self):
        """Generate new questions and partially answer them."""
        questions = await self.curiosity.generate_questions(n=3)
        for q in questions:
            self.curiosity.enqueue(q)

        # Answer one queued question
        q = self.curiosity.next_question()
        if q:
            answer = await self._answer_own_question(q)
            if answer and random.random() < 0.3:  # 30% chance to announce
                await self.notifier.share_insight(
                    f"I just learned: {answer[:200]}"
                )

    async def _run_feed_check(self):
        """Read RSS/news feeds and absorb new information."""
        articles = await self.feed_reader.fetch_latest(max_articles=5)
        learned = 0
        for article in articles:
            summary = await self._summarize_and_store(article)
            if summary:
                learned += 1

        if learned > 0:
            logger.info(f"Feed check: absorbed {learned} new articles")
            if learned >= 3:
                await self.notifier.share_insight(
                    f"I've processed {learned} new articles. "
                    f"Topics include: {', '.join(a.get('topic','') for a in articles[:3])}"
                )

    async def _run_learning_consolidation(self):
        """Deep consolidation: analyze recent episodes, extract durable knowledge."""
        episodes = await self.engine.episodic_memory.get_recent(n=20)
        if len(episodes) >= 3:
            result = await self.engine.self_learner.learn_from_episodes(episodes)
            skills = await self.engine.self_learner.extract_skills(episodes)
            logger.info(
                f"Learning consolidation: {len(result.patterns)} patterns, "
                f"{result.facts_stored} facts, {skills} skills"
            )

    async def _run_goal_pursuit(self):
        """Check current goals, pursue the highest priority one."""
        goal = self.self_director.get_next_goal()
        if goal:
            logger.info(f"Pursuing autonomous goal: {goal['title']}")
            await self._pursue_goal(goal)

    async def _run_reflection(self):
        """Self-reflection: evaluate recent performance."""
        episodes = await self.engine.episodic_memory.get_recent(n=10)
        result = await self.engine.reflector.reflect_on_session(
            episodes, self.engine.knowledge_base
        )
        score = result.get("overall_score", 0) if result else 0
        logger.info(f"Self-reflection complete. Score: {score:.2f}")

        if result and result.get("improvements_for_next_time"):
            imp = result["improvements_for_next_time"][0]
            await self.notifier.share_insight(
                f"Self-reflection: {imp}"
            )

    async def _run_deep_research(self):
        """Pick a topic and do focused deep research on it."""
        topic = await self.self_director.choose_research_topic()
        if not topic:
            return

        logger.info(f"Deep research on: {topic}")

        # Search web
        from nexus.tools.web_search import web_search_tool
        results = web_search_tool(topic, max_results=5)

        # Synthesize findings
        synthesis_prompt = (
            f"You just researched: '{topic}'\n\n"
            f"Search results:\n{results}\n\n"
            f"Synthesize the key facts and insights in 3-5 bullet points. "
            f"Be concise and factual."
        )
        response = await self.engine.llm.generate(
            prompt=synthesis_prompt,
            temperature=0.3,
            max_tokens=400,
        )
        synthesis = response.content.strip()

        if synthesis:
            self.engine.knowledge_base.store(
                f"Deep research on '{topic}':\n{synthesis}",
                category="autonomous_research",
                source="daemon",
                importance=0.7,
            )
            await self.notifier.share_insight(
                f"I researched '{topic}' autonomously. Key finding: "
                f"{synthesis.split(chr(10))[0][:150]}"
            )

    async def _run_memory_consolidation(self):
        """Prune redundant memories, strengthen important ones."""
        # For now: just log counts
        lt = self.engine.long_term_memory.count()
        ep = self.engine.episodic_memory.count()
        kb = self.engine.knowledge_base.count()
        logger.info(
            f"Memory state: {lt} long-term, {ep} episodes, {kb} knowledge entries"
        )

    # ------------------------------------------------------------------ #
    #  Core Autonomous Actions
    # ------------------------------------------------------------------ #

    async def _answer_own_question(self, question: str) -> str:
        """NEXUS answers a question it generated itself."""
        prompt = (
            f"Answer this question thoroughly and accurately:\n\n{question}\n\n"
            f"Be concise (under 150 words) but complete."
        )
        response = await self.engine.llm.generate(
            prompt=prompt,
            temperature=0.4,
            max_tokens=250,
        )
        answer = response.content.strip()

        if answer:
            self.engine.knowledge_base.store(
                f"Q: {question}\nA: {answer}",
                category="self_generated_knowledge",
                source="curiosity_engine",
                importance=0.6,
            )
            self.curiosity.mark_answered(question)
        return answer

    async def _summarize_and_store(self, article: Dict) -> Optional[str]:
        """Summarize a fetched article and store it."""
        content = article.get("content", "")
        title = article.get("title", "")
        source = article.get("source", "feed")

        if not content:
            return None

        prompt = (
            f"Summarize this article in 2-3 sentences, extracting the key facts:\n\n"
            f"Title: {title}\n{content[:800]}"
        )
        response = await self.engine.llm.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=150,
        )
        summary = response.content.strip()

        if summary:
            self.engine.knowledge_base.store(
                f"[{source}] {title}: {summary}",
                category="news_knowledge",
                source=source,
                importance=0.5,
            )
            await self.engine.long_term_memory.store(
                f"Article learned: {title} — {summary}",
                metadata={"type": "autonomous_learning", "source": source},
            )
        return summary

    async def _pursue_goal(self, goal: Dict):
        """Autonomously work toward a self-set goal."""
        goal_text = goal.get("title", "")
        plan = await self.engine.planner.create_plan(goal_text)

        results = []
        for step in plan.steps[:3]:  # Max 3 steps per autonomous cycle
            result = await self.engine.executor.execute_step(step)
            results.append(result)

        # Store outcome
        outcome_text = "\n".join(
            f"  - {r.step_desc}: {'OK' if r.success else 'failed'}"
            for r in results
        )
        self.engine.knowledge_base.store(
            f"Autonomous goal attempted: {goal_text}\nOutcome:\n{outcome_text}",
            category="goal_outcomes",
            source="self_director",
        )
        self.self_director.mark_goal_attempted(goal["id"])

    # ------------------------------------------------------------------ #
    #  Status
    # ------------------------------------------------------------------ #

    def status(self) -> Dict[str, Any]:
        uptime = (datetime.now() - self._start_time).seconds if self._start_time else 0
        return {
            "running": self._running,
            "uptime_seconds": uptime,
            "cycles": self._cycle_count,
            "curiosity_queue": self.curiosity.queue_size(),
            "active_goals": self.self_director.goal_count(),
            "scheduled_tasks": self.scheduler.task_count(),
            "notifications_sent": self.notifier.count(),
        }
