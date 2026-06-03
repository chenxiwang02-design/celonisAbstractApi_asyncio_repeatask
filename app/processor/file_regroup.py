# 遍历文件名 ocr。Openai gpt4omini进行页面分割
# from natsort import natsorted
import fitz
import os
from azure_document_processor import azure_document_processor
from app.graph.openai import llm
from app.graph.structured_prompt import ResponseFormatter_page

def get_file_path(root_dir)->list(str):
    """获取目录下的所有文件路径，不进入子目录。"""
    ori_file_list = []  # 存放原始文件的顺序['/scan.pdf','/skfjgk.pdf']
    for filename in os.listdir(root_dir):  # 文件可以是单页或多页
        file_path = os.path.join(root_dir, filename)
        if os.path.isfile(file_path):  # 确保是文件而不是子目录
            ori_file_list.append(file_path)
    # ori_file_list = natsorted(ori_file_list)  # 按自然顺序排序
    return ori_file_list

def first_page_recognizer(ocr_content:str) -> bool:
    """识别是否是首页"""
    structured_page_llm = llm.with_structured_output(ResponseFormatter_page, include_raw=False)
    page_result = structured_page_llm.invoke(ocr_content)
    pagenumber = page_result.pagenumber
    is_firstpage = page_result.is_firstpage
    print("pagenumber: {}".format(pagenumber))
    print("is_firstpage: {}".format(is_firstpage))
    return is_firstpage

def get_page_numbers(file_path:str) -> int:
    """获取pdf文件总页数"""
    pdf_document = fitz.open(file_path)
    page_nums = pdf_document.page_count
    print(page_nums)
    pdf_document.close()
    return page_nums
def ocr_process_files_in_directory(root_dir):
    """处理目录下的所有文件，但不进入子目录。"""
    ori_file_list = get_file_path(root_dir)

    ori_ocr_content_all = []  # 以原始文件为最大的list单位，用于存储每个文件的ocr内容,按照文件内容分块后的结果[ [['ocr_page1','ocr_page2'],['ocr_page3','ocr_page4','ocr_page5']],   [['ocr_page1','ocr_page2']] ]
    ori_page_list = []  # 以原始文件为最大的list单位，用于存储每个文件的页码,分块后的结果[ [[1,2],[3,4,5]],   [[1,2]] ]

    for file_path in ori_file_list:  # 遍历原始文件路径
        print(file_path)
        # file_list = [] # 存放遍历文件的顺序['page1.pdf','page2.pdf','page3.pdf']
        ocr_content_all = []  # 用于存储每个文件的ocr内容,按照文件内容分块后的结果[['ocr_page1','ocr_page2'],['ocr_page3','ocr_page4','ocr_page5']]
        page_list = []  # 用于存储每个文件的页码,分块后的结果[[1,2],[3,4,5]]
        # file_list_truncate = [] # 存放遍历文件的顺序，分块后的结果[['/page1.pdf','/page2.pdf'],['/page3.pdf','/page4.pdf','/page5.pdf']]

        page_nums = get_page_numbers(file_path) # 获取pdf文件总页数

        with open(file_path, "rb") as f:
            f_content = f.read()
            for page_num in range(1, page_nums + 1):  # 遍历原文件的每一页
                print("page_num:{}".format(page_num))

                # -----------------------ocr识别---------------------------
                ocr_content = azure_document_processor(page_num, f_content)

                # -----------------------识别页码,是否首页---------------------------
                is_firstpage = first_page_recognizer(ocr_content)

                # -----------------------根据是否是首页进行分块---------------------------
                if is_firstpage:  # 如果是首页，把页码i添加到page_list里面的新list块，同时把ocr内容添加到ocr_content_all的新list块
                    print('is first page, create a new chunk')
                    page_list.append([page_num])
                    ocr_content_all.append([ocr_content])
                    # file_list_truncate.append([file_path])
                else:  # 不是首页，继续添加页码到当前页码块
                    print('not first page, add to an existing chunk')
                    if len(page_list) > 0:
                        page_list[-1].append(page_num)
                        ocr_content_all[-1].append(ocr_content)
                        # file_list_truncate[-1].append(file_path)
        # pdf_document.close()
        ori_ocr_content_all.append(ocr_content_all)
        ori_page_list.append(page_list)

    return ori_ocr_content_all, ori_page_list, ori_file_list