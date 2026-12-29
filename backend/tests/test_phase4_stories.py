"""Phase 4 story generation, context builder, provider registry, and API tests."""

import uuid
from datetime import UTC, date, datetime

import pytest
from fastapi import HTTPException

from app.core.config import Settings
from app.core.security import create_access_token, hash_secret
from app.integrations.ai.base import (
    AIConsentRequiredError,
    AIGenerationResult,
    AIHealthStatus,
    AIInvalidOutputError,
    AIProviderNotConfigured,
    AIProviderTimeout,
)
from app.integrations.ai.providers._json import parse_json_object
from app.integrations.ai.registry import ensure_external_consent, get_ai_provider
from app.models.auth_session import AuthSession
from app.models.media import MediaAsset, MediaMetadata
from app.models.memory import MemoryAnswer, MemoryCollection, MemoryItem, MemoryItemMedia, MemoryQuestion
from app.models.user import User
from app.schemas.story import (
    ImproveSectionRequest,
    StoryContent,
    StoryCreateDraftRequest,
    StoryGenerateRequest,
    StoryRegenerateRequest,
    StorySection,
    StoryUpdateRequest,
)
from app.services.story_context_service import StoryContextService
from app.services.story_service import StoryService


class FakeAIProvider:
    def __init__(
        self,
        *,
        name: str = "ollama",
        model: str = "fake-local",
        is_external: bool = False,
        response_data: dict | None = None,
        error: Exception | None = None,
        fail_times: int = 0,
    ) -> None:
        self.name = name
        self.model = model
        self.is_external = is_external
        self.response_data = response_data
        self.error = error
        self.fail_times = fail_times
        self.calls = 0

    async def generate_text(self, *, system_prompt: str, user_prompt: str, temperature: float = 0.4):
        self.calls += 1
        if self.error:
            raise self.error
        return AIGenerationResult(provider=self.name, model=self.model, text="ok", duration_ms=5)

    async def generate_structured_output(
        self, *, system_prompt: str, user_prompt: str, schema: dict, temperature: float = 0.3
    ) -> AIGenerationResult:
        self.calls += 1
        if self.error and self.calls <= (self.fail_times or 999):
            raise self.error
        data = self.response_data or {
            "title": "A Day at the Beach",
            "subtitle": "Family trip",
            "sections": [
                {
                    "id": "section-1",
                    "heading": "The Moment",
                    "content": "We spent a day together at the beach.",
                },
                {
                    "id": "section-2",
                    "heading": "Looking Back",
                    "content": "It was our first trip together in years.",
                },
            ],
        }
        return AIGenerationResult(
            provider=self.name,
            model=self.model,
            text="{}",
            data=data,
            usage={"prompt_tokens": 42, "completion_tokens": 28},
            duration_ms=12,
        )

    async def health_check(self) -> AIHealthStatus:
        return AIHealthStatus(
            provider=self.name,
            model=self.model,
            configured=True,
            healthy=True,
            is_external=self.is_external,
        )


async def _user(session, email: str) -> User:
    user = User(email=email, is_active=True)
    session.add(user)
    await session.commit()
    return user


async def _auth_headers(session, settings: Settings, user: User) -> tuple[dict[str, str], dict[str, str]]:
    auth_session = AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_secret(f"refresh-{uuid.uuid4()}"),
        expires_at=datetime(2030, 1, 1, tzinfo=UTC),
    )
    session.add(auth_session)
    await session.commit()
    access = create_access_token(user.id, auth_session.id, settings)
    csrf = "csrf-phase4-token"
    return {"dayloom_access": access, "dayloom_csrf": csrf}, {"X-CSRF-Token": csrf}


async def _seed_memory(session, user: User, *, with_collection: bool = True):
    collection = None
    if with_collection:
        collection = MemoryCollection(
            user_id=user.id,
            title="Goa Trip",
            collection_type="trip",
            start_date=date(2026, 8, 15),
            end_date=date(2026, 8, 18),
        )
        session.add(collection)
        await session.flush()

    memory = MemoryItem(
        user_id=user.id,
        collection_id=collection.id if collection else None,
        title="A Day at the Beach",
        description="A family trip to the beach",
        notes="We went together as a family.",
        memory_date=date(2026, 8, 15),
        location_name="Goa",
    )
    session.add(memory)
    await session.flush()

    question = MemoryQuestion(
        memory_item_id=memory.id,
        question="What made this moment special?",
        question_type="text",
        display_order=0,
    )
    session.add(question)
    await session.flush()
    session.add(
        MemoryAnswer(
            question_id=question.id,
            user_id=user.id,
            answer="It was our first trip together in years.",
        )
    )

    media = MediaAsset(
        user_id=user.id,
        original_filename="beach.jpg",
        mime_type="image/jpeg",
        category="photo",
        file_size=1024,
        storage_provider="google_drive",
        storage_file_id="secret-drive-file-id-must-not-leak",
        captured_at=datetime(2026, 8, 15, 10, 30, tzinfo=UTC),
        description="Family at the beach",
    )
    session.add(media)
    await session.flush()
    session.add(
        MediaMetadata(
            media_id=media.id,
            metadata_json={"width": 1200, "height": 800, "raw_drive_token": "should-not-appear"},
        )
    )
    session.add(MemoryItemMedia(memory_item_id=memory.id, media_id=media.id, position=0))
    await session.commit()
    return memory, collection, media


