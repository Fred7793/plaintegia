"""Stores the main asyncio event loop so background threads can schedule coroutines on it."""
import asyncio

_main_loop: asyncio.AbstractEventLoop | None = None


def store_main_loop() -> None:
    global _main_loop
    _main_loop = asyncio.get_event_loop()


def run_coroutine_from_thread(coro) -> None:
    """Schedule *coro* on the main event loop from any thread. Fire-and-forget."""
    if _main_loop is not None and _main_loop.is_running():
        asyncio.run_coroutine_threadsafe(coro, _main_loop)
    else:
        # Fallback: no main loop stored yet — discard silently
        pass
