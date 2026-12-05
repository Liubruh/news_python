# 抽象公共新闻模型
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NewsItemBase(BaseModel):
    """新闻基础传输模型，供列表、详情、收藏、历史多处复用"""
    id: int
    title: str
    description: str | None = None
    image: str | None = None
    author: str | None = None
    category_id: int = Field(alias="categoryId")
    # alias 是字段别名，在Python中下划线蛇形命名，而Json中小驼峰命名，方便前端传输数据
    views: int = 0
    publish_time: datetime | None = Field(None, alias="publishTime")

    model_config = ConfigDict(
        from_attributes=True,  # 将数据库ORM对象转换成Pydantic校检对象
        populate_by_name=True, # 允许同时用 Python 下划线变量名和 alias 别名传参
    )
