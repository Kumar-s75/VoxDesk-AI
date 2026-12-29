from sqlalchemy import *
from config import DB
engine=create_engine(DB,pool_pre_ping=True)
meta=MetaData()
business=Table("business",meta,Column("slug",String,primary_key=True),Column("name",String),Column("phone",String,unique=True),Column("facts",Text))
calls=Table("calls",meta,Column("id",String,primary_key=True),Column("tenant",ForeignKey("business.slug"),index=True),Column("direction",String),Column("started",Float),Column("ended",Float))
