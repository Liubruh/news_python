from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette import status

from crud.users import get_user_by_token

security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # Header(..., alias="Authorization")：FastAPI会自动去HTTP请求头抓取Authorization字段
    """
    FastAPI 依赖注入项：
        自动从请求头中解析 Authorization，并验证返回当前用户实体
        返回用户
    """
    if not credentials.scheme == "Bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header"
        )

    token = credentials.credentials.strip()
    user = await get_user_by_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

    return user
