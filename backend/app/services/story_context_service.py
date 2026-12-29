"""Normalized, owner-scoped memory context builder for story generation."""

import json
import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.media import MediaAsset
from app.models.memory import (
    MemoryCollection,
    MemoryItem,
    MemoryItemMedia,
    MemoryQuestion,
)

# Safe keys from media metadata to include; never include raw storage paths, tokens, or URLs.
_ALLOWED_MEDIA_METADATA_KEYS = ("width", "height", "duration_seconds", "camera_make", "camera_model")


class StoryContextService:
    def __init__(self, session: AsyncSession, *, max_context_chars: int = 16000) -> None:
        self.session = session
        self.max_context_chars = max_context_chars

    async def build_for_memory(self, user_id: uuid.UUID, memory_item_id: uuid.UUID) -> dict[str, Any]:
        item = await self._load_owned_memory(user_id, memory_item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Memory item not found")

        context: dict[str, Any] = {
            "source_type": "memory",
            "memory": self._serialize_memory(item),
            "collection": self._serialize_collection(item.collection) if item.collection else None,
            "notes": [item.notes.strip()] if item.notes and item.notes.strip() else [],
            "answers": self._serialize_answers(item.questions, user_id),
            "media": self._serialize_media(item.media_links, user_id),
        }
        return self._enforce_size_limit(context)

    async def build_for_collection(
        self, user_id: uuid.UUID, collection_id: uuid.UUID
    ) -> dict[str, Any]:
        collection = await self._load_owned_collection(user_id, collection_id)
        if collection is None:
            raise HTTPException(status_code=404, detail="Memory collection not found")

        items = sorted(
            collection.items,
            key=lambda m: (m.memory_date, m.created_at),
        )
        memories_payload = []
        all_notes: list[str] = []
        all_answers: list[dict[str, str]] = []
        all_media: list[dict[str, Any]] = []

        for item in items:
            if item.user_id != user_id:
                continue
            memories_payload.append(self._serialize_memory(item))
            if item.notes and item.notes.strip():
                all_notes.append(f"[{item.memory_date.isoformat()}] {item.notes.strip()}")
            all_answers.extend(self._serialize_answers(item.questions, user_id))
            all_media.extend(self._serialize_media(item.media_links, user_id))

        # Include any legacy collection-level questions owned by this collection.
        all_answers.extend(self._serialize_answers(collection.questions, user_id))

        context: dict[str, Any] = {
            "source_type": "collection",
            "collection": self._serialize_collection(collection),
            "memories": memories_payload,
            "notes": all_notes,
            "answers": all_answers,
            "media": all_media,
        }
        return self._enforce_size_limit(context)

    async def _load_owned_memory(
        self, user_id: uuid.UUID, memory_item_id: uuid.UUID
    ) -> MemoryItem | None:
        statement = (
            select(MemoryItem)
            .where(MemoryItem.id == memory_item_id, MemoryItem.user_id == user_id)
            .options(
                selectinload(MemoryItem.collection),
                selectinload(MemoryItem.questions).selectinload(MemoryQuestion.answers),
                selectinload(MemoryItem.media_links)
                .selectinload(MemoryItemMedia.media)
                .selectinload(MediaAsset.metadata_record),
            )
        )
        return await self.session.scalar(statement)

    async def _load_owned_collection(
        self, user_id: uuid.UUID, collection_id: uuid.UUID
    ) -> MemoryCollection | None:
        statement = (
            select(MemoryCollection)
            .where(MemoryCollection.id == collection_id, MemoryCollection.user_id == user_id)
            .options(
                selectinload(MemoryCollection.questions).selectinload(MemoryQuestion.answers),
                selectinload(MemoryCollection.items)
                .selectinload(MemoryItem.questions)
                .selectinload(MemoryQuestion.answers),
                selectinload(MemoryCollection.items)
                .selectinload(MemoryItem.media_links)
                .selectinload(MemoryItemMedia.media)
                .selectinload(MediaAsset.metadata_record),
            )
        )
        return await self.session.scalar(statement)

    @staticmethod
    def _serialize_collection(collection: MemoryCollection) -> dict[str, Any]:
        return {
            "title": collection.title,
            "type": collection.collection_type,
            "description": collection.description,
            "start_date": collection.start_date.isoformat() if collection.start_date else None,
            "end_date": collection.end_date.isoformat() if collection.end_date else None,
        }

    @staticmethod
    def _serialize_memory(item: MemoryItem) -> dict[str, Any]:
        return {
            "title": item.title,
            "date": item.memory_date.isoformat(),
            "description": item.description,
            "location": item.location_name,
            "started_at": item.started_at.isoformat() if item.started_at else None,
            "ended_at": item.ended_at.isoformat() if item.ended_at else None,
            "user_notes": item.notes if item.notes and item.notes.strip() else None,
        }

    @staticmethod
    def _serialize_answers(
        questions: list[MemoryQuestion], user_id: uuid.UUID
    ) -> list[dict[str, str]]:
        output: list[dict[str, str]] = []
        for question in sorted(questions, key=lambda q: q.display_order):
            for answer in question.answers:
                if answer.user_id == user_id and answer.answer and answer.answer.strip():
                    output.append(
                        {
                            "question": question.question,
                            "answer": answer.answer.strip(),
                            "source": "user_provided",
                        }
                    )
        return output

    @staticmethod
    def _serialize_media(
        links: list[MemoryItemMedia], user_id: uuid.UUID
    ) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for link in sorted(links, key=lambda ln: ln.position):
            media = link.media
            if media is None or media.user_id != user_id:
                continue
            entry: dict[str, Any] = {
                "id": str(media.id),
                "type": media.category,
                "captured_at": media.captured_at.isoformat() if media.captured_at else None,
                "source": "metadata",
            }
            if media.description and media.description.strip():
                entry["description"] = media.description.strip()
            if media.metadata_record and isinstance(media.metadata_record.metadata_json, dict):
                extracted = {
                    key: media.metadata_record.metadata_json[key]
                    for key in _ALLOWED_MEDIA_METADATA_KEYS
                    if key in media.metadata_record.metadata_json
                    and media.metadata_record.metadata_json[key] is not None
                }
                if extracted:
                    entry["extracted_metadata"] = extracted
            output.append(entry)
        return output

    def _enforce_size_limit(self, context: dict[str, Any]) -> dict[str, Any]:
        serialized = json.dumps(context, ensure_ascii=False)
        if len(serialized) <= self.max_context_chars:
            return context
        raise HTTPException(
            status_code=413,
            detail=(
                "Selected memory context exceeds the maximum allowed size for story generation. "
                "Try generating from a single memory or shorter collection."
            ),
        )
