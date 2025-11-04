"""
Attachment types for graph responses

Compatible with Node SDK src/messages/attachments.ts
"""

from enum import Enum
from typing import Any, Dict, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator


class AttachmentType(str, Enum):
    """
    Types of attachments that can be included in responses

    Node SDK equivalent: AttachmentType enum
    """

    IMAGE = "image"
    VOICE = "voice"
    FILE = "file"
    BUTTON = "button"
    CITATION = "citation"
    SUGGESTION = "suggestion"
    WEBAPP = "webapp"
    SOURCE = "source"
    CARD = "card"
    CHART = "chart"


class ButtonValue(BaseModel):
    """
    Button attachment value

    Used for interactive buttons that trigger callbacks
    """

    text: str = Field(..., description="Button label text")
    callback_token: Optional[str] = Field(
        None, alias="callbackToken", description="Token for callback execution"
    )
    url: Optional[str] = Field(None, description="URL for link buttons")
    style: Optional[Literal["primary", "secondary", "danger", "success"]] = Field(
        None, description="Button style"
    )
    disabled: bool = Field(default=False, description="Whether button is disabled")

    class Config:
        populate_by_name = True


class ImageValue(BaseModel):
    """
    Image attachment value

    Supports images with optional thumbnails
    """

    url: str = Field(..., description="Image URL")
    alt: Optional[str] = Field(None, description="Alt text for accessibility")
    width: Optional[int] = Field(None, description="Image width in pixels")
    height: Optional[int] = Field(None, description="Image height in pixels")
    thumbnail_url: Optional[str] = Field(
        None, alias="thumbnailUrl", description="Thumbnail URL for lazy loading"
    )

    class Config:
        populate_by_name = True


class SourceInfo(BaseModel):
    """Source information for citation"""

    url: str = Field(..., description="Source URL")
    title: str = Field(..., description="Source title")
    type: Literal["webpage", "pdf", "article"] = Field(..., description="Source type")
    article_id: Optional[str] = Field(None, alias="articleId", description="Article ID")
    knowledge_base_id: Optional[str] = Field(
        None, alias="knowledgeBaseId", description="Knowledge base ID"
    )

    class Config:
        populate_by_name = True


class CitationValue(BaseModel):
    """
    Citation attachment value

    References to source documents
    """

    source: SourceInfo = Field(..., description="Source information")

    class Config:
        populate_by_name = True


class FileValue(BaseModel):
    """File attachment value"""

    url: str = Field(..., description="File URL")
    filename: str = Field(..., description="File name")
    mime_type: Optional[str] = Field(None, alias="mimeType", description="MIME type")
    size_bytes: Optional[int] = Field(None, alias="sizeBytes", description="File size in bytes")

    class Config:
        populate_by_name = True


class Attachment(BaseModel):
    """
    Attachment in graph response

    Node SDK equivalent: IAttachment interface

    Supports multiple attachment types with type-specific value structures.

    Example:
        >>> # Button attachment
        >>> button = Attachment(
        ...     type=AttachmentType.BUTTON,
        ...     value=ButtonValue(text="Click me", callback_token="tok_123")
        ... )

        >>> # Image attachment
        >>> image = Attachment(
        ...     type=AttachmentType.IMAGE,
        ...     value=ImageValue(url="https://example.com/image.png")
        ... )

        >>> # Citation attachment
        >>> citation = Attachment(
        ...     type=AttachmentType.CITATION,
        ...     value=CitationValue(
        ...         source=SourceInfo(
        ...             url="https://example.com/doc.pdf",
        ...             title="Important Document",
        ...             type="pdf"
        ...         )
        ...     )
        ... )
    """

    type: AttachmentType = Field(..., description="Type of attachment")
    value: Union[ButtonValue, ImageValue, CitationValue, FileValue, Dict[str, Any], str] = Field(
        ..., description="Type-specific value"
    )
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("value", mode="before")
    @classmethod
    def parse_value(cls, v: Any, info: Any) -> Any:
        """
        Parse value based on attachment type

        Automatically converts dict to appropriate value model
        """
        attachment_type = info.data.get("type")

        # Already parsed
        if isinstance(v, (ButtonValue, ImageValue, CitationValue, FileValue)):
            return v

        # Parse from dict
        if isinstance(v, dict):
            if attachment_type == AttachmentType.BUTTON:
                return ButtonValue(**v)
            elif attachment_type == AttachmentType.IMAGE:
                return ImageValue(**v)
            elif attachment_type == AttachmentType.CITATION:
                return CitationValue(**v)
            elif attachment_type == AttachmentType.FILE:
                return FileValue(**v)

        # Return as-is for generic types
        return v

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "examples": [
                {
                    "type": "button",
                    "value": {
                        "text": "Confirm",
                        "callbackToken": "tok_abc123",
                        "style": "primary",
                    },
                },
                {
                    "type": "image",
                    "value": {
                        "url": "https://example.com/image.png",
                        "alt": "Example image",
                        "width": 800,
                        "height": 600,
                    },
                },
                {
                    "type": "citation",
                    "value": {
                        "source": {
                            "url": "https://example.com/doc.pdf",
                            "title": "Important Document",
                            "type": "pdf",
                        }
                    },
                },
            ]
        }
