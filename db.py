from sqlalchemy import *
from config import DB
engine=create_engine(DB,pool_pre_ping=True)
meta=MetaData()
business=Table("business",meta,Column("slug",String,primary_key=True),Column("name",String),Column("phone",String,unique=True),Column("facts",Text))
