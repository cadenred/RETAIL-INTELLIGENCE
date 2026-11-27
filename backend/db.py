import os
from dotenv import load_dotenv
load_dotenv()
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

class Base(DeclarativeBase): pass

def get_database_url():
    url=os.getenv('DATABASE_URL','sqlite:///./retail_warehouse.db')
    if url.startswith('postgres://'): url=url.replace('postgres://','postgresql+psycopg://',1)
    if url.startswith('postgresql://') and '+psycopg' not in url:
        url=url.replace('postgresql://','postgresql+psycopg://',1)
    return url

DATABASE_URL=get_database_url()
engine=create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal=sessionmaker(bind=engine, autoflush=False, autocommit=False)
