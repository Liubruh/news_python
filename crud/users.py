import uuid
from datetime import datetime, timedelta

from models import users
from schemas.users import UserRequest, UserUpdateRequest
from utils import security


async def get_user_username(username: str):
    user = await users.User.get_or_none(username=username)
    return user

async def create_user(user_data:UserRequest):
    pwd = security.get_hash_password(user_data.password)
    user = await users.User.create(username = user_data.username, password = pwd)
    return user

async def create_token(user_id:int):
    token = str(uuid.uuid4())
    expires_at = datetime.now() + timedelta(days=7)

    user_token = await users.UserToken.get_or_none(user_id=user_id)

    if user_token:
        user_token.token = token
        user_token.expires_at = expires_at
        await user_token.save()
    else:
        user_token = await users.UserToken.create(user_id=user_id, token=token, expires_at=expires_at)

    return token

async def login_in(username:str, password: str):
    user = await get_user_username(username=username)
    if not user:
        return None
    if not security.verify_password(password, user.password):
        return None
    return user

async def get_user_by_token(token: str):
    """
    根据 Token 查询对应的用户：
        1. 查询 user_token 表
        2. 校验 expires_at 是否大于当前时间
        3. 查询并返回对应的 user
    """
    token_record = await users.UserToken.filter(token=token).prefetch_related("user").first()
    if not token_record:
        return None

    # 检查是否过期
    if token_record.expires_at < datetime.now():
        return None

    return token_record.user

async def update_user(user_id: int, user_data: UserUpdateRequest):
    """
    部分更新 (PATCH / PUT 语义)：
        利用 model_dump(exclude_unset=True) 只更新客户端实际提交了的字段
    """
    update_dict = user_data.model_dump(exclude_unset=True, exclude_none=True)
    if not update_dict:
        return await users.User.get(id=user_id)

    await users.User.filter(id=user_id).update(**update_dict)

    return await users.User.get(id=user_id)

async def change_password(user: users.User, old_password: str, new_password: str) -> bool:
    """
    验证并修改密码
    """
    if not security.verify_password(old_password, user.password):
        return False

    # 对新密码 进行哈希加密
    hasded_password = security.get_hash_password(new_password)
    await users.User.filter(id=user.id).update(password=hasded_password)
    return True
