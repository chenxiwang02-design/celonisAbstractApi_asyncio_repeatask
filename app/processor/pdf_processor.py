from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
import asyncio

import fitz
from core.errors import ImageProcessingError, PDFProcessingError
from core.logging import logger
# from core.schema import OCRMethod
# from PIL import Image
# from processor.image_processor import ImageProcessor
# from .azure_document_processor import get_document_intelligence_client,azure_document_processor_page
from .azure_document_processor import AzureDocumentProcessor
from graph.llm.structured_llm import structured_page_llm
from langchain_community.callbacks import get_openai_callback
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


class PDFProcessor:
    @staticmethod
    def open_pdf(pdf_file: bytes) :
        try:
            pdf = fitz.open(stream=pdf_file, filetype="pdf")
            yield pdf
        finally:
            pdf.close()

    @staticmethod
    async def load_pdf_pages(pdf: fitz.Document) -> AsyncGenerator[tuple[int, fitz.Page], None]:
        try:
            for page_index in range(pdf.page_count):
                logger.debug(f"loading page {page_index}")
                yield page_index, pdf.load_page(page_index)
        except Exception as e:
            raise PDFProcessingError(f"failed to load PDF page: {str(e)}") from e


    @staticmethod
    def get_pdf_page_count(pdf_file: bytes) -> int:
        try:
            pdf = fitz.open(stream=pdf_file, filetype="pdf")
            page_count = pdf.page_count
            pdf.close()
            return page_count
        except Exception as e:
            raise PDFProcessingError(f"failed to get PDF page count: {str(e)}") from e

    @staticmethod
    def split_ocr_results(results: list) -> tuple[list, list]:
        """
        负责将 OCR 结果按照 'is_first' 标记进行分组切分。
        输入: 包含字典的列表 (需包含 page_num, ocr_content, is_first)
        输出: (page_segments, ocr_segments)
        """
        logger.info(f"split_ocr_results:{results}")
        # 1. 确保按页码排序
        results.sort(key=lambda x: x["page_num"])

        page_segments = []
        ocr_segments = []

        current_page_group = []
        current_ocr_group = []

        for item in results:
            if item['page_num'] == 1:
                item['is_first'] = True  # 强制第一页为新首页
            # 如果是新首页，且当前组不为空，则说明上一个文档结束了
            if item["is_first"] and current_page_group:
                page_segments.append(current_page_group)
                ocr_segments.append(current_ocr_group)
                current_page_group = []
                current_ocr_group = []

            current_page_group.append(item["page_num"])
            current_ocr_group.append(item["ocr_content"])

        # 将最后一组加入结果
        if current_page_group:
            page_segments.append(current_page_group)
            ocr_segments.append(current_ocr_group)

        return page_segments, ocr_segments
    @staticmethod
    def yield_pdf_pages(pdf_content: bytes):
        # try:
        with fitz.open(stream=pdf_content, filetype="pdf") as base_doc:
            total_pages = len(base_doc)

        for i in range(total_pages):
            # 每次只针对第 i 页进行操作，完全独立，互不干扰
            with fitz.open(stream=pdf_content, filetype="pdf") as temp_doc:
                temp_doc.select([i])  # 保留第 i 页
                yield temp_doc.tobytes(garbage=4, deflate=True)

    retry_strategy = retry(
        stop=stop_after_attempt(3),  # 最多重试 3 次
        wait=wait_exponential(multiplier=1, min=2, max=10),  # 指数退避：2s, 4s, 8s
        retry=retry_if_exception_type(Exception),  # 遇到任何 Exception 都重试
        reraise=True  # 最后一次失败后抛出异常
    )

    @staticmethod
    @retry_strategy
    async def _call_ocr_with_retry(azure_processor, page_bytes):
        return await azure_processor.azure_document_processor_page(1, page_bytes)
    @staticmethod
    @retry_strategy
    async def _call_gpt_with_retry(ocr_text):
        return await structured_page_llm.ainvoke(ocr_text)
    @staticmethod
    async def regroup_ocr_pdf(pdf_bytes: bytes, max_ocr_concurrency=2, max_gpt_concurrency=2) -> tuple[list,list]:
        async with AzureDocumentProcessor() as azure_processor:
            ocr_queue = asyncio.Queue(maxsize=10)
            gpt_queue = asyncio.Queue(maxsize=10)
            stop_event = asyncio.Event()
            results = []
            async def ocr_worker(worker_id):
                # logger.info(f"OCR Worker-{worker_id} 启动")
                # print(f"OCR Worker-{worker_id} 启动")
                while True:
                    if stop_event.is_set():
                        break
                    # page_info = await ocr_queue.get()
                    try:
                        page_info = await asyncio.wait_for(ocr_queue.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue  # 继续循环去检查 stop_event

                    if page_info is None:
                        # logger.info(f"OCR Worker-{worker_id} 收到退出信号")
                        # print(f"OCR Worker-{worker_id} 收到退出信号")
                        ocr_queue.task_done()  # 别忘了给 None 也 task_done
                        break

                    page_num, page_bytes = page_info
                    # logger.info(f"OCR Worker-{worker_id} 正在处理第 {page_num} 页")
                    # print(f"OCR Worker-{worker_id} 正在处理第 {page_num} 页")
                    try:
                        # content = await azure_processor.azure_document_processor_page(1, page_bytes) # 每次只传入1页，所以页码是1
                        content = await PDFProcessor._call_ocr_with_retry(azure_processor, page_bytes)
                        # logger.info(f"OCR Worker-{worker_id} 完成第 {page_num} 页")
                        # print(f"OCR Worker-{worker_id} 完成第 {page_num} 页")
                        if not stop_event.is_set():
                            await gpt_queue.put((page_num, content))
                    except Exception as e:
                        logger.error(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                        stop_event.set()  # 发生错误，通知所有工人停止
                        # raise Exception(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                        # print(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                    finally:
                        ocr_queue.task_done()
            # async def ocr_worker(worker_id):
            #     # logger.info(f"OCR Worker-{worker_id} 启动")
            #     # print(f"OCR Worker-{worker_id} 启动")
            #     while True:
            #         page_info = await ocr_queue.get()
            #         if page_info is None:
            #             # logger.info(f"OCR Worker-{worker_id} 收到退出信号")
            #             # print(f"OCR Worker-{worker_id} 收到退出信号")
            #             ocr_queue.task_done()  # 别忘了给 None 也 task_done
            #             break
            # 
            #         page_num, page_bytes = page_info
            #         # logger.info(f"OCR Worker-{worker_id} 正在处理第 {page_num} 页")
            #         # print(f"OCR Worker-{worker_id} 正在处理第 {page_num} 页")
            #         try:
            #             # content = await azure_processor.azure_document_processor_page(1, page_bytes) # 每次只传入1页，所以页码是1
            #             content = await PDFProcessor._call_ocr_with_retry(azure_processor, page_bytes)
            #             await gpt_queue.put((page_num, content))
            #             # logger.info(f"OCR Worker-{worker_id} 完成第 {page_num} 页")
            #             # print(f"OCR Worker-{worker_id} 完成第 {page_num} 页")
            #         except Exception as e:
            #             logger.error(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
            #             raise Exception(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
            #             # print(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
            #         finally:
            #             ocr_queue.task_done()
            async def gpt_worker(worker_id):
                # logger.info(f"GPT Worker-{worker_id} 启动")
                while True:
                    if stop_event.is_set():
                        break
                    try:
                        item = await asyncio.wait_for(gpt_queue.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue  # 继续循环去检查 stop_event
                        
                    # item = await gpt_queue.get()
                    if item is None:
                        # logger.info(f"GPT Worker-{worker_id} 收到退出信号")
                        # print(f"GPT Worker-{worker_id} 收到退出信号")
                        gpt_queue.task_done()  # 别忘了给 None 也 task_done
                        break

                    page_num, ocr_text = item
                    # logger.info(f"GPT Worker-{worker_id} 正在处理第 {page_num} 页")
                    # print(f"GPT Worker-{worker_id} 正在处理第 {page_num} 页")
                    try:
                        # page_result = await structured_page_llm.ainvoke(ocr_text)
                        page_result = await PDFProcessor._call_gpt_with_retry(ocr_text)
                        if not stop_event.is_set():
                            results.append({
                                "page_num": page_num,
                                "ocr_content": ocr_text,
                                "is_first": page_result.is_firstpage
                            })
                            # logger.info(f"GPT Worker-{worker_id} 完成第 {page_num} 页,is_firstpage: {page_result.is_firstpage}")
                            # print(f"GPT Worker-{worker_id} 完成第 {page_num} 页,is_firstpage: {page_result.is_firstpage}")
                    except Exception as e:
                        logger.error(f"GPT Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                        stop_event.set()  # 发生错误，通知所有工人停止
                        # print(f"GPT Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                    finally:
                        gpt_queue.task_done()

            # 3. 启动所有工人
            ocr_workers = [asyncio.create_task(ocr_worker(i)) for i in range(max_ocr_concurrency)]
            gpt_workers = [asyncio.create_task(gpt_worker(i)) for i in range(max_gpt_concurrency)]

            # 4. 塞入原材料
            for i, page_bytes in enumerate(PDFProcessor.yield_pdf_pages(pdf_bytes)):
                if stop_event.is_set():
                    break
                # logger.info(f"PDF页数: {i+1},正在放入 OCR 队列")
                # print(f"PDF页数: {i+1},正在放入 OCR 队列")
                await ocr_queue.put((i + 1, page_bytes))
            if not stop_event.is_set():
                # 5. 等待 OCR 结束并关闭 OCR 工人
                await ocr_queue.join()
                # logger.info("OCR Queue 已清空，发送退出信号")
                # print("OCR Queue 已清空，发送退出信号")
            for _ in range(max_ocr_concurrency):
                await ocr_queue.put(None)
            await asyncio.gather(*ocr_workers)
            
            if not stop_event.is_set():
                # 6. 等待 GPT 结束并关闭 GPT 工人
                await gpt_queue.join()
                # logger.info("GPT Queue 已清空，发送退出信号")
                # print("GPT Queue 已清空，发送退出信号")
            for _ in range(max_gpt_concurrency):
                await gpt_queue.put(None)
            await asyncio.gather(*gpt_workers)
        if stop_event.is_set():
            raise Exception("OCR+GPT pipeline stopped due to errors.")
        page_segments, ocr_segments = PDFProcessor.split_ocr_results(results)
        return page_segments, ocr_segments


    # @staticmethod
    # async def regroup_ocr_pdf(pdf_bytes: bytes) -> tuple[list,list]:
    #     try:
    #         page_nums = PDFProcessor.get_pdf_page_count(pdf_bytes)
    #         ocr_content_all = []  # 用于存储每页文件的ocr内容,按照文件内容分块后的结果[['ocr_page1','ocr_page2'],['ocr_page3','ocr_page4','ocr_page5']]
    #         page_list = []  # 用于存储每页文件的页码,分块后的结果[[1,2],[3,4,5]]
    #         # document_intelligence_client = get_document_intelligence_client()
    #         async with AzureDocumentProcessor() as azure_processor:
    #             for page_num in range(1,page_nums+1):
    #                 # print("page_num:{}".format(page_num))
    #                 logger.debug("page_num:{}".format(page_num))
    #                 # if ocr_method == OCRMethod.OCR: # 后续加入ExtractMethod.AI_OCR的方式
    #                 ocr_text = await azure_processor.azure_document_processor_page(page_num, pdf_bytes)
    #
    #                 # -----------------------识别页码,是否首页---------------------------
    #                 pagenumber = None
    #                 # question = ocr_result.content
    #                 if page_num == 1:  # 如果是自然文件的首页那肯定是第一页
    #                     is_firstpage = True
    #                     logger.debug("is_firstpage: {}".format(is_firstpage))
    #                 else:
    #                     # with get_openai_callback() as cb:
    #                     page_result = await structured_page_llm.ainvoke(ocr_text)
    #                     pagenumber = page_result.pagenumber
    #                     is_firstpage = page_result.is_firstpage
    #                     # print("pagenumber: {}".format(pagenumber))
    #                     # print("is_firstpage: {}".format(is_firstpage))
    #                     logger.debug("pagenumber: {}".format(pagenumber))
    #                     logger.debug("is_firstpage: {}".format(is_firstpage))
    #                     # print(f"Total Tokens: {cb.total_tokens}")
    #                     # print(f"Prompt Tokens: {cb.prompt_tokens}")
    #                     # print(f"Completion Tokens: {cb.completion_tokens}")
    #                     # print(f"Total Cost (USD): ${cb.total_cost}")
    #
    #                 # -----------------------根据是否是首页进行分块---------------------------
    #                 if is_firstpage:  # 如果是首页，把页码i添加到page_list里面的新list块，同时把ocr内容添加到ocr_content_all的新list块
    #                     print('is first page, create a new chunk')
    #                     page_list.append([page_num])
    #                     ocr_content_all.append([ocr_text])
    #                     # file_list_truncate.append([file_path])
    #                 else:  # 不是首页，继续添加页码到当前页码块
    #                     print('not first page, add to an existing chunk')
    #                     if len(page_list) > 0:
    #                         page_list[-1].append(page_num)
    #                         ocr_content_all[-1].append(ocr_text)
    #                 await asyncio.sleep(0.1)
    #         return page_list, ocr_content_all
    #
    #     except Exception as e:
    #         raise PDFProcessingError(f"failed to regroup PDF in ocr process: {str(e)}") from e

    @staticmethod
    async def ocr_pdf(pdf_bytes: bytes, max_ocr_concurrency=2) -> tuple[list,list]:
        async with AzureDocumentProcessor() as azure_processor:
            ocr_queue = asyncio.Queue(maxsize=10)
            stop_event = asyncio.Event()
            results = []

            async def ocr_worker(worker_id):
                # logger.info(f"OCR Worker-{worker_id} 启动")
                # print(f"OCR Worker-{worker_id} 启动")
                while True:
                    if stop_event.is_set():
                        break
                    # page_info = await ocr_queue.get()
                    try:
                        page_info = await asyncio.wait_for(ocr_queue.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue  # 继续循环去检查 stop_event

                    if page_info is None:
                        # logger.info(f"OCR Worker-{worker_id} 收到退出信号")
                        # print(f"OCR Worker-{worker_id} 收到退出信号")
                        ocr_queue.task_done()  # 别忘了给 None 也 task_done
                        break

                    page_num, page_bytes = page_info
                    # logger.info(f"OCR Worker-{worker_id} 正在处理第 {page_num} 页")
                    # print(f"OCR Worker-{worker_id} 正在处理第 {page_num} 页")
                    try:
                        # content = await azure_processor.azure_document_processor_page(1, page_bytes) # 每次只传入1页，所以页码是1
                        content = await PDFProcessor._call_ocr_with_retry(azure_processor, page_bytes)
                        # logger.info(f"OCR Worker-{worker_id} 完成第 {page_num} 页")
                        # print(f"OCR Worker-{worker_id} 完成第 {page_num} 页")
                        if not stop_event.is_set():
                            results.append({
                                "page_num": page_num,
                                "ocr_content": content,
                                "is_first": False
                            })
                    except Exception as e:
                        logger.error(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                        stop_event.set()  # 发生错误，通知所有工人停止
                        # raise Exception(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                        # print(f"OCR Worker-{worker_id} 处理第 {page_num} 失败: {e}")
                    finally:
                        ocr_queue.task_done()

            ocr_workers = [asyncio.create_task(ocr_worker(i)) for i in range(max_ocr_concurrency)]
            for i, page_bytes in enumerate(PDFProcessor.yield_pdf_pages(pdf_bytes)):
                # logger.info(f"PDF页数: {i+1},正在放入 OCR 队列")
                # print(f"PDF页数: {i+1},正在放入 OCR 队列")
                if stop_event.is_set():
                    break
                await ocr_queue.put((i + 1, page_bytes))

            if not stop_event.is_set():
                # 5. 等待 OCR 结束并关闭 OCR 工人
                await ocr_queue.join()
                # logger.info("OCR Queue 已清空，发送退出信号")
                # print("OCR Queue 已清空，发送退出信号")

            for _ in range(max_ocr_concurrency):
                await ocr_queue.put(None)
            await asyncio.gather(*ocr_workers)

        if stop_event.is_set():
            raise Exception("OCR pipeline stopped due to errors.")

        page_segments, ocr_segments = PDFProcessor.split_ocr_results(results)
        return page_segments, ocr_segments

    # @staticmethod
    # async def ocr_pdf(pdf_bytes: bytes) -> tuple[list,list]:
    #     try:
    #         page_nums = PDFProcessor.get_pdf_page_count(pdf_bytes)
    #         ocr_content_all = [[]]  # 用于存储每页文件的ocr内容[['ocr_page1','ocr_page2','ocr_page3','ocr_page4','ocr_page5']]
    #         page_list = [[]]  # 用于存储每个文件的页码,分块后的结果[[1,2,3,4,5]]
    #         # document_intelligence_client = get_document_intelligence_client()
    #         async with AzureDocumentProcessor() as azure_processor:
    #             for page_num in range(1,page_nums+1):
    #                 # print("page_num:{}".format(page_num))
    #                 logger.debug("page_num:{}".format(page_num))
    #                 # if ocr_method == OCRMethod.OCR: # 后续加入ExtractMethod.AI_OCR的方式
    #                 ocr_text = await azure_processor.azure_document_processor_page(page_num, pdf_bytes)
    #
    #                 page_list[-1].append(page_num)
    #                 ocr_content_all[-1].append(ocr_text)
    #                 await asyncio.sleep(0.1)
    #         return page_list, ocr_content_all
    #
    #     except Exception as e:
    #         raise PDFProcessingError(f"failed of pdf ocr: {str(e)}") from e