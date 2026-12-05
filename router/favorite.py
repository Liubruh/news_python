"""
- `POST /api/history/add`
- `GET /api/history/list`
- `DELETE /api/history/delete/{news_id}`
- `DELETE /api/history/clear
"""
from fastapi import APIRouter, Depends, HTTPException

from crud import favorite, news
from models.users import User
from schemas.favorite import FavoriteAddRequest, FavoriteListResponse
from utils.auth import get_current_user
from utils.response import success_response

router = APIRouter(prefix="/api/favorite", tags=["favorite"])

@router.post("/add")
async def add_favorite(favorites: FavoriteAddRequest, user: User = Depends(get_current_user)):
    """增加收藏新闻"""
    if not await news.get_news_detail(favorites.new_id):
        raise HTTPException(status_code=404, detail="新闻不存在")
    fav, created = await favorite.add_news_favorite(user.id, favorites.new_id)
    return success_response(
        message="收藏成功" if created else "已收藏",
        data=fav
    )

@router.get("/list")
async def list_favorite(user: User = Depends(get_current_user), page: int = 1, page_size: int = 10):
    """获取收藏新闻列表"""
    favs, total = await favorite.get_favorites_list(user.id, page, page_size)
    data = FavoriteListResponse(list=favs, total=total, hasMore=total > page * page_size)
    return success_response(
        message="收藏新闻列表",
        data=data
    )

@router.delete("/delete/{news_id}")
async def delete_favorite(news_id: int, user: User = Depends(get_current_user)):
    """删除收藏新闻"""
    count = await favorite.remove_news_favorite(user.id, news_id)
    if count == 0:
        raise HTTPException(status_code=404, detail="收藏新闻不存在")
    return success_response(
        message="收藏新闻删除成功"
    )

@router.delete("/clear")
async def clear_favorite(user: User = Depends(get_current_user)):
    """清空收藏新闻"""
    await favorite.remove_all_favorites(user.id)
    return success_response(
        message="收藏新闻清空成功"
    )
