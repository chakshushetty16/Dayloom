"""Opt-in live end-to-end story flow test against the configured AI provider (Ollama).

Skipped during normal `pytest` runs. Run explicitly with:
    RUN_LIVE_AI_TESTS=1 pytest -s -v tests/test_phase4_live_ollama.py
"""

import os
import time
from datetime import date

import pytest

from app.core.config import get_settings
from app.integrations.ai.registry import get_ai_provider
from app.models.memory import MemoryItem
from app.models.user import User
from app.schemas.story import (
    ImproveSectionRequest,
    StoryGenerateRequest,
    StoryRegenerateRequest,
)
from app.services.story_service import StoryService

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_AI_TESTS") != "1",
    reason="Set RUN_LIVE_AI_TESTS=1 to run live Ollama end-to-end timing test.",
)


async def test_live_full_story_flow_with_timing(test_database):
    """Run generate -> improve-section -> regenerate -> revisions -> restore and print timings."""
    settings = get_settings()
    provider = get_ai_provider(settings)
    health = await provider.health_check()
    assert health.healthy, f"Configured provider not healthy: {health.detail}"

    async with test_database() as session:
        user = User(email="live-ai-test@example.com", is_active=True)
        session.add(user)
        await session.flush()

        memory = MemoryItem(
            user_id=user.id,
            title="Morning Hike",
            memory_date=date(2026, 12, 28),
            location_name="Mount Abu",
            description="Went to trip",
            notes="It was quiet and cool. Had chai at a small stall before heading home.",
        )
        session.add(memory)
        await session.commit()

        service = StoryService(session, settings, provider=provider)
        total_start = time.perf_counter()

        # 1. Generate initial story
        t0 = time.perf_counter()
        story, job = await service.generate_story(
            user.id,
            StoryGenerateRequest(
                memory_item_id=memory.id,
                story_type="personal_memory",
                tone="warm",
                narration_style="first_person",
                length="medium",
                language="en",
                instructions=(
                    "Weave the date, location, description, and notes into a natural "
                    "flowing paragraph without inventing new facts."
                ),
            ),
        )
        gen_ms = int((time.perf_counter() - t0) * 1000)
        assert job.status == "completed"
        assert story.status == "completed"
        assert story.content.get("sections"), "Expected at least one generated section"
        first_section_id = story.content["sections"][0]["id"]
        print(f"\n[1/4] generate        : {gen_ms} ms | provider={story.provider} model={story.model}")
        print(f"      title           : {story.title}")
        print(f"      section-1       : {story.content['sections'][0]['content']}")

        # 2. Improve the first section using the generated story as input
        t0 = time.perf_counter()
        improved = await service.improve_section(
            user.id,
            story.id,
            ImproveSectionRequest(
                section_id=first_section_id,
                instruction="Make it slightly simpler and clearer without inventing details.",
            ),
        )
        improve_ms = int((time.perf_counter() - t0) * 1000)
        print(f"[2/4] improve-section : {improve_ms} ms")
        print(f"      revised         : {improved.content['sections'][0]['content']}")

        # 3. Regenerate the full story with a different tone/style
        t0 = time.perf_counter()
        regen_story, regen_job = await service.regenerate_story(
            user.id,
            story.id,
            StoryRegenerateRequest(
                tone="reflective",
                length="medium",
                instructions="Keep it grounded strictly in the provided memory facts.",
                confirm_overwrite=True,
            ),
        )
        regen_ms = int((time.perf_counter() - t0) * 1000)
        assert regen_job.status == "completed"
        print(f"[3/4] regenerate      : {regen_ms} ms")
        print(f"      regenerated     : {regen_story.content['sections'][0]['content']}")

        # 4. Verify all 3 revisions exist and restore v1
        revisions = await service.revisions.list_revisions(user.id, story.id)
        assert [r.version for r in revisions] == [3, 2, 1]
        v1 = revisions[-1]
        restored = await service.revisions.restore_revision(user.id, story.id, v1.id)
        assert restored.title == story.title
        final_revisions = await service.revisions.list_revisions(user.id, story.id)
        assert len(final_revisions) == 4
        total_ms = int((time.perf_counter() - total_start) * 1000)
        print(f"[4/4] revisions       : {len(final_revisions)} total (restored v1 -> v4)")
        print(f"TOTAL FLOW TIME       : {total_ms} ms")
