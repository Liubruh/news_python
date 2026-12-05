from tortoise import fields, models
from tortoise.indexes import Index


class Favorite(models.Model):
    id = fields.IntField(pk=True, description="收藏ID")
    user = fields.ForeignKeyField(
        "models.User",
        related_name="favorites",
        on_delete=fields.CASCADE, # 级联删除
        description="收藏用户"
    )
    news = fields.ForeignKeyField(
        "models.news",
        related_name="favorited_by",
        on_delete=fields.CASCADE,
        description="收藏新闻"
    )
    created_at = fields.DateTimeField(
        auto_now_add=True,
        description="收藏时间"
    )

    class Meta:
        table = "favorite"

        # 建立联合唯一约束
        unique_together = (("user", "news"),)
        # 索引
        indexes = [
            Index(fields=["user_id"], name="idx_fav_user"),
            Index(fields=["news_id"], name="idx_fav_news"),
        ]
