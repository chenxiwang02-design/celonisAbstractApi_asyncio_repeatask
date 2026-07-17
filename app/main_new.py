import asyncio
import os
import signal
import sys
import json
import time
from typing import Annotated
import traceback
# from fastapi_limiter.depends import RateLimiter
# from redis.asyncio import Redis
import asyncio

from service.ocr import process_ocr,process_abstract_extraction
from core.logging import logger
from core.schema import OCRRequest, ExtractRequest
from api.deps import (
    fetch_and_lock_ids,
    get_session,
    validate_and_read_pdf,
    validate_url_and_read_pdf,
    get_url_from_id,
    get_ocrres_from_id,
    save_to_db_6,
    save_to_db_7,
    save_to_db_8
)
from api.tools import (
chunk_list,
acquire_lock,
release_lock,
)
from db.session import SessionLocal
# from db.redis import get_redis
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

# 配置日志
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger("worker")

# 从环境变量中获取 Pod 名称（由 K8s 注入，见后文 K8s 配置）
# POD_NAME = os.getenv("POD_NAME", "local-worker")
# BATCH_SIZE = 10  # 每个 Pod 每次捞取的 ID 数量
# POLL_INTERVAL = 60  # 轮询间隔（秒）
# MAX_CONCURRENT_TASKS = 2  # Pod 内部 asyncio 最大并发协程数

# 全局运行状态标志，用于优雅停机
keep_running = True
active_tasks = set()

# async def shutdown(sig, loop):
#     """优雅停机信号处理"""
#     global keep_running
#     logger.info(f"Received exit signal {sig.name}...")
#     keep_running = False  # 停止新的轮询
#
#     # 获取当前所有正在运行的 task (除了当前的 shutdown task)
#     tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
#     logger.info(f"Waiting for {len(tasks)} remaining tasks to complete...")
#
#     # 给在运行的任务一些时间完成
#     await asyncio.gather(*tasks, return_exceptions=True)
#     loop.stop()

