from __future__ import annotations

import asyncio
from typing import Any


class RunBroker:
    """In-process pub/sub used to stream agent progress over SSE."""

    def __init__(self) -> None:
        self._subs: dict[int, set[asyncio.Queue[dict[str, Any]]]] = {}

    def subscribe(self, run_id: int) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=200)
        self._subs.setdefault(run_id, set()).add(queue)
        return queue

    def unsubscribe(self, run_id: int, queue: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subs.get(run_id)
        if subs and queue in subs:
            subs.discard(queue)
            if not subs:
                self._subs.pop(run_id, None)

    async def publish(self, run_id: int, event: dict[str, Any]) -> None:
        for queue in list(self._subs.get(run_id, set())):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                # slow consumer: drop oldest so the stream keeps moving
                try:
                    queue.get_nowait()
                    queue.put_nowait(event)
                except Exception:
                    pass


broker = RunBroker()