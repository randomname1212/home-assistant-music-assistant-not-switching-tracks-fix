# Root cause in Music Assistant 2.10.14

All line numbers refer to the **2.10.14** source tree. The patch modifies the first four areas;
the HA integration is context only.

## 1. Spotify/Soloist permits one stream

`music_assistant/providers/spotify/provider.py:284-294`:

```python
def max_concurrent_streams(self) -> int:
    ...
    if self.get_setup_value(CONF_PLAYBACK_BACKEND) == BACKEND_SOLOIST:
        return 1
    return 3
```

The Soloist backend runs one `soloist --single-track` process per item, so one source-stream
slot is the correct, intentional limit for this backend. The 1 is not a bug and is not changed by
this patch.

## 2. The slot is a semaphore with a 15 s playback budget

`music_assistant/models/music_provider.py:202-265`:

```python
self._stream_semaphore = asyncio.BoundedSemaphore(max_concurrent_streams)

@asynccontextmanager
async def acquire_stream_slot(self, wait_timeout):
    ...
    async with asyncio.timeout(wait_timeout):
        await semaphore.acquire()
    ...
```

`music_assistant/controllers/streams/constants.py:171-174`:

```python
STREAM_SLOT_WAIT_TIMEOUT: Final[float] = 5.0
STREAM_SLOT_PLAYBACK_WAIT_TIMEOUT: Final[float] = 15.0
```

A real playback start therefore waits up to 15 s for the semaphore.

## 3. A paused queue keeps its source session open

The pause path schedules an auto-stop after 30 s
(`music_assistant/controllers/player_queues/controller.py:736-759`), but the slot is only
released when the queue's session is ended and its buffers are cleared. The comment at
`controller.py:1849-1857` is explicit:

> an open session keeps the item buffers producing, which holds a provider's live session open
> long after the queue was told to stop

In the observed failure, the pause watch did not fire at the 30 s mark; the stream stayed open
until the track's natural EOF, 3 m 46 s later. The same issue reproduced as intermittent in a
later run (it did fire after ~31 s), so the trigger is state-dependent. See
[PAUSE_WATCH_ISSUE.md](PAUSE_WATCH_ISSUE.md). This is a separate issue, not fixed here.

## 4. Buffer cleanup only walks the same queue

`music_assistant/controllers/player_queues/queue_loader.py:1148-1224`:

```python
async def _abort_superseded_source_buffers(self, queue_item, seek_position_ms=0):
    queue_data = self._queue_data.get(queue_item.queue_id)
    items = tuple(queue_data.items) if queue_data else ()
    ...
    for item in items:
        ...
        await self._abort_source_buffer(item, queue_item)
```

It only considers `queue_item.queue_id` — the queue that is starting. A play dispatched to a
different queue cannot abort the buffer held by the other queue.

## 5. The HA integration can dispatch the play to another queue

`homeassistant/components/music_assistant/media_player.py:616-624` (HA 2026.11.3):

```python
if queue := self.mass.player_queues.get(self.player.active_source):
    queue_id = queue.queue_id
else:
    queue_id = self.player_id
await self.mass.player_queues.play_media(queue_id, ...)
```

When a player's `active_source` is a group/another queue, the play lands on that queue. This is
how a request intended for one player can compete with a stream held by a different queue. The
integration is a thin client and is **not modified** by this patch.

## What the code lacked

There was no provider-level record of **which queue/buffer currently holds a slot**, so the queue
layer could not:

- identify a paused holder and stop it to hand the slot over;
- identify a playing realtime holder and refuse immediately with its name;
- identify a speculative preload and release only that buffer.

The patch adds that record and uses it in the queue layer. It does not change the slot count,
the semaphore budget, or Spotify's account policy.
