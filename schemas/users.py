
from pydantic import BaseModel, ConfigDict, Field


class UserRequest(BaseModel):
    username: str
    password: str

class UserInfoBase(BaseModel):
    """ 用户信息基础数据类型 """
    nickname: str | None = Field(None, max_length=50)
    avatar: str | None = Field(None, max_length=255)
    gender: str | None = Field(None, max_length=10)
    bio: str | None = Field(None, max_length=500)

class UserInfoResponse(UserInfoBase):
    id: int
    username: str

    model_config = ConfigDict(
        from_attributes=True, # 允许从 ORM 对象属性中取值
    )

class UserUpdateRequest(BaseModel):
    """支持可选更新个人资料"""
    nickname: str | None = Field(default=None, examples=[None])
    avatar: str | None = Field(default=None, examples=[None])
    gender: str | None = Field(default="unknown", examples=[None])
    bio: str | None = Field(default=None, examples=[None])
    phone: str | None = Field(default=None, examples=[None])


class UserChangePasswordResponse(BaseModel):
    """修改密码传输模型"""
    old_password: str = Field(..., alias="oldPassword", description="旧密码")
    new_password: str = Field(..., min_length=6, alias="newPassword", description="新密码")
    model_config = ConfigDict(
        populate_by_name=True
    )

class UserAuthResponse(BaseModel):
    token: str
    user_info: UserInfoResponse = Field(..., alias="userInfo") # 取别名

    model_config = ConfigDict(
        populate_by_name=True, # alias 和字段名兼容
        from_attributes=True, # 允许从 ORM 对象属性中取值
    )