# def setup_signal_handlers(loop):
#     """注册 K8s 停止信号"""
#     for sig in (signal.SIGINT, signal.SIGTERM):
#         loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(shutdown(s, loop)))
async def process_single_chunk(chunk_ids: list):
    """
    接收一批 chunk_ids，并在内部为这一批次创建一个独立的 session。
    """
    # 这个函数改一改，其中的exception对应的status的更新（deps里面session并不需要带着锁，因为一开始入口的时候有锁，其他pod不会处理），还有各种result的更新
    # start = time.time()
    id_list = chunk_ids
    logger.info(
        f"-----------------------------Starting ocr and extraction for id chunk list: {id_list}------------------------------------")
    print(
        f"-----------------------------Starting ocr and extraction for id chunk list: {id_list}------------------------------------")

    # 使用现有的 SessionLocal 创建独立的 Session
    async with SessionLocal() as session:
        # 循环处理这一批次的 IDs
        for id in id_list:
            start = time.time()
            file_datas = await get_url_from_id([id], session)
            item = file_datas[0]
            # file_datas = await get_url_from_id(id_list,session)
            # for item in file_datas:

            try:
                id = item['id']
                file_url = item['file_url']
                pdf_bytes = await validate_url_and_read_pdf(file_url,inter=settings.inter_AP)
                area = item['area']
                extract_method = item['extract_method']
                regroup = item['regroup']
                status_value = item['status']
                ocr_status = item['ocr_status']
                extraction_status = item['extraction_status']
                business_type = item['business_type']
                logger.info(f"Processing file with id {id}, url: {file_url}, status: {status_value}, ocr_status: {ocr_status}, extraction_status: {extraction_status}")
                print(f"Processing file with id {id}, url: {file_url}, status: {status_value}, ocr_status: {ocr_status}, extraction_status: {extraction_status}")
            except Exception as e:
                logger.error(f"Error retrieving file data for id {id}: {e}")
                print(f"Error retrieving file data for id {id}: {e}")
                traceback.print_exc()

                if "400" in str(e) and "Failed to read PDF file from URL" in str(e):
                    """存储20到transfer status"""
                    print(f"pass the id:{id} for retry later")
                    logger.info(f"pass the id:{id} for retry later")
                    await save_to_db_6(id, transfer_status=20, ocr_status=30, ocr_result=[str(e)], session=session)
                    continue

                elif "[WinError 64]" in str(e) or "network name is no longer available" in str(e):
                    """存储20到transfer status"""
                    print(f"pass the id:{id} for retry later")
                    logger.info(f"pass the id:{id} for retry later")
                    await save_to_db_6(id, transfer_status=20, ocr_status=30, ocr_result=[str(e)], session=session)
                    continue

                else:
                    # raise HTTPException(status_code=400, detail="Failed to read PDF file from URL") from e # 如果有这句后面的内容全不会执行，直接会返回400
                    """# 存储error到ocr_content，pagenumber_chunk为空到数据库中，status存8"""
                    # ocr_content = [str(e)]
                    # pagenumber_chunk = []
                    # await save_to_db_4(id, ocr_content, pagenumber_chunk, session)
                    await save_to_db_6(id, transfer_status=80, ocr_status=30, ocr_result=[str(e)], session=session)
                    continue

            # if status_value == 0:
            if ocr_status != 40: # process ocr+extraction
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
                    # await save_to_db_3(id, ocr_content, pagenumber_chunk, session)
                    await save_to_db_7(id, ocr_status=40, ocr_result=ocr_content,pagenumber_chunk=pagenumber_chunk, session=session)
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
                        save_to_db_6(id, transfer_status=20, ocr_status=30, ocr_result=[str(e)], session=session)
                        continue
                    else:
                        """# 存储error到ocr_content，pagenumber_chunk为空到数据库中，status存8"""
                        ocr_content = [str(e)]
                        pagenumber_chunk = []
                        await save_to_db_6(id, transfer_status=80, ocr_status=30, ocr_result=[str(e)], session=session)
                        # await save_to_db_4(id, ocr_content, pagenumber_chunk, session)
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
                    # await save_to_db_2(id, abstract_content, session)
                    await save_to_db_8(id, extraction_status=40, extraction_result=abstract_content, transfer_status=60, session=session)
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
                        abstract_content = {'error': str(e)}
                        await save_to_db_8(id, extraction_status=30, extraction_result=abstract_content, transfer_status=20,
                                           session=session)
                        continue

                    else:
                        """# 存储error到abstract_content，type_list为空到数据库中，status存9"""

                        abstract_content = {'error': str(e)}
                        type_list = []
                        # await save_to_db_5(id, abstract_content, session)  # 先不存错误了，让后台重新跑ai
                        await save_to_db_8(id, extraction_status=30, extraction_result=abstract_content, transfer_status=80,
                                     session=session)
                        traceback.print_exc()
                        continue

            elif ocr_status == 40:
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
                    # await save_to_db_2(id, abstract_content, session)
                    await save_to_db_8(id, extraction_status=40, extraction_result=abstract_content, transfer_status=60,
                                       session=session)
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
                        abstract_content = {'error': str(e)}
                        await save_to_db_8(id, extraction_status=30, extraction_result=abstract_content,
                                           transfer_status=20,
                                           session=session)
                        continue

                    else:
                        """# 存储error到abstract_content，type_list为空到数据库中，status存9"""

                        abstract_content = {'error': str(e)}
                        type_list = []
                        # await save_to_db_5(id, abstract_content, session)  # 先不存错误了，让后台重新跑ai
                        await save_to_db_8(id, extraction_status=30, extraction_result=abstract_content,
                                           transfer_status=80,
                                           session=session)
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


async def process_batch_concurrently(id_list: list,chunk_size: int=7):
    chunk_size = chunk_size
    tasks = [process_single_chunk(chunk) for chunk in chunk_list(id_list, chunk_size)]

    # gather 会等待所有 chunk 处理完，并返回一个结果列表
    results = await asyncio.gather(*tasks)
    return results

