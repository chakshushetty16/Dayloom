"""Phase 3 journal service coverage using the isolated async SQLite fixture."""

import uuid
from datetime import UTC, date, datetime

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.security import create_access_token, hash_secret
from app.models.auth_session import AuthSession
from app.models.media import MediaAsset
from app.models.user import User
from app.schemas.memory import (
    CollectionCreate,
    CollectionUpdate,
    MemoryCreate,
    MemoryUpdate,
    QuestionCreate,
    QuestionUpdate,
)
from app.services.memory_service import MemoryService


async def _user(session, email: str) -> User:
    user = User(email=email, is_active=True)
    session.add(user)
    await session.commit()
    return user


async def _media(session, user_id, filename="photo.jpg") -> MediaAsset:
    media = MediaAsset(
        user_id=user_id,
        original_filename=filename,
        mime_type="image/jpeg",
        category="photo",
        file_size=123,
        storage_provider="google_drive",
        storage_file_id=f"drive-{uuid.uuid4()}",
        processing_status="uploaded",
        captured_at=datetime(2026, 12, 8, 10, tzinfo=UTC),
    )
    session.add(media)
    await session.commit()
    return media


async def test_collections_crud_date_validation_and_safe_delete(test_database):
    async with test_database() as session:
        user = await _user(session, "journal@example.com")
        service = MemoryService(session)
        collection = await service.create_collection(
            user.id,
            CollectionCreate(
                title="First week", collection_type="week", start_date=date(2026, 12, 7)
            ),
        )
        assert collection.end_date == date(2026, 12, 13)

        memory = await service.create_memory(
            user.id,
            MemoryCreate(
                title="Coffee", memory_date=date(2026, 12, 8), collection_id=collection.id
            ),
        )
        updated = await service.update_collection(
            user.id, collection.id, CollectionUpdate(title="A week together")
        )
        assert updated.title == "A week together" and updated.item_count == 1
        fetched = await service.get_collection(user.id, collection.id)
        listed, count = await service.list_collections(
            user.id,
            kind="week",
            date_from=date(2026, 12, 8),
            date_to=date(2026, 12, 9),
            search="together",
            page=1,
            page_size=10,
        )
        assert fetched.id == collection.id and count == 1 and listed[0].id == collection.id

        with pytest.raises(ValidationError):
            await service.create_collection(
                user.id,
                CollectionCreate(
                    title="Bad week", collection_type="week", start_date=date(2026, 12, 8)
                ),
            )

        await service.delete_collection(user.id, collection.id)
        standalone = await service.get_memory(user.id, memory.id)
        assert standalone.collection_id is None


async def test_memory_crud_filters_and_cross_user_isolation(test_database):
    async with test_database() as session:
        owner = await _user(session, "owner@example.com")
        stranger = await _user(session, "stranger@example.com")
        service = MemoryService(session)
        first = await service.create_memory(
            owner.id,
            MemoryCreate(
                title="Museum visit",
                notes="Saw the sculpture",
                memory_date=date(2026, 12, 8),
                location_name="Central museum",
            ),
        )
        second = await service.create_memory(
            owner.id, MemoryCreate(title="Lunch", memory_date=date(2026, 12, 9))
        )
        patched = await service.update_memory(
            owner.id, first.id, MemoryUpdate(title="Museum afternoon", description="Rainy day")
        )
        assert patched.title == "Museum afternoon"
        page, total = await service.list_memories(
            owner.id,
            page=1,
            page_size=10,
            date_from=date(2026, 12, 8),
            date_to=date(2026, 12, 8),
            search="museum",
            collection_id=None,
            collection_type=None,
            media_type=None,
        )
        assert total == 1 and page[0].id == first.id
        assert (await service.get_memory(owner.id, first.id)).notes == "Saw the sculpture"
        with pytest.raises(HTTPException) as error:
            await service.get_memory(stranger.id, first.id)
        assert error.value.status_code == 404
        await service.delete_memory(owner.id, second.id)
        with pytest.raises(HTTPException):
            await service.get_memory(owner.id, second.id)


async def test_media_attach_reorder_detach_preserves_asset(test_database):
    async with test_database() as session:
        user = await _user(session, "media-owner@example.com")
        other = await _user(session, "media-other@example.com")
        own_media = await _media(session, user.id)
        second_media = await _media(session, user.id, filename="second.jpg")
        other_media = await _media(session, other.id)
        service = MemoryService(session)
        memory = await service.create_memory(
            user.id, MemoryCreate(title="Moment", memory_date=date(2026, 12, 8))
        )
        refs = await service.attach_media(user.id, memory.id, [own_media.id])
        assert refs[0].media_id == own_media.id and refs[0].position == 0
        with pytest.raises(HTTPException) as error:
            await service.attach_media(user.id, memory.id, [other_media.id])
        assert error.value.status_code == 404
        with pytest.raises(HTTPException) as error:
            await service.attach_media(user.id, memory.id, [uuid.uuid4()])
        assert error.value.status_code == 404
        await service.attach_media(user.id, memory.id, [second_media.id])
        reordered = await service.reorder_media(user.id, memory.id, [second_media.id, own_media.id])
        assert [item.media_id for item in reordered] == [second_media.id, own_media.id]
        await service.detach_media(user.id, memory.id, own_media.id)
        assert await session.get(MediaAsset, own_media.id) is not None
        assert [item.media_id for item in await service.list_memory_media(user.id, memory.id)] == [
            second_media.id
        ]


