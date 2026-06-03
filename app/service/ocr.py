import json
import uuid

from core.schema import ExtractRequest, OCRRequest
from typing import Any, Dict, List, Optional,Tuple
# from graph.prompt import SCAN_TEXT
# from repository.template_config import TemplateConfig
# from repository.template_content import ConfigContent
# from repository.template_content_training import ConfigTrainingContent
# from sqlalchemy.ext.asyncio import AsyncSession

from .ocr_engine.extractors import extract_abstract
from .ocr_engine.ocr import perform_ocr_file

async def process_ocr(session, request: OCRRequest) -> list[list[str]]:


    return await perform_ocr_file(
        pdf_bytes=request.pdf_bytes,
        regroup=request.regroup,
    )
async def process_abstract_extraction(session, request: ExtractRequest) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:


    return await extract_abstract(
        # session=session,
        ocr_contents=request.ocr_content,
        pagenumber_chunk = request.pagenumber_chunk,
        pdf_bytes=request.pdf_bytes,
        extract_method=request.extract_method,
        area=request.area,
        business_type=request.business_type,
    )
