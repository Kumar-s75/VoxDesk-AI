from sqlalchemy import *
from config import DB
engine=create_engine(DB,pool_pre_ping=True)
meta=MetaData()
business=Table("business",meta,Column("slug",String,primary_key=True),Column("name",String),Column("phone",String,unique=True),Column("facts",Text))
calls=Table("calls",meta,Column("id",String,primary_key=True),Column("tenant",ForeignKey("business.slug"),index=True),Column("direction",String),Column("started",Float),Column("ended",Float))
turns=Table("turns",meta,Column("id",Integer,primary_key=True),Column("call",ForeignKey("calls.id"),index=True),Column("role",String),Column("body",Text),Column("ms",Float))
slots=Table("slots",meta,Column("tenant",ForeignKey("business.slug"),primary_key=True),Column("slot",String,primary_key=True),Column("call",ForeignKey("calls.id")))
events=Table("events",meta,Column("id",String,primary_key=True),Column("tenant",String),Column("payload",JSON),Column("attempts",Integer,default=0),Column("sent",Boolean,default=False))
def rows(stmt):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(stmt).mappings()]
def one(stmt):
    return next(iter(rows(stmt.limit(1))),None)
def write(stmt):
    with engine.begin() as c:
        return c.execute(stmt).rowcount
