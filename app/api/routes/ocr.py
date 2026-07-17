import json
import time
from typing import Annotated
import traceback
from fastapi_limiter.depends import RateLimiter
from redis.asyncio import Redis
import asyncio

from service.ocr import process_ocr,process_abstract_extraction

from api.deps import (
    get_session,
    validate_and_read_pdf,
    validate_url_and_read_pdf,
    get_url_from_id,
    get_ocrres_from_id,
    save_to_db_2,
    save_to_db_3,
    save_to_db_4,
    save_to_db_5,
)
from api.tools import (
chunk_list,
acquire_lock,
release_lock,
)
from db.session import SessionLocal
from db.redis import get_redis
from core.config import settings
from core.logging import logger
from core.schema import (
    # ConfigContentOptimizeRequest,
    ExtractMethod,
    Area,
    ExtractRequest,
    ExtractResponse,
    OCRRequest,
    OCRResponse,
    IDListRequest,
    Message,
    # LabelType,
    # PromptOptimizeRequest,
    # PromptOptimizeResponse,
    # ScanRequest,
    # ScanResponse,
)
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from pydantic import ValidationError

router = APIRouter()

@router.post("/ocr")
async def ocr(
    session: Annotated[Session, Depends(get_session)],
    # session,
    file: Annotated[UploadFile, File(...)],
    # ocr_method: Annotated[OCRMethod, Form(...)] = settings.DEFAULT_OCR_METHOD,# OCR = 0
    regroup: Annotated[bool, Form(...)] = settings.DEFAULT_REGROUP, # True
) -> list[list[str]]:
    """Convert PDF into ocr text using specified configuration from api.

    Args:
        session: Active asynchronous database session
        file: Uploaded PDF file to process
        ocr_method: ocr method to use(ocr or ai enhanced ocr)
        regroup: Whether to regroup files before ocr

    Returns:
        List of List with str, each page ocr content is a str
        e.g. regroup reuslt [['ocr_page1','ocr_page2'],['ocr_page3']]
        e.g. no regroup reuslt [['ocr_page1','ocr_page2','ocr_page3']]
    """
    start = time.time()

    pdf_bytes = validate_and_read_pdf(file)

    request = OCRRequest(
        pdf_bytes=pdf_bytes,
        ocr_method=ocr_method,
        regroup=regroup,
    )

    logger.debug(
        f"Processing ocr request: pdf in bytes={len(pdf_bytes)}, "
        f"{request.regroup=}, "
        f"{request.ocr_method=}",
    )

    response = await process_ocr(session=session, request=request) # dict[str, dict[str, Any]]
    elapsed = time.time() - start
    logger.debug(f"OCR completed, elapsed_time={elapsed}")
    return OCRResponse(ocr=response)

@router.post("/extract")
async def extract(
    # session: Annotated[AsyncSession, Depends(get_session)],
    session: Annotated[Session, Depends(get_session)],
    ocr_content: Annotated[list, Form(...)], # [['ocr_page1','ocr_page2'],['ocr_page3']]
    area: Annotated[Area, Form(...)], # Area enum
) -> ExtractResponse:
    """Extract abstract from ocr_result.

    Args:
        session: Active asynchronous database session
        ocr_content: OCR content as list of list of strings
        area: Area enum specifying the area to extract (e.g., AP=0, CHINA=1)

    Returns:
        ExtractResponse containing extracted abstract information
    """
    start = time.time()

    request = ExtractRequest(
        ocr_content=ocr_content,
        area=area,
    )

    logger.debug(
        f"Processing extraction request: ocr_content={len(ocr_content)}, "
        f"{request.area=}, "
    )

    response = service.ocr.process_abstract_extraction(session=session, request=request)
    elapsed = time.time() - start
    logger.debug(f"Extraction completed, elapsed_time={elapsed}")
    return ExtractResponse(abstract=response) # Dict[str, Dict[str, Any]]


