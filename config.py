from os import getenv as env
DB = env("DATABASE_URL","sqlite:///vox.db")
