import json
import requests
import datetime
from collections.abc import AsyncGenerator
from typing import Annotated,Optional
from uuid import UUID


# from core.logging import logger
# from core.schema import TemplateConfigRequest
from db.session import SessionLocal
from fastapi import Form, HTTPException, UploadFile
# from processor import PageRangeProcessor
# from pydantic import ValidationError
import aiohttp
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session,declarative_base
from sqlalchemy import select,create_engine, Column, Integer, String,DateTime
from core.config import settings



# async def get_session() -> AsyncGenerator[AsyncSession, None]:
#     async with LocalSession() as session:
#         try:
#             yield session
#         finally:
#             await session.close()
Base = declarative_base()
class File(Base):
    __tablename__ = "local_file_info" # table name

    id = Column(Integer,primary_key=True)
    image_url_original = Column(String)
    extract_method = Column(Integer)
    regroup = Column(Integer)
    area = Column(String)
    ocr_result = Column(String)
    ai_result = Column(String)
    status = Column(Integer)
    page_result = Column(String)
    image_type = Column(String)
    ai_datetime = Column(DateTime)
    ocr_datetime = Column(DateTime)
    business_type = Column(String)
# async def http_call(url, verify=True):
#     """
#     Makes a GET request to the specified URL and returns the response text.
#     :param url: The URL to send the GET request to.
#     :param verify: Whether to verify SSL certificates (default True).
#     :return: Response text from the URL.
#     """
#     proxies = {
#         'http': 'http://sfl-hkg-prx-02.schaeffler.com:8080',
#         'https': 'http://sfl-hkg-prx-02.schaeffler.com:8080'
#     }
#     response = await requests.get(url, verify=verify, proxies=proxies)
#     response.raise_for_status()  # Raise an error for bad status codes
#     return response.content


async def http_call(url: str, verify: bool = True) -> bytes:
    """
    Makes a GET request to the specified URL asynchronously and returns the response content.

    :param url: The URL to send the GET request to.
    :param verify: Whether to verify SSL certificates (default True).
    :return: Response content (bytes) from the URL.
    """
    # aiohttp 接受字符串格式的 proxy，而不是字典
    # 因为你的源地址相同，直接定义一个即可
    proxy_url = settings.HTTP_PROXY
    #proxy_url = 'http://sfl-hkg-prx-02.schaeffler.com:8080'

    # 创建异步 Session
    async with aiohttp.ClientSession() as session:
        try:
            # ssl=verify: aiohttp 支持直接传布尔值控制是否验证证书
            # proxy=proxy_url: 设置代理
            async with session.get(url, ssl=verify, proxy=proxy_url) as response:

                # 检查状态码，如果不是 200-299 会抛出 aiohttp.ClientResponseError
                response.raise_for_status()

                # response.content 在 requests 里是二进制 bytes
                # 在 aiohttp 里对应的是 await response.read()
                result = await response.read()

                # 如果你确实想要返回文本 (str)，请使用:
                # return await response.text()
            await asyncio.sleep(0.25)
            return result
        except aiohttp.ClientResponseError as e:
            # 捕获 HTTP 错误 (4xx, 5xx)
            print(f"HTTP Error: {e.status} - {e.message}")
            raise
        except aiohttp.ClientError as e:
            # 捕获连接错误、代理错误等
            print(f"Connection Error: {e}")
            raise
async def validate_and_read_pdf(file: UploadFile) -> bytes:
    """Validate and read PDF file.

    Args:
        file: Uploaded file to validate

    Returns:
        bytes: PDF file contents

    Raises:
        HTTPException: If file is not a PDF or cannot be read

    """

    if not file.filename:
        raise HTTPException(status_code=400, detail="File can not be empty")

    if not file.content_type.startswith("application/pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    try:
        return await file.read()
    except Exception as e:
        # logger.error(f"failed to read PDF file: {e}")
        raise HTTPException(status_code=400, detail="Failed to read PDF file") from e
async def validate_url_and_read_pdf(url: str) -> bytes:
    """Validate and read PDF file from url.

    Args:
        url: string that can download the pdf file

    Returns:
        bytes: PDF file contents

    Raises:
        HTTPException: If file is not a PDF or cannot be read

    """

    if not url:
        raise HTTPException(status_code=400, detail="URL can not be empty")

    try:
        result = await http_call(url, verify=False)
        # content_type = response.headers.get("Content-Type")
        # if not content_type or "application/pdf" not in content_type:
        #     raise HTTPException(status_code=400, detail="URL does not point to a PDF file")
        return result

    except Exception as e:
        # logger.error(f"failed to read PDF file: {e}")
        raise HTTPException(status_code=400, detail="Failed to read PDF file from URL") from e

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
# def get_session():
#     """Dependency to get DB session"""
#     session = SessionLocal()
#     try:
#         yield session
#     finally:
#         session.close()
async def get_url_from_id(id_list:list[int],session:AsyncSession):
    """get url list from given id list in sql server"""
    stmt = select(File.id,File.image_url_original, File.extract_method, File.regroup, File.area, File.status, File.business_type).where(File.id.in_(id_list))
    result = (await session.execute(stmt)).all()
    try:

        file_data = [
            {"id": id, "file_url": image_url_original, "extract_method": extract_method, "regroup": regroup, "area": area, "status": status, "business_type":business_type} for
            id,image_url_original, extract_method, regroup, area, status, business_type in result]
        return file_data
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"get file data from sql failed for id:{id_list}: {e}") from e


