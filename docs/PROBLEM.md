# Problem

## Summary

On Music Assistant server **2.10.14**, a Spotify playback request can block for **15 seconds**
and then fail when another Music Assistant queue already holds the account's single Spotify
Soloist stream:

```
Spotify has reached its limit of 1 concurrent source streams after waiting 15 seconds.
```

The failure is not a slow Spotify download or a slow network. The source itself normally starts
in about 1.5–1.9 seconds. The request is waiting for the provider's source-stream semaphore
because another queue is still holding the only slot.

## Reproduction

Environment:

- Music Assistant 2.10.14
- Spotify provider on the **Soloist** backend
- one Spotify account
- at least two Music Assistant players/queues (for example two AirPlay players)

Steps:

1. Start Spotify playback on player A.
2. Pause player A.
3. Start different Spotify content on player B.

Before the patch:

- player B waits 15 s;
- then fails with the stream-limit error;
- player A's paused stream may still be holding the slot (or is only released by a later
  30-second pause watch/EOF).

The same 15 s wait occurs if player A is actively playing and the user tries to start player B.
A second stream is impossible with one Spotify account, but the user should not wait 15 s for a
generic error.

## Measured behaviour

From the 2.10.14 add-on log used for the investigation:

- seven failed playback requests over a 9-minute window;
- every failure waited **15.03–15.08 s**;
- every failure targeted a different queue from the one holding the Spotify stream;
- a request that targeted the holding queue itself cleared its buffers and started in **1.53 s**.

Normal successful starts measured in the same log:

- buffer ready: **1.47–1.86 s**;
- `Start Streaming queue track`: **2.35–2.67 s** from the request.

The 15 s delay is therefore a queue/slot ownership problem, not a source-performance problem.

## Why it matters

- A track change can feel hung for 15 s and then fail.
- A paused queue can keep the Spotify account's only stream occupied.
- The user has no actionable information about which player holds the stream.

## Scope of this repository

This patch addresses:

- cross-queue slot ownership in the queue/stream layer;
- handing a slot over from a **paused** holder;
- refusing a **playing** holder immediately with a named error;
- releasing a speculative preload buffer instead of stopping a playing queue;
- preserving normal same-queue skips and non-1-slot providers.

It deliberately does **not**:

- change Spotify's one-stream rule or `max_concurrent_streams`;
- add a second Spotify stream;
- fix the separate, intermittent pause-watch bug (`MA-PAUSE-WATCH-01`);
- handle two Spotify provider instances on one account.
