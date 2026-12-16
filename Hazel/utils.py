import asyncio
import io
import sys
from typing import Any

from pyrogram.client import Client
from pyrogram.types import Message, InlineQuery

from Hazel import SQLClient, Tele


async def aexec(code: str, app: Client, m: Message | InlineQuery) -> Any:
    """Asynchronously execute arbitrary Python code in an isolated scope"""
    code = code.replace("r$4", "return")
    old_stdout = sys.stdout
    sys.stdout = buffer = io.StringIO()
    local_vars = {}

    try:
        exec(
            "async def __aexec_func(app, m, r, from, chat_id, loop):\n"
            "    p, here = print, chat_id\n" + "\n".join(f"    {l}" for l in code.split("\n")),
            globals(),
            local_vars,
        )
        func = local_vars["__aexec_func"]
        result = await func(
            app,
            m,
            m.reply_to_message if isinstance(m, Message) else None,
            m.from_user,
            m.chat.id if isinstance(m, Message) else None,  # type: ignore
            asyncio.get_running_loop(),
        )
    finally:
        sys.stdout = old_stdout

    output = buffer.getvalue()
    return output, result

    output = buffer.getvalue()
    return output, result
