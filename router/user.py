from fastapi import APIRouter, Depends, HTTPException

from crud import users
from models.users import User
from schemas.users import (
    UserAuthResponse,
    UserChangePasswordResponse,
    UserInfoResponse,
    UserRequest,
    UserUpdateRequest,
)
from utils.auth import get_current_user
from utils.response import success_response

router = APIRouter(prefix="/api/user", tags=["user"])

@router.post("/register")
async def register(user_data: UserRequest):
    # 驗證用戶是否存在 -> 創建用戶 -> 生成Token -> 返回響應結果
    existing_user = await users.get_user_username(user_data.username)
    if existing_user:
        raise HTTPException(status_code=400, detail="用户已存在")
    user = await users.create_user(user_data)
    token = await users.create_token(user.id)
    # return {
    #     "code": 200,
    #     "message": "register success",
    #     "data": {
    #         "token": token,
    #         "userInfo": {
    #             "id": user.id,
    #             "username": user.username,
    #             "bio": user.bio,
    #             "avatar": user.avatar
    #         }
    #     }
    # }
    # model_validate 把数据库ORM对象自动转换成Pydantic模型
    response_data = UserAuthResponse(token=token, userInfo=UserInfoResponse.model_validate(user))
    return success_response(message="register success", data=response_data)

@router.post("/login")
async def login(user_data: UserRequest):
    # 判断用户是否存在 -> 创建Token -> 返回user
    user = await users.login_in(user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="错误")
    token = await users.create_token(user_id = user.id)
    response_data = UserAuthResponse(token=token, userInfo=UserInfoResponse.model_validate(user))
    return success_response(message="login success", data = response_data)

@router.get("/info")
async def get_user_info(user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return success_response(
        message="获取用户信息成功",
        data=UserInfoResponse.model_validate(user)
    )

@router.put("/update")
async def update_profile(
    user_data: UserUpdateRequest,
    user: User = Depends(get_current_user)
):
    """更新用户信息"""
    updated_user = await users.update_user(user.id, user_data)
    return success_response(
        message="更新用戶信息成功",
        data=UserInfoResponse.model_validate(updated_user)
    )

@router.put("/password")
async def update_password(
    password_data: UserChangePasswordResponse,
    user: User = Depends(get_current_user)
):
    """更新用户密码"""
    success = await users.change_password(user, password_data.old_password, password_data.new_password)
    if not success:
        raise HTTPException(status_code=400, detail = "修改密碼錯誤，請檢查舊密碼是否正確")
    return success_response(message="修改密碼成功")
