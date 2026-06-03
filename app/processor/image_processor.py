import fitz  # PyMuPDF
from fastapi import HTTPException
from typing import List
import base64
from io import BytesIO
import numpy as np
from PIL import Image
from .pdf_processor import PDFProcessor
from core.logging import logger


def open_pdf(pdf_file: bytes):
    try:
        pdf = fitz.open(stream=pdf_file, filetype="pdf")
        return pdf
    except Exception as e:
        raise ValueError(f"Failed to open PDF file: {str(e)}") from e
def convert_page_to_image(
        page: fitz.Page, page_zoom: float = 2
) -> Image.Image:
    # try:
    page_rect = page.rect
    origin_width, origin_height = page_rect.width, page_rect.height
    # logger.debug(f"{origin_width=}, {origin_height=}")

    matrix = fitz.Matrix(page_zoom, page_zoom)
    pixmap = page.get_pixmap(matrix=matrix)
    mode = "RGB" if pixmap.alpha == 0 else "RGBA"
    image = Image.frombytes(mode, [pixmap.width, pixmap.height], pixmap.samples)
    # logger.debug(f"converted page to {mode} image: {pixmap.width}x{pixmap.height}")
    return image
def get_image_uri(image: Image.Image, image_format: str = "png") -> str:
    """Converts a PIL Image to a data URI."""
    buffer = BytesIO()
    image.save(buffer, format=image_format)
    base64_encoded_image = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/{image_format};base64,{base64_encoded_image}"


def uri_process_from_bytes(pdf_bytes: bytes) -> List[str]:
    """处理目录下的所有文件，但不进入子目录。"""
    # ori_file_list = []  # 存放原始文件的顺序['/scan.pdf','/skfjgk.pdf']
    # for filename in os.listdir(root_dir):  # 这里要确保文件夹里的子文件都是单页pdf文件
    #     file_path = os.path.join(root_dir, filename)
    #     if os.path.isfile(file_path):  # 确保是文件而不是子目录
    #         ori_file_list.append(file_path)

    # ori_uri_content_all = []  # 以原始文件为最大的list单位，用于存储每个文件的uri内容,按照原始文件页码排列[['uri_page1','uri_page2'],['uri_page1','uri_page2','uripage3']]
    # 
    # for file_path in ori_file_list:  # 遍历原始文件
    #     print(file_path)
    #     uri_content_all = []  # 用于存储每个文件的uri内容,按照原始文件页码排列['uri_page1','uri_page2','uripage3']
    #     with open(file_path, "rb") as f:
    # pdf_bytes = f.read()
    pdf = open_pdf(pdf_bytes)
    pages = [pdf.load_page(i) for i in range(pdf.page_count)]
    page_snapshots = [convert_page_to_image(page=page) for page in pages]
    image_uris = [get_image_uri(image=img) for img in page_snapshots]  # 此pdf里的所有页面的uri code
    # ori_uri_content_all.append(image_uris)
    pdf.close()

    return image_uris 


