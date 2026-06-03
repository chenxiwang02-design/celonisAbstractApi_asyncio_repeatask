import asyncio
import logging
from asyncio import Semaphore

import fitz
from core.config import settings
# from core.errors import InvalidConfigContentError
# from core.logging import logger
from core.schema import (
    Area
)
from processor.pdf_processor import PDFProcessor 



async def perform_ocr_file(
        # session: AsyncSession,
        pdf_bytes: bytes,
        regroup: bool = settings.DEFAULT_REGROUP,  # True

) -> tuple[list[int],list[str]]:
    # if extract_method == ExtractMethod.OCR:
    #     ocr_result = azure_document_processor_page

    if regroup:
        page_group,ocr_group = await PDFProcessor.regroup_ocr_pdf(pdf_bytes)
    else:
        page_group,ocr_group = await PDFProcessor.ocr_pdf(pdf_bytes)
    return page_group,ocr_group

