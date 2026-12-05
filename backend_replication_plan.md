# 新闻头条后端系统：从零到一实战与深度学习指南

> 本指南专为**学习与实战结合**设计。不仅告诉你“缺什么代码”，更深入拆解**“为什么这么设计”**、**“核心原理是什么”**以及**“如何从 0 到 1 写出工业级代码”**。

---

## 目录

- [一、 现代异步后端架构全景与思维转换](#一-现代异步后端架构全景与思维转换)
- [二、 模块一：统一协议与公共契约设计 (Common & Schemas)](#二-模块一统一协议与公共契约设计-common--schemas)
- [三、 模块二：鉴权依赖注入与安全体系 (Auth & Security)](#三-模块二鉴权依赖注入与安全体系-auth--security)
- [四、 模块三：用户中心深度实战 (User Center)](#四-模块三用户中心深度实战-user-center)
- [五、 模块四：收藏模块与多对多关系建模 (Favorite System)](#五-模块四收藏模块与多对多关系建模-favorite-system)
- [六、 模块五：浏览足迹与 Upsert 模式 (History System)](#六-模块五浏览足迹与-upsert-模式-history-system)
- [七、 模块六：高并发 Redis 缓存体系 (Caching Layer)](#七-模块六高并发-redis-缓存体系-caching-layer)
- [八、 模块七：全链路测试与工程化规范 (Testing & Verification)](#八-模块七全链路测试与工程化规范-testing--verification)

---

## 一、 现代异步后端架构全景与思维转换

### 1.1 分层架构的设计哲学
一个规范的企业级 FastAPI 应用通常遵循 **清晰的单一职责分层**：

```mermaid
flowchart TD
    Client["前端 / 客户端 (Web, App)"] 
    -->|"HTTP Request (JSON / Header Token)"| Router["1. Router 表现层<br/>(负责参数校验、路由派发、依赖注入)"]
    Router -->|"依赖鉴权"| Auth["utils/auth.py<br/>(Token 拦截与用户解析)"]
    Router -->|"校验请求体"| Schema["2. Schemas 契约层<br/>(Pydantic 校验、序列化、格式转换)"]
    Router -->|"调用业务操作"| CRUD["3. CRUD 数据层<br/>(数据库查询、业务计算、事务操作)"]
    CRUD <-->|"优先读写缓存"| Cache["5. Cache 缓存层<br/>(Redis 异步读写、降级防护)"]
    CRUD <-->|"执行 SQL / ORM"| Model["4. Models 实体层<br/>(Tortoise ORM 模型、索引与约束)"]
    Model <-->|"连接池交互"| DB[(PostgreSQL / MySQL)]
    Router -->|"统一封装返回"| Result["Common 统一响应封装<br/>(code, message, data)"]
    Result -->|"HTTP Response"| Client
```

### 1.2 技术选型深度对比：SQLAlchemy 2.0 vs Tortoise ORM
目标仓库 [xiaoning2003/news-headline](https://gitee.com/xiaoning2003/news-headline) 使用的是 **SQLAlchemy 2.0**，而你当前项目使用的是 **Tortoise ORM**。理解两者差异是学习的核心：

| 维度 | SQLAlchemy 2.0 (目标仓库) | Tortoise ORM (你当前项目) | 核心理解与差异 |
| :--- | :--- | :--- | :--- |
| **设计模式** | **Data Mapper 模式**<br/>(实体对象与数据库 Session 解耦) | **Active Record 模式**<br/>(模型自身具备数据库操作能力) | Tortoise 语法更 Pythonic、更接近 Django ORM，写法为 `await User.get(id=1)`；而 SQLAlchemy 为 `await db.execute(select(User)...)`。 |
| **异步支持** | 通过 `AsyncSession` 与 `async_engine` 驱动 | 原生纯异步设计，针对 Python async/await 专门优化 | Tortoise 无需显式注入 `db: AsyncSession`，代码更加精炼直观。 |
| **联表查询** | 手写 `.join(News, ...).select(...)` | 支持 `.filter().prefetch_related(...)` 或字段反向引用 | Tortoise 对新手更加友好，同时具备强大索引与迁移能力。 |
|  |  |  |  |

> [!TIP]
> **学习收获**：通过本次复刻，你将掌握如何把一套基于 SQLAlchemy 的业务系统，在保持 API 接口行为 100% 不变的前提下，用现代 **Tortoise ORM** 进行等价且更优雅的重构。

---

## 二、 模块一：统一协议与公共契约设计 (Common & Schemas)

### 2.1 为什么需要统一响应格式？
在商业级接口中，前端绝不能因为后端抛出 500、404 或正常 200 返回完全不同结构的 JSON。前后端需要统一契约：
```json
{
  "code": 200,          // 业务状态码：200 成功，400 业务错误，401 未登录，500 系统异常
  "message": "success",  // 提示文案：给用户或前端 toast 展示
  "data": {}            // 业务主体数据：对象、数组或 null
}
```

### 2.2 核心代码实现与拆解

#### ① 创建 `common/result.py`
创建文件：[common/result.py](file:///C:/Users/lbybr/Desktop/news_python/common/result.py)
```python
from typing import Any
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

class Result(BaseModel):
    code: int = 200
    message: str = "success"
    data: Any = None

    @classmethod
    def success(cls, data: Any = None, message: str = "success") -> "Result":
        # jsonable_encoder 会递归将 ORM 对象、datetime 等转换为标准 JSON 可序列化类型
        return cls(code=200, message=message, data=jsonable_encoder(data))

    @classmethod
    def error(cls, message: str = "error", code: int = 400, data: Any = None) -> "Result":
        return cls(code=code, message=message, data=jsonable_encoder(data))
```
- **知识点精讲**：`jsonable_encoder` 是 FastAPI 内部的瑞士军刀。ORM 对象（如 `news.created_at` 是 Python 的 `datetime` 对象）直接返回会报错，`jsonable_encoder` 会将其自动转成符合 ISO 8601 标准的字符串。

#### ② 创建 `common/page_result.py`
创建文件：[common/page_result.py](file:///C:/Users/lbybr/Desktop/news_python/common/page_result.py)
```python
from typing import Any
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

class PageResult(BaseModel):
    code: int = 200
    message: str = "success"
    data: Any = None

    @classmethod
    def page(cls, list_data: Any = None, total: int = 0, has_more: bool = False) -> "PageResult":
        return cls(
            code=200,
            message="success",
            data={
                "list": jsonable_encoder(list_data),
                "total": total,
                "hasMore": has_more
            }
        )
```

#### ③ 抽象公共新闻模型 `schemas/base.py`
创建文件：[schemas/base.py](file:///C:/Users/lbybr/Desktop/news_python/schemas/base.py)
```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class NewsItemBase(BaseModel):
    """新闻基础传输模型，供列表、详情、收藏、历史多处复用"""
    id: int
    title: str
    description: Optional[str] = None
    image: Optional[str] = None
    author: Optional[str] = None
    category_id: int = Field(alias="categoryId")
    views: int = 0
    publish_time: Optional[datetime] = Field(None, alias="publishedTime")

    model_config = ConfigDict(
        from_attributes=True,   # 允许直接从 ORM 对象的属性 (obj.title) 取值
        populate_by_name=True   # 允许同时用 Python 下划线变量名和 alias 别名传参
    )
```
- **Pydantic v2 深度剖析**：
  - `alias="categoryId"`：前端规范多用驼峰命名，而后端 Python 遵循 PEP8 蛇形命名。使用 alias 可以完美解耦。
  - `from_attributes=True`（Pydantic v1 中叫 `orm_mode=True`）：支持 `NewsItemBase.model_validate(orm_obj)` 一键把数据库对象转换为 Pydantic 校验对象。

---

## 三、 模块二：鉴权依赖注入与安全体系 (Auth & Security)

### 3.1 登录态鉴权原理：Bearer Token
本项目采用的是 **基于数据库的有状态 Token 机制**（类似轻量级 Session，但通过 Header 传递）：
```
客户端登录成功 -> 服务端生成 UUID 写入 user_token 表 (设定 7 天有效期) -> 返回给客户端
客户端后续请求 -> 请求头携带 Authorization: Bearer <uuid-token>
服务端依赖注入 -> 解析 Token -> 查 user_token 表 -> 查 user 表 -> 返回当前 User 实例
```

```mermaid
sequenceDiagram
    autonumber
    actor Client as 客户端
    participant Route as 路由 /api/user/info
    participant Auth as utils/auth.py (Depends)
    participant DB as UserToken & User 表

    Client->>Route: GET /api/user/info [Header: Authorization: Bearer <token>]
    Route->>Auth: 触发 get_current_user 依赖函数
    Auth->>Auth: 提取并剥离 "Bearer " 前缀
    Auth->>DB: 查询 Token 记录并判断 expires_at > now
    alt Token 无效或过期
        DB-->>Auth: None 或 已过期
        Auth-->>Client: 401 Unauthorized (无效或过期的令牌)
    else Token 有效
        DB-->>Auth: 返回关联的 User 实体
        Auth-->>Route: 注入 user 变量
        Route-->>Client: 200 OK 返回用户个人信息
    end
```

### 3.2 代码实现步骤

#### ① 补充查询方法：[crud/users.py](file:///C:/Users/lbybr/Desktop/news_python/crud/users.py)
在现有 `crud/users.py` 中添加 `get_user_by_token`：
```python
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
```

#### ② 编写通用鉴权依赖：新建 [utils/auth.py](file:///C:/Users/lbybr/Desktop/news_python/utils/auth.py)
```python
from fastapi import Header, HTTPException
from starlette import status
from crud.users import get_user_by_token

async def get_current_user(authorization: str = Header(..., alias="Authorization")):
    """
    FastAPI 依赖注入项：
    自动从请求头中解析 Authorization，并验证返回当前用户实体
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证请求头格式错误，必须为 Bearer <token>"
        )

    token = authorization.replace("Bearer ", "").strip()
    user = await get_user_by_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的令牌或已经过期的令牌"
        )

    return user
```
- **核心语法剖析**：
  - `Header(..., alias="Authorization")`：FastAPI 会自动去 HTTP 请求头抓取 `Authorization` 字段。若前端没传，框架直接自动拦截并报错，不用在每个路由里写 `if 'Authorization' not in headers`。

---

## 四、 模块三：用户中心深度实战 (User Center)

### 4.1 业务需求分析
1. `GET /api/user/info`：展示当前个人主页信息。
2. `PUT /api/user/update`：修改个人资料（支持只修改部分字段，例如只修改昵称，头像不变）。
3. `PUT /api/user/password`：安全修改密码（必须先验证旧密码正确，新密码长度不少于 6 位）。

### 4.2 代码实现详解

#### ① 完善 [schemas/users.py](file:///C:/Users/lbybr/Desktop/news_python/schemas/users.py)
在已有代码后追加：
```python
# 修复旧类名拼写，同时保留兼容
class UserInfoResponse(UserInfoBase):
    id: int
    username: str

    model_config = ConfigDict(from_attributes=True)

class UserUpdateRequest(BaseModel):
    """支持可选更新个人资料"""
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    gender: Optional[str] = None
    bio: Optional[str] = None
    phone: Optional[str] = None

class UserChangePasswordRequest(BaseModel):
    """修改密码传输模型"""
    old_password: str = Field(..., alias="oldPassword", description="旧密码")
    new_password: str = Field(..., min_length=6, alias="newPassword", description="新密码(至少6位)")

    model_config = ConfigDict(populate_by_name=True)
```

#### ② 编写业务操作 [crud/users.py](file:///C:/Users/lbybr/Desktop/news_python/crud/users.py)
```python
async def update_user(user_id: int, user_data: UserUpdateRequest):
    """
    部分更新 (PATCH / PUT 语义)：
    利用 model_dump(exclude_unset=True) 只更新客户端实际提交了的字段
    """
    update_dict = user_data.model_dump(exclude_unset=True, exclude_none=True)
    if not update_dict:
        # 如果什么都没传，直接返回现有对象
        return await users.User.get(id=user_id)

    await users.User.filter(id=user_id).update(**update_dict)
    return await users.User.get(id=user_id)

async def change_password(user: users.User, old_password: str, new_password: str) -> bool:
    """验证并修改密码"""
    if not security.verify_password(old_password, user.password):
        return False
    
    # 对新密码进行哈希
    user.password = security.get_hash_password(new_password)
    await user.save(update_fields=["password"])
    return True
```
- **设计避坑指南**：
  - `model_dump(exclude_unset=True)`：非常关键！如果前端只提交了 `{"nickname": "小明"}`，没有传 `avatar`，`exclude_unset=True` 会保证字典里只有 `nickname`，不会把数据库里的已有头像覆盖成 `null`！

#### ③ 在 [router/user.py](file:///C:/Users/lbybr/Desktop/news_python/router/user.py) 接入路由
```python
from fastapi import Depends
from utils.auth import get_current_user
from models.users import User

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
        message="更新用户信息成功",
        data=UserInfoResponse.model_validate(updated_user)
    )

@router.put("/password")
async def update_password(
    password_data: UserChangePasswordRequest,
    user: User = Depends(get_current_user)
):
    """修改密码"""
    success = await users.change_password(user, password_data.old_password, password_data.new_password)
    if not success:
        raise HTTPException(status_code=400, detail="修改密码失败，请检查旧密码是否正确")
    return success_response(message="修改密码成功")
```

---

## 五、 模块四：收藏模块与多对多关系建模 (Favorite System)

### 5.1 数据库建模原理：联合唯一约束
收藏本质上是 `用户 (User)` 与 `新闻 (News)` 之间的多对多关联：
- **高并发陷阱**：用户在手机上快速疯狂连击“收藏”按钮，如果只靠代码里 `if not exist: save()`，在并发情况下极易产生两条相同记录。
- **解决方案**：在数据库层为 `(user_id, news_id)` 建立 **联合唯一索引 (Unique Together)**。数据库层面彻底堵死重复写入。

### 5.2 代码手把手实现

#### ① 创建模型：`models/favorite.py`
创建文件：[models/favorite.py](file:///C:/Users/lbybr/Desktop/news_python/models/favorite.py)
```python
from tortoise import fields, models
from tortoise.indexes import Index

class Favorite(models.Model):
    id = fields.IntField(pk=True, description="收藏ID")
    # 外键关联 User 与 News
    user = fields.ForeignKeyField("models.User", related_name="favorites", on_delete=fields.CASCADE)
    news = fields.ForeignKeyField("models.news", related_name="favorited_by", on_delete=fields.CASCADE)
    created_at = fields.DateTimeField(auto_now_add=True, description="收藏时间")

    class Meta:
        table = "favorite"
        # 建立联合唯一约束 (user_id + news_id)
        unique_together = (("user", "news"),)
        indexes = [
            Index(fields=["user_id"], name="idx_fav_user"),
            Index(fields=["news_id"], name="idx_fav_news"),
        ]
```
- **配置注册**：在 [config/database.py](file:///C:/Users/lbybr/Desktop/news_python/config/database.py) 中，将 `"models.favorite"` 添加到 `apps.models.models` 列表中。

#### ② 数据传输契约：`schemas/favorite.py`
创建文件：[schemas/favorite.py](file:///C:/Users/lbybr/Desktop/news_python/schemas/favorite.py)
```python
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from schemas.base import NewsItemBase

class FavoriteCheckResponse(BaseModel):
    is_favorite: bool = Field(..., alias="isFavorite")
    model_config = ConfigDict(populate_by_name=True)

class FavoriteAddRequest(BaseModel):
    news_id: int = Field(..., alias="newsId")

class FavoriteNewsItemResponse(NewsItemBase):
    favorite_id: int = Field(alias="favoriteId")
    favorite_time: datetime = Field(alias="favoriteTime")
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

class FavoriteListResponse(BaseModel):
    list: list[FavoriteNewsItemResponse]
    total: int
    has_more: bool = Field(alias="hasMore")
    model_config = ConfigDict(populate_by_name=True)
```

#### ③ 核心 CRUD 操作：`crud/favorite.py`
创建文件：[crud/favorite.py](file:///C:/Users/lbybr/Desktop/news_python/crud/favorite.py)
```python
from models.favorite import Favorite
from models.news import news as NewsModel

async def is_news_favorite(user_id: int, news_id: int) -> bool:
    """检查是否已收藏"""
    return await Favorite.filter(user_id=user_id, news_id=news_id).exists()

async def add_news_favorite(user_id: int, news_id: int):
    """添加收藏 (若已收藏直接返回)"""
    fav, created = await Favorite.get_or_create(user_id=user_id, news_id=news_id)
    return fav

async def remove_news_favorite(user_id: int, news_id: int) -> bool:
    """取消收藏"""
    deleted_count = await Favorite.filter(user_id=user_id, news_id=news_id).delete()
    return deleted_count > 0

async def get_favorite_list(user_id: int, page: int = 1, page_size: int = 10):
    """联表分页查询收藏列表"""
    offset = (page - 1) * page_size
    query = Favorite.filter(user_id=user_id)
    total = await query.count()
    
    # 使用 prefetch_related 把关联的新闻对象一次性加载，避免 N+1 查询问题
    fav_records = await query.order_by("-created_at").offset(offset).limit(page_size).prefetch_related("news")
    
    result_list = []
    for item in fav_records:
        n = item.news
        result_list.append({
            "id": n.id,
            "title": n.title,
            "description": n.description,
            "image": n.image,
            "author": n.author,
            "categoryId": n.category_id,
            "views": n.views,
            "publishedTime": n.publish_time,
            "favoriteId": item.id,
            "favoriteTime": item.created_at
        })
    return result_list, total

async def remove_all_favorites(user_id: int) -> int:
    """清空个人收藏"""
    return await Favorite.filter(user_id=user_id).delete()
```

#### ④ 编写路由：`router/favorite.py`
创建文件：[router/favorite.py](file:///C:/Users/lbybr/Desktop/news_python/router/favorite.py)，实现：
- `GET /api/favorite/check`
- `POST /api/favorite/add`
- `DELETE /api/favorite/remove`
- `GET /api/favorite/list`
- `DELETE /api/favorite/clear`
最后在 [main.py](file:///C:/Users/lbybr/Desktop/news_python/main.py) 中 `app.include_router(favorite.router)`。

---

## 六、 模块五：浏览足迹与 Upsert 模式 (History System)

### 6.1 业务特征与 Upsert 设计
与收藏不同，**浏览历史具有时序性与高频覆盖性**：
- 用户周一看了《新闻 A》；
- 周三又点开看了一遍《新闻 A》；
- **业务诉求**：历史记录不应该出现两条《新闻 A》，而是将那条《新闻 A》的阅读时间刷新为周三，并排到历史列表的最顶端。
- 这在数据库操作中被称为 **Upsert (Update or Insert)**。

### 6.2 代码手把手实现

#### ① 创建模型：`models/history.py`
创建文件：[models/history.py](file:///C:/Users/lbybr/Desktop/news_python/models/history.py)
```python
from tortoise import fields, models
from tortoise.indexes import Index

class History(models.Model):
    id = fields.IntField(pk=True, description="历史ID")
    user = fields.ForeignKeyField("models.User", related_name="histories", on_delete=fields.CASCADE)
    news = fields.ForeignKeyField("models.news", related_name="viewed_by", on_delete=fields.CASCADE)
    view_time = fields.DateTimeField(auto_now=True, description="浏览时间")

    class Meta:
        table = "history"
        unique_together = (("user", "news"),)
        indexes = [
            Index(fields=["user_id"], name="idx_hist_user"),
            Index(fields=["view_time"], name="idx_hist_time"),
        ]
```
- **配置注册**：在 [config/database.py](file:///C:/Users/lbybr/Desktop/news_python/config/database.py) 中追加 `"models.history"`。

#### ② 核心 CRUD 操作：`crud/history.py`
创建文件：[crud/history.py](file:///C:/Users/lbybr/Desktop/news_python/crud/history.py)
```python
from datetime import datetime
from models.history import History

async def add_history(user_id: int, news_id: int):
    """
    优雅的 Upsert 逻辑：
    若存在则更新 view_time，不存在则插入新记录
    """
    history_record = await History.filter(user_id=user_id, news_id=news_id).first()
    if history_record:
        history_record.view_time = datetime.now()
        await history_record.save(update_fields=["view_time"])
        return history_record
    else:
        return await History.create(user_id=user_id, news_id=news_id)

async def get_history_list(user_id: int, page: int = 1, page_size: int = 10):
    offset = (page - 1) * page_size
    query = History.filter(user_id=user_id)
    total = await query.count()
    records = await query.order_by("-view_time").offset(offset).limit(page_size).prefetch_related("news")
    
    rows = []
    for item in records:
        n = item.news
        rows.append({
            "id": n.id,
            "title": n.title,
            "description": n.description,
            "image": n.image,
            "author": n.author,
            "categoryId": n.category_id,
            "views": n.views,
            "publishedTime": n.publish_time,
            "historyId": item.id,
            "viewTime": item.view_time
        })
    return rows, total

async def delete_history(user_id: int, news_id: int) -> bool:
    count = await History.filter(user_id=user_id, news_id=news_id).delete()
    return count > 0

async def clear_history(user_id: int) -> int:
    return await History.filter(user_id=user_id).delete()
```

#### ③ 编写路由并挂载：`router/history.py`
创建文件：[router/history.py](file:///C:/Users/lbybr/Desktop/news_python/router/history.py)，实现：
- `POST /api/history/add`
- `GET /api/history/list`
- `DELETE /api/history/delete/{news_id}`
- `DELETE /api/history/clear`
并在 `main.py` 中挂载。

---

## 七、 模块六：高并发 Redis 缓存体系 (Caching Layer)

### 7.1 Cache-Aside（旁路缓存）模式
新闻系统读多写少（读写比通常达 100:1）。为防止大量用户刷新列表把数据库打垮，采用业界经典的 **Cache-Aside 模式**：

```mermaid
flowchart TD
    Req["请求新闻数据 (分类/列表/详情)"] --> Check{"检查 Redis 缓存<br/>是否存在？"}
    Check -- "命中 (Cache Hit)" --> Ret["直接从 Redis 反序列化并返回 (极速响应 2ms)"]
    Check -- "未命中 (Cache Miss)" --> DB["回源查询数据库 (耗时 30ms)"]
    DB --> SetCache["异步回写 Redis 并设置过期时间 (TTL)"]
    SetCache --> Ret
```

### 7.2 生产级缓存防雪崩与 TTL 阶梯设计
- **缓存雪崩**：大量的 Key 在同一时间点集中过期，导致请求瞬间全部倾泻到数据库。
- **解决方案**：根据数据变更频率设置差异化 TTL：
  1. **分类数据**：极少变动，TTL 设置为 2 小时（7200 秒）；
  2. **新闻列表**：分页展示，TTL 设置为 30 分钟（1800 秒）；
  3. **新闻详情**：热点时效性，TTL 设置为 5 分钟（300 秒）。

### 7.3 代码实现详解

#### ① 安装依赖与创建客户端：`config/cache_conf.py`
```bash
# 激活环境后安装异步 redis
pip install redis>=5.0.0
```
创建文件：[config/cache_conf.py](file:///C:/Users/lbybr/Desktop/news_python/config/cache_conf.py)
```python
import json
from typing import Any, Optional
import redis.asyncio as redis

REDIS_HOST = "localhost"
REDIS_PORT = 6379

redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=0,
    decode_responses=True
)

async def get_json_cache(key: str) -> Optional[Any]:
    try:
        data = await redis_client.get(key)
        return json.loads(data) if data else None
    except Exception as e:
        print(f"[Cache Warning] 获取缓存失败: {e}")
        return None

async def set_cache(key: str, value: Any, expire: int = 1800) -> bool:
    try:
        val_str = json.dumps(value, ensure_ascii=False)
        await redis_client.setex(key, expire, val_str)
        return True
    except Exception as e:
        print(f"[Cache Warning] 设置缓存失败: {e}")
        return False
```

#### ② 封装专用缓存读写策略：`cache/news_cache.py`
创建文件：[cache/news_cache.py](file:///C:/Users/lbybr/Desktop/news_python/cache/news_cache.py)，封装分类、列表、详情、推荐这四类专属 Key 生成与存取方法。

#### ③ 改造 `crud/news.py` 接入缓存
在 `get_categories` 和 `get_news_list` 中加入前置缓存判断。例如：
```python
async def get_categories():
    # 1. 尝试读缓存
    cached = await get_cached_categories()
    if cached:
        return cached
    # 2. 回源查库
    categories = await news_category.all().values("id", "name", "sort_order")
    # 3. 异步回写
    if categories:
        await set_cache_categories(categories, expire=7200)
    return categories
```

---

## 八、 模块七：全链路测试与工程化规范 (Testing & Verification)

### 8.1 自动化 HTTP 测试脚本 (`test_main.http`)
在根目录下新建 `test_main.http`，借助 VSCode 的 REST Client 插件实现全流程一键调试：

```http
@baseUrl = http://127.0.0.1:8000
@token = {{login.response.body.data.token}}

### 1. 注册新用户
POST {{baseUrl}}/api/user/register
Content-Type: application/json

{
  "username": "student_test_01",
  "password": "Password123"
}

### 2. 用户登录获取 Token
# @name login
POST {{baseUrl}}/api/user/login
Content-Type: application/json

{
  "username": "student_test_01",
  "password": "Password123"
}

### 3. 查看个人资料 (需携带 Token)
GET {{baseUrl}}/api/user/info
Authorization: Bearer {{token}}

### 4. 获取新闻列表
GET {{baseUrl}}/api/news/list?categoryId=1&page=1&pageSize=5

### 5. 添加新闻收藏
POST {{baseUrl}}/api/favorite/add
Authorization: Bearer {{token}}
Content-Type: application/json

{
  "newsId": 1
}

### 6. 查看收藏列表
GET {{baseUrl}}/api/favorite/list?page=1&pageSize=10
Authorization: Bearer {{token}}
```

---

## 阶段推进自测与思考清单

在学习并完成每个模块后，你可以通过以下思考题检验自己是否真正融会贯通：
1. **模块一**：为什么我们在 Pydantic 模型里配置了 `alias="categoryId"` 之后，还需要加 `populate_by_name=True`？如果不加会有什么限制？
2. **模块二**：如果前端传过来的 Header 缺失了 `Bearer ` 前缀，FastAPI 会在哪一层报错？如果我们将 Token 存入 Redis 而不是 MySQL/PostgreSQL 表中，会有什么优缺点？
3. **模块四**：在收藏表设计中，如果不用数据库的 `unique_together`，只依靠代码 `get_or_none()` 判断，在高并发场景下可能会发生什么 Bug？
4. **模块六**：当调用新闻浏览量 `increase_news_views` 时，为什么通常选择更新数据库而不是每次都更新 Redis？在 Cache-Aside 模式下，写操作时应该是“先更新数据库再删缓存”，还是“先删缓存再更新数据库”？