async def get_ocrres_from_id(id:int, session:AsyncSession):
    """get ocr result,page number chunk from given id in sql server"""
    stmt = select(File.ocr_result,File.page_result).where(File.id == id)
    result = (await session.execute(stmt)).all()
    try:
        # ocr_result, page_number = result
        file_data = [
            {"ocr_result": json.loads(ocr_result), "page_result": json.loads(page_result)} for
            ocr_result, page_result in result]
        # return json.loads(ocr_result), json.loads(page_number)
        return file_data
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"get ocr result from sql failed for id:{id}: {e}") from e

    
# def save_to_db(item_id,ocr_content,abstract_content,pagenumber_chunk,type_list,session):
#     """save ocr and abstract content to sql server"""
#     try:
#         stmt = select(File).where(File.id == item_id)
#         file_record = session.execute(stmt).scalar_one_or_none()
#         if file_record:
#             file_record.ocr_result = json.dumps(ocr_content)  # Assuming ocr_content is a list
#             file_record.ai_result = json.dumps(abstract_content)  # Assuming abstract_content is a dict
#             file_record.page_result = json.dumps(pagenumber_chunk)  # Assuming pagenumber_chunk is a list
#             file_record.status = 2  # Update status to 2 (processed)
#             file_record.image_type = json.dumps(type_list)  # Assuming type_list is a list
#             session.add(file_record)
#             session.commit()
#         else:
#             session.rollback()
#             raise HTTPException(status_code=400, detail=f"Record with id {item_id} not found")
#     except Exception as e:
#         session.rollback()
#         raise HTTPException(status_code=500, detail=f"Failed to save data for id {item_id}: {e}") from e

async def save_to_db_2(item_id,abstract_content,session:AsyncSession):
    """save abstract_content,type_list,status(2) to sql server"""
    try:
        stmt = select(File).where(File.id == item_id)
        file_record = (await session.execute(stmt)).scalar_one_or_none()
        if file_record:
            file_record.ai_result = json.dumps(abstract_content)
            file_record.status = 2  # Update status to 2 (processed)
            # file_record.image_type = json.dumps(type_list)  # Assuming type_list is a list
            file_record.ai_datetime = datetime.datetime.now()
            session.add(file_record)
            await session.commit()
        else:
            await session.rollback()
            raise HTTPException(status_code=400, detail=f"Record with id {id} not found")
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save abstract and status for id {item_id}: {e}") from e

async def save_to_db_3(item_id,ocr_content,pagenumber_chunk,session:AsyncSession):
    """save ocr and pagenumber_chunk to sql server"""
    try:
        stmt = select(File).where(File.id == item_id)
        file_record = (await session.execute(stmt)).scalar_one_or_none()
        if file_record:
            file_record.ocr_result = json.dumps(ocr_content)  # Assuming ocr_content is a list
            file_record.page_result = json.dumps(pagenumber_chunk)  # Assuming pagenumber_chunk is a list
            file_record.ocr_datetime = datetime.datetime.now()
            session.add(file_record)
            await session.commit()
        else:
            await session.rollback()
            raise HTTPException(status_code=400, detail=f"Record with id {item_id} not found")
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save ocr and pagenumber_chunk for id {item_id}: {e}") from e

async def save_to_db_4(item_id,ocr_content,pagenumber_chunk,session:AsyncSession):
    """save ocr(error) and pagenumber_chunk(null) ,status(8) to sql server"""
    try:
        stmt = select(File).where(File.id == item_id)
        file_record = (await session.execute(stmt)).scalar_one_or_none()
        if file_record:
            file_record.ocr_result = json.dumps(ocr_content)  # Assuming ocr_content is a list with error
            file_record.page_result = json.dumps(pagenumber_chunk)  # Assuming pagenumber_chunk is a null
            file_record.status = 8  # Update status to 8 (processed)
            file_record.ocr_datetime = datetime.datetime.now()
            session.add(file_record)
            await session.commit()
        else:
            await session.rollback()
            raise HTTPException(status_code=400, detail=f"Record with id {item_id} not found")
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save ocr error for id {item_id}: {e}") from e

async def save_to_db_5(item_id,abstract_content,session:AsyncSession):
    """save abstract_content(error),type_list([]]),status(9) to sql server"""
    try:
        stmt = select(File).where(File.id == item_id)
        file_record = (await session.execute(stmt)).scalar_one_or_none()
        if file_record:
            file_record.ai_result = json.dumps(abstract_content)
            file_record.status = 9  # Update status to 9
            # file_record.image_type = json.dumps(type_list)  # Assuming type_list is a list
            file_record.ai_datetime = datetime.datetime.now()
            session.add(file_record)
            await session.commit()
        else:
            await session.rollback()
            raise HTTPException(status_code=400, detail=f"Record with id {id} not found")
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save ai error for id {item_id}: {e}") from e

