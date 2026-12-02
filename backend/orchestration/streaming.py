import asyncio
import json
from collections.abc import AsyncIterator

from backend.database.repository import TaskRepository


async def task_event_stream(repository: TaskRepository, task_id: str) -> AsyncIterator[str]:
    emitted: set[str] = set()
    while True:
        events = repository.list_events(task_id)
        for event in events:
            if event.id not in emitted:
                emitted.add(event.id)
                yield f"data: {json.dumps(event.model_dump(mode='json'))}\n\n"
        await asyncio.sleep(0.25)
