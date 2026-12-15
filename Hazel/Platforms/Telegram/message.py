from typing import Optional

from pyrogram import types
from pyrogram.types import Message
from .inline import InlineMethods


class MessageMethods:
    def __init__(self, message: Message | types.InlineQuery) -> None:
        self.message = message

    async def delete(
        self,
        business_connection_id: Optional[str] = None,
        revoke: bool = True,
        **kwargs
    ) -> bool:
        if not isinstance(self.message, Message):
            raise ValueError("Delete method is only supported for Message objects.")
        if not self.message.chat or not self.message.id:
            return False

        bc_id = business_connection_id or getattr(self.message, "business_connection_id", None)

        if bc_id:
            result = await self.message._client.delete_business_messages(
                business_connection_id=bc_id,
                message_ids=[self.message.id],
                **kwargs
            )
            return bool(result)

        return bool(await self.message.delete(revoke=revoke, **kwargs))

    async def edit(
        self,
        text: str,
        business_connection_id: Optional[str] = None,
        **kwargs
    ) -> Optional[Message]:

        if not isinstance(self.message, Message):
            raise ValueError("Edit method is only supported for Message objects.")

        chat_id = self.message.chat.id if self.message.chat else None
        if not chat_id or not self.message.id:
            return None

        params = {
            "chat_id": chat_id,
            "message_id": self.message.id,
            "text": text,
            **kwargs
        }

        bc_id = business_connection_id or getattr(self.message, "business_connection_id", None)
        if bc_id:
            params["business_connection_id"] = bc_id

        return await self.message._client.edit_message_text(**params)

    async def reply(
        self,
        text: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        **kwargs
    ) -> Optional[Message]:
        "supports replying to both messages and inline queries"
        if isinstance(self.message, Message):
            return await self.message.reply(text=text, **kwargs)
        else:
            if isinstance(kwargs.get("reply_markup"), types.InlineKeyboardMarkup):
                return await InlineMethods(self.message).answer_text(
                    title or "No title",
                    text,
                    description or "",
                    **kwargs
                )
            else:
                kwargs.pop("reply_markup", None)
                return await InlineMethods(self.message).answer_text(
                    title or "No title",
                    text,
                    description or "",
                    **kwargs
                )
