from asyncio import current_task

from core.config import settings
from core.logging import logger
from sqlalchemy.ext.asyncio import AsyncSession, async_scoped_session, async_sessionmaker, create_async_engine
# from sqlalchemy import create_engine
# from sqlalchemy.orm import sessionmaker

# engine = create_async_engine(
#     f"mssql+aioodbc://{settings.DB_USERNAME}:{settings.DB_PASSWORD}@{settings.DB_HOSTNAME}/{settings.DB_DATABASE}?driver={settings.DB_DRIVER}",
#     # echo=True,
#     future=True,  # Enable future compatibility mode
#     pool_recycle=3600,  # Recycle connections after 1 hour
#     pool_pre_ping=True,  # Enable connection pre-ping
# )


DATABASE_URL = f"mssql+aioodbc:///?odbc_connect=DRIVER={settings.db_driver};SERVER={settings.db_server};DATABASE={settings.db_name};UID={settings.db_username};PWD={settings.db_password};Encrypt=yes;TrustServerCertificate=yes;MARS_Connection=yes;CHARSET=UTF-8"

engine = create_async_engine(DATABASE_URL, future=True, pool_recycle=3600, pool_pre_ping=True)
# def init_db():
#     logger.info(f"create database engine {settings.db_name}@{settings.db_server}")
logger.info(f"create database engine {settings.db_name}@{settings.db_server}")

SessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine)

# async_session_factory = async_sessionmaker(
#     autocommit=False, autoflush=False, bind=engine, expire_on_commit=False, class_=AsyncSession
# )
# session = SessionLocal()
# LocalSession = async_scoped_session(
#     async_session_factory,
#     scopefunc=current_task,
# )