# async def main():
#     global keep_running
#     loop = asyncio.get_running_loop()
#     setup_signal_handlers(loop)
#
#     logger.info(f"Worker {POD_NAME} started.")
#
#     while keep_running:
#         try:
#             # 1. 安全地获取分配给当前 Pod 的 ID 列表
#             id_list = await fetch_and_lock_ids()
#
#             if id_list:
#                 logger.info(f"[{POD_NAME}] Claimed {len(id_list)} tasks. Starting concurrent processing...")
#                 await process_batch_concurrently(id_list, 7)
#             else:
#                 # 没有任务，稍微等待再继续轮询
#                 await asyncio.sleep(POLL_INTERVAL)
#
#         except asyncio.CancelledError:
#             logger.warning("Main loop cancelled.")
#             break
#         except Exception as e:
#             logger.error(f"Error in main loop: {e}")
#             await asyncio.sleep(POLL_INTERVAL)  # 避免异常不断循环导致 CPU 暴涨
#
#     logger.info("Worker has cleanly exited.")


# 定义一个全局的退出信号事件
shutdown_event = asyncio.Event()

async def main():
    logger.info(f"Worker {POD_NAME} started.")


    while not shutdown_event.is_set():
        try:
            # 1. 正常的获取并锁定任务
            async with SessionLocal() as session:
                id_list = await fetch_and_lock_ids(session=session)

            if id_list:
                logger.info(f"[{POD_NAME}] Claimed {len(id_list)} tasks. Processing...")

                # 2. 正常并发处理（此处即使收到信号，也会等这批执行完，因为没有写 cancel 逻辑）
                await process_batch_concurrently(id_list, 7)
            else:
                # 3. 核心改进：用 wait_for 监听 shutdown_event 来代替普通的 sleep
                #    如果没有信号，它会等待 POLL_INTERVAL 秒后超时，进入下一次循环。
                #    如果中途收到退出信号，shutdown_event.wait() 会被立刻唤醒，从而立刻退出循环，零延迟！
                logger.info(f"[{POD_NAME}] No tasks found. Waiting for {POLL_INTERVAL} seconds or until shutdown signal...")
                try:
                    await asyncio.wait_for(shutdown_event.wait(), timeout=POLL_INTERVAL)
                except asyncio.TimeoutError:
                    pass  # 说明只是正常的等待超时，继续下一次循环

        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            try:
                await asyncio.wait_for(shutdown_event.wait(), timeout=POLL_INTERVAL)
            except asyncio.TimeoutError:
                pass

    logger.info("Worker has cleanly exited.")


async def shutdown(sig):
    """优雅停机信号处理"""
    logger.info(f"Received exit signal {sig.name}...")

    # 触发事件。如果 main() 此时正在 sleep 等待，它会立刻醒来并退出循环
    shutdown_event.set()

    logger.info("Waiting for the main worker task to finish current batch...")


if __name__ == "__main__":
    # 从环境变量中获取 Pod 名称（由 K8s 注入，见后文 K8s 配置）
    POD_NAME = os.getenv("POD_NAME", "local-worker")
    BATCH_SIZE = 10  # 每个 Pod 每次捞取的 ID 数量
    POLL_INTERVAL = 30  # 轮询间隔（秒）
    MAX_CONCURRENT_TASKS = 2  # Pod 内部 asyncio 最大并发协程数

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # 4. 显式创建并保存主任务的 Task 对象
    main_task = loop.create_task(main())

    if sys.platform == "win32":
        # === Windows 本地开发环境 ===
        # Windows 不支持 loop.add_signal_handler，故使用原生的 signal.signal
        # 使用 loop.call_soon_threadsafe 确保安全地从原生信号回调中唤醒并触发 asyncio 的事件
        signal.signal(
            signal.SIGINT,
            lambda sig, frame: loop.call_soon_threadsafe(shutdown_event.set)
        )
        logger.info("Registered Windows Ctrl+C handler successfully.")

    else:
        # 5. 遇到如下两种信号的时候，注册一个回调函数来触发 shutdown() 协程，会把shutdown函数变成一个协程插入到排队队列中
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(
                sig,
                lambda s=sig: asyncio.create_task(shutdown(s))
            )

    try:
        loop.run_until_complete(main_task)
    except Exception as e:
        logger.error(f"Loop exited with exception: {e}")
    finally:
        loop.close()