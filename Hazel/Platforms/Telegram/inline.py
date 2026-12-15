from typing import TYPE_CHECKING, Any

from pyrogram.types import (
    InlineQuery,
    InlineQueryResult,
    InlineQueryResultArticle,
    InlineQueryResultPhoto,
    InlineQueryResultVideo,
    InlineQueryResultAudio,
    InlineQueryResultDocument,
    InputTextMessageContent,
    InlineKeyboardMarkup
)

if TYPE_CHECKING:
    from Hazel.Platforms.Telegram import Telegram


class InlineMethods:
    def __init__(self, query: InlineQuery) -> None:
        self.query = query

    async def answer_text(
        self,
        title: str,
        text: str,
        description: str = "No description",
        reply_markup: InlineKeyboardMarkup | None = None,
        *content_args: Any,
        **kwargs: Any
    ):
        answer_kwargs = kwargs.pop("answer_kwargs", {})

        result = InlineQueryResultArticle(
            title=title,
            description=description,
            input_message_content=InputTextMessageContent(
                text,
                *content_args,
                **kwargs
            ),
            reply_markup=reply_markup
        )

        return await self.query.answer(
            results=[result],
            cache_time=0,
            **answer_kwargs
        )

    async def answer_photo(
        self,
        photo_url: str,
        thumb_url: str,
        title: str,
        description: str = "",
        caption: str = "",
        **kwargs: Any
    ):
        answer_kwargs = kwargs.pop("answer_kwargs", {})

        result = InlineQueryResultPhoto(
            photo_url=photo_url,
            thumb_url=thumb_url,
            title=title,
            description=description,
            caption=caption,
            **kwargs
        )

        return await self.query.answer(
            results=[result],
            cache_time=0,
            **answer_kwargs
        )

    async def answer_video(
        self,
        video_url: str,
        thumb_url: str,
        title: str,
        description: str = "",
        caption: str = "",
        **kwargs: Any
    ):
        answer_kwargs = kwargs.pop("answer_kwargs", {})

        result = InlineQueryResultVideo(
            video_url=video_url,
            mime_type="video/mp4",
            thumb_url=thumb_url,
            title=title,
            description=description,
            caption=caption,
            **kwargs
        )

        return await self.query.answer(
            results=[result],
            cache_time=0,
            **answer_kwargs
        )

    async def answer_audio(
        self,
        audio_url: str,
        title: str,
        caption: str = "",
        **kwargs: Any
    ):
        answer_kwargs = kwargs.pop("answer_kwargs", {})

        result = InlineQueryResultAudio(
            audio_url=audio_url,
            title=title,
            caption=caption,
            **kwargs
        )

        return await self.query.answer(
            results=[result],
            cache_time=0,
            **answer_kwargs
        )

    async def answer_document(
        self,
        document_url: str,
        title: str,
        mime_type: str,
        caption: str = "",
        **kwargs: Any
    ):
        answer_kwargs = kwargs.pop("answer_kwargs", {})

        result = InlineQueryResultDocument(
            document_url=document_url,
            title=title,
            mime_type=mime_type,
            caption=caption,
            **kwargs
        )

        return await self.query.answer(
            results=[result],
            cache_time=0,
            **answer_kwargs
        )