async def process_single_chunk(chunk_ids: list):
    """
    接收一批 chunk_ids，并在内部为这一批次创建一个独立的 session。
    """
    start = time.time()
    id_list = chunk_ids
    logger.info(
        f"-----------------------------Starting ocr and extraction for id chunk list: {id_list}------------------------------------")
    print(
        f"-----------------------------Starting ocr and extraction for id chunk list: {id_list}------------------------------------")

    # 使用现有的 SessionLocal 创建独立的 Session
    async with SessionLocal() as session:
        # 循环处理这一批次的 IDs
        for id in id_list:
            file_datas = await get_url_from_id([id], session)
            item = file_datas[0]
            # file_datas = await get_url_from_id(id_list,session)
            # for item in file_datas:

            try:
                id = item['id']
                file_url = item['file_url']
                pdf_bytes = await validate_url_and_read_pdf(file_url)
                area = item['area']
                extract_method = item['extract_method']
                regroup = item['regroup']
                status_value = item['status']
                business_type = item['business_type']
                logger.info(f"Processing file with id {id}, url: {file_url}, status: {status_value}")
                print(f"Processing file with id {id}, url: {file_url}, status: {status_value}")
            except Exception as e:
                logger.error(f"Error retrieving file data for id {id}: {e}")
                print(f"Error retrieving file data for id {id}: {e}")
                traceback.print_exc()
                if "400" in str(e) and "Failed to read PDF file from URL" in str(e):
                    print(f"pass the id:{id} for retry later")
                    logger.info(f"pass the id:{id} for retry later")
                    continue

                elif "[WinError 64]" in str(e) or "network name is no longer available" in str(e):
                    print(f"pass the id:{id} for retry later")
                    logger.info(f"pass the id:{id} for retry later")
                    continue

                else:
                    # raise HTTPException(status_code=400, detail="Failed to read PDF file from URL") from e # 如果有这句后面的内容全不会执行，直接会返回400
                    """# 存储error到ocr_content，pagenumber_chunk为空到数据库中，status存8"""
                    ocr_content = [str(e)]
                    pagenumber_chunk = []
                    await save_to_db_4(id, ocr_content, pagenumber_chunk, session)
                    continue

            if status_value == 0:
                try:
                    request_ocr = OCRRequest(
                        pdf_bytes=pdf_bytes,
                        regroup=regroup,
                    )

                    logger.debug(
                        f"Processing ocr request: pdf in bytes={len(pdf_bytes)}, "
                        f"{request_ocr.regroup=}, "
                    )

                    pagenumber_chunk, ocr_content = await process_ocr(session=session,
                                                                      request=request_ocr)  # [[pagenumber1,pagenumber2],[pagenumber3]]，[['ocr_page1','ocr_page2'],['ocr_page3']]
                    elapsed = time.time() - start
                    """# 存储ocr_content，pagenumber_chunk到数据库中"""
                    await save_to_db_3(id, ocr_content, pagenumber_chunk, session)
                    logger.debug(f"OCR completed, elapsed_time={elapsed}")

                # except ValidationError as e:
                #     logger.error(f"Validation error while processing OCR for file with id {id}: {e}")
                #     print(f"Validation error while processing OCR for file with id {id}: {e}")
                #     print(f"pass the id:{id} for retry later")
                #     logger.info(f"pass the id:{id} for retry later")
                #     continue

                except Exception as e:
                    logger.error(f"Error while processing OCR for file with id {id}: {e}")
                    print(f"Error while processing OCR for file with id {id}: {e}")
                    retry_errors = ["[WinError 64]", "network name is no longer available", "json_invalid"]
                    if any(err in str(e) for err in retry_errors):
                        print(f"pass the id:{id} for retry later")
                        logger.info(f"pass the id:{id} for retry later")
                        continue
                    else:
                        """# 存储error到ocr_content，pagenumber_chunk为空到数据库中，status存8"""
                        ocr_content = [str(e)]
                        pagenumber_chunk = []
                        await save_to_db_4(id, ocr_content, pagenumber_chunk, session)
                        traceback.print_exc()
                        continue
                        # raise HTTPException(status_code=400, detail=e) from e

                try:
                    request_ext = ExtractRequest(
                        ocr_content=ocr_content,
                        pagenumber_chunk=pagenumber_chunk,
                        pdf_bytes=pdf_bytes,
                        extract_method=extract_method,
                        area=area,
                        business_type=business_type,
                    )

                    logger.debug(
                        f"Processing extraction request: ocr_content={len(ocr_content)}, "
                        f"{pagenumber_chunk=}, "
                        f"{request_ext.area=}, "
                        f"{request_ext.extract_method=}"
                    )
                    # 加入一个输入是pdf bytes，此处以单个pdf文件为单位，在下面的函数里再进行分块
                    abstract_content, type_list = await process_abstract_extraction(session=session,
                                                                                    request=request_ext)  # ExtractResponse(file_abstract=abstract_content,pagenumber_chunk=pagenumber_chunk)
                    elapsed = time.time() - start

                    """# abstract_content和type_list存入到数据库中,status存2"""
                    await save_to_db_2(id, abstract_content, session)
                    logger.debug(f"Extraction completed, elapsed_time={elapsed}")

                # except ValidationError as e:
                #     logger.error(f"Validation error while processing AI abstract for file with id {id}: {e}")
                #     print(f"Validation error while processing AI abstract for file with id {id}: {e}")
                #     print(f"pass the id:{id} for retry later")
                #     logger.info(f"pass the id:{id} for retry later")
                #     continue

                except Exception as e:
                    logger.error(f"Error while processing AI abstract for file with id {id}: {e}")
                    print(f"Error while processing AI abstract for file with id {id}: {e}")

                    retry_errors = ["RateLimitReached", "NoneType", "json_invalid","length limit was reached"]
                    if any(err in str(e) for err in retry_errors):
                        print(f"pass the id:{id} for retry later")
                        logger.info(f"pass the id:{id} for retry later")
                        continue

                    else:
                        """# 存储error到abstract_content，type_list为空到数据库中，status存9"""

                        abstract_content = {'error': str(e)}
                        type_list = []
                        await save_to_db_5(id, abstract_content, session)  # 先不存错误了，让后台重新跑ai
                        traceback.print_exc()
                        continue

            elif status_value == 3:
                logger.info(
                    f"Starting only AI extraction for id: {id}")
                print(
                    f"Starting only AI extraction for id: {id}")
                try:
                    file_datas_2 = await get_ocrres_from_id(id, session)
                    for item_2 in file_datas_2:
                        if not item_2['ocr_result']:
                            logger.info(f"ocr_result not found for id {item['id']}")
                        if not item_2['page_result']:
                            logger.info(f"page_result not found for id {item['id']}")
                        ocr_content = item_2['ocr_result']
                        pagenumber_chunk = item_2['page_result']

                    request_ext = ExtractRequest(
                        ocr_content=ocr_content,
                        pagenumber_chunk=pagenumber_chunk,
                        pdf_bytes=pdf_bytes,
                        extract_method=extract_method,
                        area=area,
                        business_type=business_type,
                    )

                    logger.debug(
                        f"Processing extraction request: ocr_content={len(ocr_content)}, "
                        f"{pagenumber_chunk=}, "
                        f"{request_ext.area=}, "
                        f"{request_ext.extract_method=}"
                    )
                    # 加入一个输入是pdf bytes，此处以单个pdf文件为单位，在下面的函数里再进行分块
                    abstract_content, type_list = await process_abstract_extraction(session=session,
                                                                                    request=request_ext)  # ExtractResponse(file_abstract=abstract_content,pagenumber_chunk=pagenumber_chunk)
                    elapsed = time.time() - start
                    """# abstract_content和type_list存入到数据库中,status存2"""
                    await save_to_db_2(id, abstract_content, session)
                    logger.debug(f"Extraction completed, elapsed_time={elapsed}")

                # except ValidationError as e:
                #     logger.error(f"Validation error while processing AI abstract for file with id {id}: {e}")
                #     print(f"Validation error while processing AI abstract for file with id {id}: {e}")
                #     print(f"pass the id:{id} for retry later")
                #     logger.info(f"pass the id:{id} for retry later")
                #     continue

                except Exception as e:
                    logger.error(f"Error while processing AI abstract for file with id {id}: {e}")
                    print(f"Error while processing AI abstract for file with id {id}: {e}")
                    retry_errors = ["RateLimitReached", "NoneType", "json_invalid","length limit was reached"]
                    if any(err in str(e) for err in retry_errors):
                        print(f"pass the id:{id} for retry later")
                        logger.info(f"pass the id:{id} for retry later")
                        continue

                    else:
                        """# 存储error到abstract_content，type_list为空到数据库中，status存9"""

                        abstract_content = {'error': str(e)}
                        type_list = []
                        await save_to_db_5(id, abstract_content, session)  # 先不存错误了，让后台重新跑ai
                        traceback.print_exc()
                        continue


            else:
                logger.debug(
                    f"File with id {id} has already been processed, skipping.Please set status as 0 to initiate a new run")
                print(
                    f"File with id {id} has already been processed, skipping.Please set status as 0 to initiate a new run")
                continue
        elapsed_all = time.time() - start
        print(f"All files in chunk list {id_list} extraction completed, elapsed_time={elapsed_all}")
        logger.debug(f"All files in chunk list {id_list} extraction completed, elapsed_time={elapsed_all}")


