from pydantic import Field

from schemas.base import NewsItemBase


class NewsDetailResponse(NewsItemBase):
    content:str
    related_news: list[NewsItemBase] = Field(default_factory=list, alias="relatedNews")