async def test_questions_answers_validation_and_owner_checks(test_database):
    async with test_database() as session:
        owner = await _user(session, "qa-owner@example.com")
        stranger = await _user(session, "qa-stranger@example.com")
        service = MemoryService(session)
        memory = await service.create_memory(
            owner.id, MemoryCreate(title="Birthday", memory_date=date(2026, 12, 8))
        )
        question = await service.create_question(
            owner.id,
            memory.id,
            QuestionCreate(
                question_text="What was the highlight?",
                question_type="multiple_choice",
                options=["cake", "friends"],
                display_order=1,
            ),
        )
        question_list = await service.list_questions(owner.id, memory.id)
        assert len(question_list) == 1 and question_list[0].id == question.id
        answer = await service.put_answer(owner.id, question.id, "friends", None)
        assert answer.answer_text == "friends"
        updated = await service.put_answer(owner.id, question.id, "cake", {"note": "chocolate"})
        assert updated.id == answer.id and updated.answer_text == "cake"
        with pytest.raises(HTTPException) as error:
            await service.put_answer(owner.id, question.id, "music", None)
        assert error.value.status_code == 422
        changed = await service.update_question(
            owner.id,
            question.id,
            QuestionUpdate(display_order=2, question_text="What stood out?"),
        )
        assert changed.display_order == 2
        with pytest.raises(HTTPException) as error:
            await service.list_questions(stranger.id, memory.id)
        assert error.value.status_code == 404
        assert (await service.list_answers(owner.id, memory.id))[0]["answer"].answer_text == "cake"
        await service.delete_question(owner.id, question.id)
        assert await service.list_questions(owner.id, memory.id) == []
        assert await service.list_answers(owner.id, memory.id) == []


async def test_timeline_is_chronological_and_includes_attached_media(test_database):
    async with test_database() as session:
        user = await _user(session, "timeline@example.com")
        service = MemoryService(session)
        later = await service.create_memory(
            user.id, MemoryCreate(title="Later", memory_date=date(2026, 12, 9))
        )
        earlier = await service.create_memory(
            user.id, MemoryCreate(title="Earlier", memory_date=date(2026, 12, 8))
        )
        media = await _media(session, user.id)
        await service.attach_media(user.id, earlier.id, [media.id])
        rows, total = await service.list_memories(
            user.id,
            page=1,
            page_size=10,
            date_from=None,
            date_to=None,
            collection_id=None,
            collection_type=None,
            media_type=None,
            search=None,
        )
        assert total == 2
        assert [row.id for row in rows] == [earlier.id, later.id]
        assert rows[0].media[0].preview_url.endswith(f"/media/{media.id}/preview")
        filtered, filtered_total = await service.list_memories(
            user.id,
            page=1,
            page_size=1,
            date_from=date(2026, 12, 8),
            date_to=date(2026, 12, 9),
            collection_id=None,
            collection_type=None,
            media_type="photo",
            search=None,
        )
        assert filtered_total == 1 and filtered[0].id == earlier.id


async def test_memory_api_requires_csrf_and_returns_owner_scoped_timeline(
    client, test_database, test_settings
):
    async with test_database() as session:
        owner = await _user(session, "api-owner@example.com")
        stranger = await _user(session, "api-stranger@example.com")
        auth_session = AuthSession(
            user_id=owner.id,
            refresh_token_hash=hash_secret("test-refresh-token"),
            expires_at=datetime(2027, 1, 1, tzinfo=UTC),
        )
        session.add(auth_session)
        await session.commit()
        stranger_memory = await MemoryService(session).create_memory(
            stranger.id, MemoryCreate(title="Private", memory_date=date(2026, 12, 8))
        )

    csrf = "c" * 64
    access = create_access_token(owner.id, auth_session.id, test_settings)
    client.cookies.set("dayloom_access", access)
    client.cookies.set("dayloom_csrf", csrf)
    body = {"title": "API moment", "memory_date": "2026-12-08", "notes": "Saved"}
    denied = await client.post("/api/v1/memories/items", json=body)
    assert denied.status_code == 403

    created = await client.post("/api/v1/memories/items", json=body, headers={"X-CSRF-Token": csrf})
    assert created.status_code == 201
    memory_id = created.json()["id"]
    timeline = await client.get("/api/v1/memories/timeline")
    assert timeline.status_code == 200
    assert timeline.json()["items"][0]["id"] == memory_id
    hidden = await client.get(f"/api/v1/memories/items/{stranger_memory.id}")
    assert hidden.status_code == 404
