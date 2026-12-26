

import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Any

import httpx


logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv(
    "REACHY_MINI_BACKEND_URL",
    "http://192.168.1.214:8020",
).rstrip("/")


class ConversationRecorder:
    """Persist conversation transcripts without blocking the realtime loop."""

    def __init__(self) -> None:
        self._conversation_id: int | None = None
        self._queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._worker: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Create the backend conversation and start the writer."""
        if self._worker is not None:
            return

        self._worker = asyncio.create_task(
            self._writer_loop(),
            name="conversation-recorder",
        )

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    f"{BACKEND_URL}/api/conversations",
                    json={
                        "title": None,
                        "summary": None,
                        "metadata": {
                            "source": "winston",
                        },
                    },
                )
                response.raise_for_status()

                self._conversation_id = response.json()["id"]

                logger.info(
                    "Created backend conversation id=%s",
                    self._conversation_id,
                )

        except httpx.HTTPError as exc:
            logger.warning(
                "Could not create backend conversation: %s",
                exc,
            )

    def record(
        self,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Queue one completed transcript for persistence."""
        content = content.strip()

        if not content:
            return

        self._queue.put_nowait(
            {
                "role": role,
                "content": content,
                "metadata": metadata or {},
            }
        )

    async def _writer_loop(self) -> None:
        """Persist queued messages in the background."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            while True:
                message = await self._queue.get()

                try:
                    if self._conversation_id is None:
                        logger.debug(
                            "Skipping persistence because no conversation exists"
                        )
                        continue

                    response = await client.post(
                        f"{BACKEND_URL}/api/conversations/"
                        f"{self._conversation_id}/messages",
                        json=message,
                    )
                    response.raise_for_status()

                except httpx.HTTPError as exc:
                    logger.warning(
                        "Could not persist conversation message: %s",
                        exc,
                    )

                finally:
                    self._queue.task_done()

    async def shutdown(self) -> None:
        """Flush pending messages and mark the conversation ended."""
        try:
            await asyncio.wait_for(
                self._queue.join(),
                timeout=3.0,
            )
        except asyncio.TimeoutError:
            logger.warning("Timed out flushing conversation messages")

        if self._conversation_id is not None:
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.put(
                        f"{BACKEND_URL}/api/conversations/"
                        f"{self._conversation_id}",
                        json={
                            "ended_at": datetime.now(timezone.utc).isoformat(),
                        },
                    )
                    response.raise_for_status()

            except httpx.HTTPError as exc:
                logger.warning(
                    "Could not close backend conversation: %s",
                    exc,
                )

        if self._worker is not None:
            self._worker.cancel()

            try:
                await self._worker
            except asyncio.CancelledError:
                pass