def test_provider_registry_and_consent():
    empty_settings = Settings(_env_file=None, ai_provider="", ai_model="")
    with pytest.raises(AIProviderNotConfigured):
        get_ai_provider(empty_settings)

    ollama_settings = Settings(_env_file=None, ai_provider="ollama", ai_model="llama3.2")
    provider = get_ai_provider(ollama_settings)
    assert provider.name == "ollama"
    assert provider.is_external is False

    # External provider requires API key and explicit consent
    openai_settings = Settings(
        _env_file=None,
        ai_provider="openai",
        ai_model="gpt-4o-mini",
        ai_api_key="test-key-only",
        ai_external_consent_required=True,
    )
    ext = get_ai_provider(openai_settings)
    assert ext.is_external is True
    with pytest.raises(AIConsentRequiredError):
        ensure_external_consent(ext, openai_settings, external_processing_consent=False)
    ensure_external_consent(ext, openai_settings, external_processing_consent=True)


def test_parse_json_object_handles_code_fences_and_invalid():
    parsed = parse_json_object('```json\n{"title": "Test", "sections": []}\n```')
    assert parsed["title"] == "Test"

    with pytest.raises(AIInvalidOutputError):
        parse_json_object("not json at all")


async def test_context_builder_excludes_private_credentials_and_checks_ownership(test_database):
    async with test_database() as session:
        owner = await _user(session, "owner@example.com")
        other = await _user(session, "other@example.com")
        memory, collection, _ = await _seed_memory(session, owner)

        builder = StoryContextService(session)
        context = await builder.build_for_memory(owner.id, memory.id)
        assert context["memory"]["title"] == "A Day at the Beach"
        assert context["collection"]["title"] == "Goa Trip"
        assert context["notes"] == ["We went together as a family."]
        assert context["answers"][0]["answer"] == "It was our first trip together in years."
        assert context["media"][0]["description"] == "Family at the beach"
        assert context["media"][0]["extracted_metadata"] == {"width": 1200, "height": 800}

        serialized = str(context)
        assert "secret-drive-file-id-must-not-leak" not in serialized
        assert "should-not-appear" not in serialized

        col_context = await builder.build_for_collection(owner.id, collection.id)
        assert col_context["source_type"] == "collection"
        assert len(col_context["memories"]) == 1

        with pytest.raises(HTTPException) as exc:
            await builder.build_for_memory(other.id, memory.id)
        assert exc.value.status_code == 404


