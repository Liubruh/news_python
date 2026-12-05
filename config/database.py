TORTOISE_ORM = {
    "connections": {
        "default": "${DATABASE_URL}"
    },
    "apps": {
        "models": {
            "models": ["models.news", "models.users", "models.favorite"],  # 注意：必须加上 "aerich.models"
            "default_connection": "default",
        }
    },
    "use_tz": False,
}
