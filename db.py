from sqlalchemy import *
from config import DB
engine=create_engine(DB,pool_pre_ping=True)
meta=MetaData()
