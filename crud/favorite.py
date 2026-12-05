from models.favorite import Favorite


async def is_news_favorite(user_id: int, news_id: int) -> bool:
    """检查是否已收藏"""
    return await Favorite.filter(user_id = user_id, news_id = news_id).exists()

async def add_news_favorite(user_id: int, news_id: int):
    """添加收藏（若已收藏直接返回）"""
    fav, created = await Favorite.get_or_create(user_id=user_id, news_id=news_id)
    return fav, created

async def remove_news_favorite(user_id: int, news_id: int):
    """移除收藏"""
    deleted_count = await Favorite.filter(user_id=user_id, news_id=news_id).delete() # 返回删除的记录数
    return deleted_count

async def get_favorites_list(user_id: int, page: int = 1, page_size: int = 10):
    """获取收藏列表"""
    offset = (page-1) * page_size
    query = Favorite.filter(user_id=user_id)
    total = await query.count()

    # 使用prefetch_related 把关联的新闻对象一次性加载
    fav_records = await query.order_by("-created_at").offset(offset).limit(page_size).prefetch_related("news")

    result_list = []
    for item in fav_records:
        n = item.news
        result_list.append(
            {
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
            }
        )
    return result_list, total

async def remove_all_favorites(user_id: int) -> int:
    """移除所有收藏"""
    return await Favorite.filter(user_id=user_id).delete()
