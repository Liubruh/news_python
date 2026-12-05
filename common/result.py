# 工业级的代码要求后端无论是 500、400 还是 200，都应该返回一个标准的 JSON 格式的响应
from typing import Any

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel


class Result(BaseModel):
    code: int = 200
    message: str = "success"
    data: Any = None

    @classmethod
    def success(cls, data: Any = None, message: str = "success") -> Result:
        return cls(code=200, message = message, data = jsonable_encoder(data))

    @classmethod
    def error(cls, data: Any = None, message: str = "error", code: int = 400) -> Result:
        return cls(code=code, message=message, data=jsonable_encoder(data))