async def test_story_generation_editing_revisions_and_restore(test_database, test_settings):
    async with test_database() as session:
        owner = await _user(session, "story@example.com")
        other = await _user(session, "intruder@example.com")
        memory, collection, _ = await _seed_memory(session, owner)

        fake = FakeAIProvider()
        service = StoryService(session, test_settings, provider=fake)

        # Generate from memory
        story, job = await service.generate_story(
            owner.id,
            StoryGenerateRequest(
                memory_item_id=memory.id,
                story_type="personal_memory",
                tone="warm",
                idempotency_key="story-gen-key-0001",
            ),
        )
        assert job.status == "completed"
        assert story.status == "completed"
        assert story.provider == "ollama"
        assert story.model == "fake-local"
        assert fake.calls == 1

        # Idempotency returns same story and job without re-calling provider
        same_story, same_job = await service.generate_story(
            owner.id,
            StoryGenerateRequest(
                memory_item_id=memory.id,
                idempotency_key="story-gen-key-0001",
            ),
        )
        assert same_story.id == story.id
        assert same_job.id == job.id
        assert fake.calls == 1

        # Manual edit creates revision v2
        updated = await service.update_story(
            owner.id,
            story.id,
            StoryUpdateRequest(
                title="Edited Beach Day",
                content=StoryContent(
                    title="Edited Beach Day",
                    subtitle="Personal edit",
                    sections=[
                        StorySection(id="section-1", heading="Morning", content="Updated first."),
                        StorySection(id="section-2", heading="Afternoon", content="Kept second."),
                    ],
                ),
            ),
        )
        assert updated.title == "Edited Beach Day"

        # Improve single section preserves the untouched section
        improved_provider = FakeAIProvider(
            response_data={"id": "section-1", "heading": "Morning", "content": "Improved first."}
        )
        improve_service = StoryService(session, test_settings, provider=improved_provider)
        improved = await improve_service.improve_section(
            owner.id,
            story.id,
            ImproveSectionRequest(section_id="section-1", instruction="Make it simpler"),
        )
        sections_by_id = {s["id"]: s["content"] for s in improved.content["sections"]}
        assert sections_by_id["section-1"] == "Improved first."
        assert sections_by_id["section-2"] == "Kept second."

        # Revisions: v1 generated, v2 manual_edit, v3 section_improved
        revs = await service.revisions.list_revisions(owner.id, story.id)
        assert [r.version for r in revs] == [3, 2, 1]

        # Restore v1 creates v4 with original title
        restored = await service.revisions.restore_revision(owner.id, story.id, revs[-1].id)
        assert restored.title == "A Day at the Beach"
        revs_after = await service.revisions.list_revisions(owner.id, story.id)
        assert revs_after[0].version == 4
        assert revs_after[0].change_type == "restored"

        # Regenerate requires confirm_overwrite when content exists
        with pytest.raises(HTTPException) as exc:
            await service.regenerate_story(owner.id, story.id, StoryRegenerateRequest())
        assert exc.value.status_code == 409

        # Cross-user access denied
        with pytest.raises(HTTPException) as exc:
            await service.get_story(other.id, story.id)
        assert exc.value.status_code == 404

        # Generate from collection
        col_story, col_job = await service.generate_story(
            owner.id,
            StoryGenerateRequest(collection_id=collection.id, story_type="trip_story"),
        )
        assert col_job.status == "completed"
        assert col_story.collection_id == collection.id


async def test_manual_draft_and_failure_handling_without_ai(test_database, test_settings):
    async with test_database() as session:
        owner = await _user(session, "draft@example.com")
        memory, _, _ = await _seed_memory(session, owner)

        # No AI provider configured -> manual draft still works
        no_ai_service = StoryService(session, test_settings)
        draft = await no_ai_service.create_draft(
            owner.id,
            StoryCreateDraftRequest(
                memory_item_id=memory.id,
                title="Manual Draft",
                content=StoryContent(
                    title="Manual Draft",
                    sections=[StorySection(id="s1", content="Written by me.")],
                ),
            ),
        )
        assert draft.status == "draft"
        assert draft.provider is None

        # Missing provider returns 503 on generate
        with pytest.raises(HTTPException) as exc:
            await no_ai_service.generate_story(
                owner.id, StoryGenerateRequest(memory_item_id=memory.id)
            )
        assert exc.value.status_code == 503

        # Timeout failure marks job and story failed
        timeout_provider = FakeAIProvider(error=AIProviderTimeout("Timed out"))
        timeout_service = StoryService(session, test_settings, provider=timeout_provider)
        with pytest.raises(HTTPException) as exc:
            await timeout_service.generate_story(
                owner.id, StoryGenerateRequest(memory_item_id=memory.id)
            )
        assert exc.value.status_code == 504


async def test_story_api_endpoints_and_job_status(client, test_database, test_settings):
    async with test_database() as session:
        owner = await _user(session, "api@example.com")
        memory, _, _ = await _seed_memory(session, owner)
        cookies, csrf_headers = await _auth_headers(session, test_settings, owner)

    for key, value in cookies.items():
        client.cookies.set(key, value)

    # AI status works even when unconfigured and leaks no keys
    status_resp = await client.get("/api/v1/stories/ai/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["configured"] is False

    # Context preview
    ctx_resp = await client.get(f"/api/v1/stories/context?memory_item_id={memory.id}")
    assert ctx_resp.status_code == 200
    assert ctx_resp.json()["memory"]["title"] == "A Day at the Beach"

    # Inject fake provider and generate through HTTP endpoint
    client._transport.app.state.ai_provider = FakeAIProvider()  # type: ignore[attr-defined]
    gen_resp = await client.post(
        "/api/v1/stories/generate",
        headers=csrf_headers,
        json={"memory_item_id": str(memory.id), "story_type": "personal_memory"},
    )
    assert gen_resp.status_code == 202
    payload = gen_resp.json()
    assert payload["job_status"] == "completed"
    story_id = payload["story"]["id"]
    job_id = payload["job_id"]

    job_resp = await client.get(f"/api/v1/jobs/{job_id}")
    assert job_resp.status_code == 200
    assert job_resp.json()["status"] == "completed"

    list_resp = await client.get("/api/v1/stories")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    del_resp = await client.delete(f"/api/v1/stories/{story_id}", headers=csrf_headers)
    assert del_resp.status_code == 204
