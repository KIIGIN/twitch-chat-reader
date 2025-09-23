import asyncio

from chat.reader import TwitchChatReader


async def reader_func():
    reader = TwitchChatReader("twitch_channel")

    @reader.on_connect
    async def handle_connect(event):
        print("Connected to chat!")

    @reader.on_comment
    async def handle_comment(event):
        print(f"{event.username} | {event.comment}")

    await reader.start()
    try:
        while True:
            await asyncio.sleep(60)
    finally:
        await reader.stop()


async def main():
    await asyncio.gather(reader_func())


asyncio.run(main())