# def validate_page_ranges(target_pages: Annotated[str, Form(...)] = "") -> str:
#     """Validate page range format.
# 
#     Validates that the provided page range string follows the expected format
#     using the PageRangeProcessor validation logic. Provides clear error handling
#     and logging for debugging purposes.
# 
#     Args:
#         target_pages: Page range string to validate (e.g., "1-5,8,10-12")
# 
#     Raises:
#         HTTPException: If page range format is invalid or validation fails
# 
#     """
#     try:
#         if PageRangeProcessor.valid(target_pages):
#             return target_pages
#         raise HTTPException(status_code=400, detail="Invalid page range format")
#     except HTTPException:
#         # Re-raise HTTPExceptions without wrapping
#         raise
#     except Exception as e:
#         logger.error(f"Unexpected error validating page ranges '{target_pages}': {e}")
#         raise HTTPException(status_code=400, detail="Failed to validate page ranges") from e
# 
# 
# def validate_and_parse_config(config: Annotated[str, Form(...)]) -> UUID | TemplateConfigRequest:
#     """Validate and parse configuration data.
# 
#     Attempts to parse the configuration as either a UUID or a TemplateConfigRequest
#     JSON object. The function tries UUID parsing first as it's more lightweight.
# 
#     Args:
#         config: JSON string containing either a UUID string or TemplateConfigRequest object
# 
#     Returns:
#         Parsed configuration as either UUID or TemplateConfigRequest instance
# 
#     Raises:
#         HTTPException: If configuration format is invalid or cannot be parsed
# 
#     """
#     if not config or not config.strip():
#         raise HTTPException(status_code=400, detail="Configuration cannot be empty")
# 
#     config = config.strip()
# 
#     try:
#         # First attempt: Parse as UUID (lightweight operation)
#         return UUID(config)
#     except ValueError:
#         try:
#             # Second attempt: Parse as TemplateConfigRequest JSON
#             return TemplateConfigRequest.model_validate_json(config)
#         except ValidationError as e:
#             logger.error(f"Configuration validation failed: {e}")
#             raise HTTPException(status_code=422, detail=f"Invalid configuration format: {e}") from e
#         except Exception as e:
#             logger.error(f"Unexpected error during configuration parsing: {e}")
#             raise HTTPException(status_code=400, detail="Failed to parse configuration data") from e
# 
# 
# def validate_points_format(points: Annotated[str, Form(...)] = "") -> str:
#     """Validate points format for bounding box coordinates.
# 
#     Validates that the provided points string is either empty or contains valid JSON
#     representing a bounding box with four corner coordinates in the format:
#     {"leftUp":{"x":x1,"y":y1},"leftDown":{"x":x2,"y":y2},"rightUp":{"x":x3,"y":y3},"rightDown":{"x":x4,"y":y4}}
# 
#     Args:
#         points: JSON string containing bounding box coordinates or empty string
# 
#     Returns:
#         str: Validated points string
# 
#     Raises:
#         HTTPException: If points format is invalid
# 
#     """
#     if not points or not points.strip():
#         return points
# 
#     try:
#         points_data = json.loads(points)
# 
#         # Check if it's a dictionary
#         if not isinstance(points_data, dict):
#             raise HTTPException(status_code=400, detail="Points must be a JSON object")
# 
#         # Required corner keys
#         required_corners = ["leftUp", "leftDown", "rightUp", "rightDown"]
# 
#         # Check if all required corners are present
#         for corner in required_corners:
#             if corner not in points_data:
#                 raise HTTPException(status_code=400, detail=f"Missing required corner '{corner}' in points")
# 
#             # Check if corner has x and y coordinates
#             corner_data = points_data[corner]
#             if not isinstance(corner_data, dict):
#                 raise HTTPException(
#                     status_code=400, detail=f"Corner '{corner}' must be an object with x and y coordinates"
#                 )
# 
#             if "x" not in corner_data or "y" not in corner_data:
#                 raise HTTPException(status_code=400, detail=f"Corner '{corner}' must have 'x' and 'y' coordinates")
# 
#             # Check if coordinates are numeric
#             try:
#                 float(corner_data["x"])
#                 float(corner_data["y"])
#             except (ValueError, TypeError):
#                 raise HTTPException(
#                     status_code=400, detail=f"Coordinates for corner '{corner}' must be numeric"
#                 ) from None
# 
#         return points
# 
#     except json.JSONDecodeError as e:
#         logger.error(f"Invalid JSON format in points: {e}")
#         raise HTTPException(status_code=400, detail="Points must be valid JSON") from e
#     except HTTPException:
#         # Re-raise HTTPExceptions without wrapping
#         raise
#     except Exception as e:
#         logger.error(f"Unexpected error validating points '{points}': {e}")
#         raise HTTPException(status_code=400, detail="Failed to validate points format") from e
