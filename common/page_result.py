# 专为分页查询类接口封装的统一标准化响应类型，把新闻列表、收藏列表、历史列表等分页数据统一封装成标准格式
# 还可以自动生成规范的 Swagger/OpenAPI 接口文档
from typing import Any

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel


class PageResult(BaseModel):
    code: int = 200
    message:str = "success"
    data: Any = None

    @classmethod
    def page(cls, list_data: Any = None, total:int = 0, has_more:bool = False) -> PageResult:
        return cls(
            code=200,
            message="success",
            data={
                "list": jsonable_encoder(list_data),
                "total": total,
                "has_more": has_more,
            },
        )
