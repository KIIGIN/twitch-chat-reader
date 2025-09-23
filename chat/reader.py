import asyncio
from typing import Callable, Awaitable, Optional

import aiohttp
from playwright.async_api import (
    TimeoutError as PlaywrightTimeout,
    async_playwright,
    Browser,
    Page,
    Locator,
    Playwright,
)

from chat.events import CommentEvent, ConnectEvent


class TwitchChatReader:
    CHAT_MESSAGE_SELECTOR = '[data-a-target="chat-line-message"]'
    USERNAME_SELECTOR = '[data-a-target="chat-message-username"]'
    BODY_SELECTOR = '[data-a-target="chat-line-message-body"]'

    def __init__(self, channel_name: str) -> None:
        self.channel_name: str = channel_name

        self._last_message_key: Optional[str] = None

        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._page: Optional[Page] = None

        self._is_connected: bool = False
        self._message_task: Optional[asyncio.Task] = None

        self._connect_handlers: list[Callable[[ConnectEvent], Awaitable[None]]] = []
        self._comment_handlers: list[Callable[[CommentEvent], Awaitable[None]]] = []

    async def start(self) -> None:
        await self._connect_to_chat()
        await self._emit_connected()

        self._message_task = asyncio.create_task(self._message_loop())

    async def stop(self) -> None:
        self._is_connected = False

        if self._message_task and not self._message_task.done():
            self._message_task.cancel()
            try:
                await self._message_task
            except asyncio.CancelledError:
                pass
            finally:
                self._message_task = None

        if self._browser:
            await self._browser.close()
            self._browser = None
            self._page = None

        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    def on_connect(
        self, func: Callable[[ConnectEvent], Awaitable[None]],
    ) -> None:
        if not callable(func):
            raise TypeError("on_connect expects a callable.")
        self._connect_handlers.append(func)

    def on_comment(
        self, func: Callable[[CommentEvent], Awaitable[None]],
    ) -> None:
        if not callable(func):
            raise TypeError("on_comment expects a callable.")
        self._comment_handlers.append(func)

    async def _connect_to_chat(self) -> None:
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._page = await self._browser.new_page()

        try:
            await self._page.goto(
                url=f"https://www.twitch.tv/{self.channel_name}/chat",
                wait_until="load",
                timeout=60_000,
            )
        except PlaywrightTimeout as e:
            raise RuntimeError("Page load timeout.") from e

        self._is_connected = True

    async def _emit_connected(self) -> None:
        for handler in self._connect_handlers:
            await handler(ConnectEvent())

    async def _message_loop(self) -> None:
        while self._is_connected:
            all_messages = await self._get_all_messages()
            new_messages = self._filter_new_messages(all_messages)

            for message in new_messages:
                for handler in self._comment_handlers:
                    await handler(message)

            await asyncio.sleep(1)

    async def _get_all_messages(self) -> list[CommentEvent]:
        if not self._page:
            return []

        # Collect visible chat messages
        messages: list[CommentEvent] = []
        try:
            chat_messages: list[Locator] = await self._page.locator(
                self.CHAT_MESSAGE_SELECTOR,
            ).all()
        except PlaywrightTimeout:
            return messages

        for msg in chat_messages:
            try:
                username = await msg.locator(self.USERNAME_SELECTOR).text_content()
                comment = await msg.locator(self.BODY_SELECTOR).text_content()
            except PlaywrightTimeout:
                continue

            if not username or not comment:
                continue

            username = username.strip()
            comment = comment.strip()
            if username and comment:
                messages.append(CommentEvent(username, comment))

        return messages

    def _filter_new_messages(self, messages: list[CommentEvent]) -> list[CommentEvent]:
        if not messages:
            return []

        keys = [f"{m.username}:{m.comment}" for m in messages]

        start_idx = -1
        if self._last_message_key:
            # Find the last occurrence of the previously processed message
            for i in range(len(keys) - 1, -1, -1):
                if keys[i] == self._last_message_key:
                    start_idx = i
                    break

        new_messages = messages[start_idx + 1:]

        if messages:
            self._last_message_key = keys[-1]

        return new_messages