async def process_batch_concurrently(id_list: list,chunk_size: int):
    chunk_size = chunk_size
    tasks = [process_single_chunk(chunk) for chunk in chunk_list(id_list, chunk_size)]

    # gather 会等待所有 chunk 处理完，并返回一个结果列表
    results = await asyncio.gather(*tasks)
    return results

@router.post("/ocr_extract", dependencies=[Depends(RateLimiter(times=5, seconds=60))])
# @limiter.limit("5/minute")
async def ocr_extract(
        request: IDListRequest,
        redis: Redis = Depends(get_redis)
):
    id_list = request.id_list

    # 1. Redis 分布式锁逻辑
    ids_to_process = await acquire_lock(redis, id_list)
    if not ids_to_process:
        logger.info(f"All IDs are currently being processed by other requests. Skipping this request:{id_list}")
        print(f"All IDs are currently being processed by other requests. Skipping this request:{id_list}")
        return {"status": "skipped", "message": "All IDs are being processed."}
    try:
        # 2. 调用后台并行任务
        await process_batch_concurrently(ids_to_process,7)
    finally:
        # 3. 释放锁
        await release_lock(redis, ids_to_process)

    return Response(status_code=status.HTTP_204_NO_CONTENT)

# @router.post("/ocr_extract",dependencies=[Depends(RateLimiter(times=5, seconds=60))])
# async def ocr_extract(
#     session: Annotated[AsyncSession, Depends(get_session)],
#     request: IDListRequest,
#     # area: Annotated[Area, Form(...)], # Area enum
#     # extract_method: Annotated[ExtractMethod, Form(...)] = settings.DEFAULT_EXTRACT_METHOD,# OCR = 0
#     # regroup: Annotated[bool, Form(...)] = settings.DEFAULT_REGROUP, # True
# ) -> ExtractResponse:
#     """Extract abstract from PDF using specified configuration from db.
#
#     Args:
#         session: Active asynchronous database session
#         id_list: id list to find file urls in sql
#         area: Area enum specifying the area to extract (e.g., AP=0, CHINA=1)
#         extract_method: Extraction method to use(only ocr source or ai enhanced+ ocr source)
#         regroup: Whether to regroup files before ocr
#
#     Returns:
#         ExtractResponse containing extracted abstract information
#     """
#     start = time.time()
#
#     id_list = request.id_list
#     logger.info(f"-----------------------------Starting ocr and extraction for id list: {id_list}------------------------------------")
#     print(f"-----------------------------Starting ocr and extraction for id list: {id_list}------------------------------------")
#
#     for id in id_list:
#         file_datas = await get_url_from_id([id], session)
#         item = file_datas[0]
#     # file_datas = await get_url_from_id(id_list,session)
#     # for item in file_datas:
#
#         try:
#             id = item['id']
#             file_url = item['file_url']
#             pdf_bytes = await validate_url_and_read_pdf(file_url)
#             area = item['area']
#             extract_method = item['extract_method']
#             regroup = item['regroup']
#             status_value = item['status']
#             business_type = item['business_type']
#             logger.info(f"Processing file with id {id}, url: {file_url}, status: {status_value}")
#             print(f"Processing file with id {id}, url: {file_url}, status: {status_value}")
#         except Exception as e:
#             logger.error(f"Error retrieving file data for id {id}: {e}")
#             print(f"Error retrieving file data for id {id}: {e}")
#             traceback.print_exc()
#             if "400" in str(e) and "Failed to read PDF file from URL" in str(e):
#                 print(f"pass the id:{id} for retry later")
#                 logger.info(f"pass the id:{id} for retry later")
#                 continue
#
#             elif "[WinError 64]" in str(e) or "network name is no longer available" in str(e):
#                 print(f"pass the id:{id} for retry later")
#                 logger.info(f"pass the id:{id} for retry later")
#                 continue
#
#             else:
#                 # raise HTTPException(status_code=400, detail="Failed to read PDF file from URL") from e # 如果有这句后面的内容全不会执行，直接会返回400
#                 """# 存储error到ocr_content，pagenumber_chunk为空到数据库中，status存8"""
#                 ocr_content = [str(e)]
#                 pagenumber_chunk = []
#                 await save_to_db_4(id, ocr_content, pagenumber_chunk, session)
#                 continue
#
#
#
#         if status_value == 0:
#             try:
#                 request_ocr = OCRRequest(
#                     pdf_bytes=pdf_bytes,
#                     regroup=regroup,
#                 )
#
#                 logger.debug(
#                     f"Processing ocr request: pdf in bytes={len(pdf_bytes)}, "
#                     f"{request_ocr.regroup=}, "
#                 )
#
#                 pagenumber_chunk,ocr_content = await process_ocr(session=session, request=request_ocr)  # [[pagenumber1,pagenumber2],[pagenumber3]]，[['ocr_page1','ocr_page2'],['ocr_page3']]
#                 elapsed = time.time() - start
#                 """# 存储ocr_content，pagenumber_chunk到数据库中"""
#                 await save_to_db_3(id, ocr_content, pagenumber_chunk, session)
#                 logger.debug(f"OCR completed, elapsed_time={elapsed}")
#
#             # except ValidationError as e:
#             #     logger.error(f"Validation error while processing OCR for file with id {id}: {e}")
#             #     print(f"Validation error while processing OCR for file with id {id}: {e}")
#             #     print(f"pass the id:{id} for retry later")
#             #     logger.info(f"pass the id:{id} for retry later")
#             #     continue
#
#             except Exception as e:
#                 logger.error(f"Error while processing OCR for file with id {id}: {e}")
#                 print(f"Error while processing OCR for file with id {id}: {e}")
#                 retry_errors = ["[WinError 64]", "network name is no longer available", "json_invalid"]
#                 if any(err in str(e) for err in retry_errors):
#                     print(f"pass the id:{id} for retry later")
#                     logger.info(f"pass the id:{id} for retry later")
#                     continue
#                 else:
#                     """# 存储error到ocr_content，pagenumber_chunk为空到数据库中，status存8"""
#                     ocr_content = [str(e)]
#                     pagenumber_chunk = []
#                     await save_to_db_4(id, ocr_content, pagenumber_chunk, session)
#                     traceback.print_exc()
#                     continue
#                     # raise HTTPException(status_code=400, detail=e) from e
#
#             try:
#                 request_ext = ExtractRequest(
#                     ocr_content=ocr_content,
#                     pagenumber_chunk = pagenumber_chunk,
#                     pdf_bytes = pdf_bytes,
#                     extract_method=extract_method,
#                     area=area,
#                     business_type=business_type,
#                 )
#
#                 logger.debug(
#                     f"Processing extraction request: ocr_content={len(ocr_content)}, "
#                     f"{pagenumber_chunk=}, "
#                     f"{request_ext.area=}, "
#                     f"{request_ext.extract_method=}"
#                 )
#                 # 加入一个输入是pdf bytes，此处以单个pdf文件为单位，在下面的函数里再进行分块
#                 abstract_content,type_list = await process_abstract_extraction(session=session, request=request_ext) # ExtractResponse(file_abstract=abstract_content,pagenumber_chunk=pagenumber_chunk)
#                 elapsed = time.time() - start
#
#                 """# abstract_content和type_list存入到数据库中,status存2"""
#                 await save_to_db_2(id,abstract_content,session)
#                 logger.debug(f"Extraction completed, elapsed_time={elapsed}")
#
#             # except ValidationError as e:
#             #     logger.error(f"Validation error while processing AI abstract for file with id {id}: {e}")
#             #     print(f"Validation error while processing AI abstract for file with id {id}: {e}")
#             #     print(f"pass the id:{id} for retry later")
#             #     logger.info(f"pass the id:{id} for retry later")
#             #     continue
#
#             except Exception as e:
#                 logger.error(f"Error while processing AI abstract for file with id {id}: {e}")
#                 print(f"Error while processing AI abstract for file with id {id}: {e}")
#
#                 retry_errors = ["RateLimitReached", "NoneType", "json_invalid","length limit was reached"]
#                 if any(err in str(e) for err in retry_errors):
#                     print(f"pass the id:{id} for retry later")
#                     logger.info(f"pass the id:{id} for retry later")
#                     continue
#
#                 else:
#                     """# 存储error到abstract_content，type_list为空到数据库中，status存9"""
#
#                     abstract_content = {'error': str(e)}
#                     type_list = []
#                     await save_to_db_5(id, abstract_content, session)# 先不存错误了，让后台重新跑ai
#                     traceback.print_exc()
#                     continue
#
#         elif status_value == 3:
#             logger.info(
#                 f"Starting only AI extraction for id: {id}")
#             print(
#                 f"Starting only AI extraction for id: {id}")
#             try:
#                 file_datas_2 = await get_ocrres_from_id(id, session)
#                 for item_2 in file_datas_2:
#                     if not item_2['ocr_result']:
#                         logger.info(f"ocr_result not found for id {item['id']}")
#                     if not item_2['page_result']:
#                         logger.info(f"page_result not found for id {item['id']}")
#                     ocr_content = item_2['ocr_result']
#                     pagenumber_chunk = item_2['page_result']
#
#                 request_ext = ExtractRequest(
#                     ocr_content=ocr_content,
#                     pagenumber_chunk=pagenumber_chunk,
#                     pdf_bytes=pdf_bytes,
#                     extract_method=extract_method,
#                     area=area,
#                     business_type=business_type,
#                 )
#
#                 logger.debug(
#                     f"Processing extraction request: ocr_content={len(ocr_content)}, "
#                     f"{pagenumber_chunk=}, "
#                     f"{request_ext.area=}, "
#                     f"{request_ext.extract_method=}"
#                 )
#                 # 加入一个输入是pdf bytes，此处以单个pdf文件为单位，在下面的函数里再进行分块
#                 abstract_content, type_list = await process_abstract_extraction(session=session,
#                                                                request=request_ext)  # ExtractResponse(file_abstract=abstract_content,pagenumber_chunk=pagenumber_chunk)
#                 elapsed = time.time() - start
#                 """# abstract_content和type_list存入到数据库中,status存2"""
#                 await save_to_db_2(id, abstract_content,session)
#                 logger.debug(f"Extraction completed, elapsed_time={elapsed}")
#
#             # except ValidationError as e:
#             #     logger.error(f"Validation error while processing AI abstract for file with id {id}: {e}")
#             #     print(f"Validation error while processing AI abstract for file with id {id}: {e}")
#             #     print(f"pass the id:{id} for retry later")
#             #     logger.info(f"pass the id:{id} for retry later")
#             #     continue
#
#             except Exception as e:
#                 logger.error(f"Error while processing AI abstract for file with id {id}: {e}")
#                 print(f"Error while processing AI abstract for file with id {id}: {e}")
#                 retry_errors = ["RateLimitReached", "NoneType", "json_invalid","length limit was reached"]
#                 if any(err in str(e) for err in retry_errors):
#                     print(f"pass the id:{id} for retry later")
#                     logger.info(f"pass the id:{id} for retry later")
#                     continue
#
#                 else:
#                     """# 存储error到abstract_content，type_list为空到数据库中，status存9"""
#
#                     abstract_content = {'error': str(e)}
#                     type_list = []
#                     await save_to_db_5(id, abstract_content, session)# 先不存错误了，让后台重新跑ai
#                     traceback.print_exc()
#                     continue
#
#
#         else:
#             logger.debug(f"File with id {id} has already been processed, skipping.Please set status as 0 to initiate a new run")
#             print(f"File with id {id} has already been processed, skipping.Please set status as 0 to initiate a new run")
#             continue
#
#         # except Exception as e:
#         #     logger.error(f"Error processing file with id {id}: {e}")
#         #     print(f"Error processing file with id {id}: {e}")
#         #     # ocr_content = [str(e)]
#         #     # abstract_content = {'error': str(e)}
#         #     # pagenumber_chunk = []
#         #     # type_list = []
#         #     # save_to_db(id, ocr_content, abstract_content, pagenumber_chunk, type_list, session)
#         #     traceback.print_exc()
#
#
#     elapsed_all = time.time() - start
#     print(f"All files in list {id_list} extraction completed, elapsed_time={elapsed_all}")
#     logger.debug(f"All files in list {id_list} extraction completed, elapsed_time={elapsed_all}")
#     return Response(status_code=status.HTTP_204_NO_CONTENT)# Dict[str, Dict[str, Any]], List[List[str]]



# @router.post("/hello")
# async def hello_world(item: Message):
#     return {"received": item.message}