```Python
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
