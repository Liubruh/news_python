# 封装通用成功相应格式
from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def success_response(message:str ="success", data: Any= None):
    content = {
        "code": 200,
        "message": message,
        "data": data
    }
    return JSONResponse(
        content=jsonable_encoder(content)
    )
