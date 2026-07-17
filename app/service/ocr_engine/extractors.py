import asyncio
import logging
from asyncio import Semaphore
import pandas as pd

import fitz
from core.config import settings
from core.schema import Area,ExtractMethod,BusinessType
from core.logging import logger

from typing import Any,Tuple,List,Dict
from collections import defaultdict
from graph.llm.structured_llm import (get_structured_abstract_CN_llm,get_structured_abstract_AP_llm,structured_supplier_llm,structured_carrier_llm,
                                      structured_supplier_shortname_llm,get_structured_consignee_llm,get_structured_document_type_CN_llm,get_structured_document_type_AP_llm,
                                      structured_country_form_llm,get_structured_abstract_co_CN_llm,structured_abstract_AN_AP_llm,structured_abstract_FI_AP_llm,
                                      get_structured_abstract_co_AP_llm,structured_supplier_shortname_AP_llm)

from processor.image_processor import uri_process_from_bytes
from api.tools import reshape_list,dataframe_to_string_list
from graph.prompt.prompt_ai_enhanced import create_dynamic_prompt
from graph.prompt.get_prompt import post_json_data,get_consignee_info_new
from api.tools import generate_unique_id

async def extract_carrier(ocr_content: list[str]) -> str:
    input = "Answer the following question." + "Please identify the carrier's name from the following text. If you cannot find the carrier's name, please respond with 'Unknown'.\\n\\n" + str(
        ocr_content)
    result = await structured_carrier_llm.ainvoke(input)
    carrier = result.carrier
    if carrier != "Unknown":
        return carrier
    return "Unknown"
async def extract_carrier_shortname(carrier: str) -> str: # 是否需要修改inter
    shortname_json = await post_json_data(settings.Carrier_URL, {})
    if shortname_json:
        shortname_list = ','.join(shortname_json['data'])
    else:
        shortname_list = "Dachser,DHL"
        logger.info('Failed to get carrier shortname list from api, use default shortname list')
    input = f"The short name list are {shortname_list}.From the provided list, identify the short name that appears within the full name {carrier}."

    result = await structured_carrier_shortname_llm.ainvoke(input)
    carrier_shortname = result.carrier_shortname

    return carrier_shortname


async def extract_supplier_name(ocr_contents: list[list[str]]) -> str:
    supplier = ""
    for ocr_content in ocr_contents:
        input = "Answer the following question." + "Please identify the shipper's name from the following text. If you cannot find the shipper's name, please respond with 'Unknown'.If it is Schaeffler Vehicle Lifetime Solutions,give Schaeffler Vehicle Lifetime Solutions\\n\\n" + str(
            ocr_content)
        result = await structured_supplier_llm.ainvoke(input)
        supplier = result.supplier
        if supplier != "Unknown":
            return supplier
    return "Unknown"
async def extract_supplier_name_ap(ocr_contents: list[list[str]]) -> str:
    supplier = ""
    for ocr_content in ocr_contents:
        input = "Answer the following question." + "Please identify the shipper's name from the following text. If you cannot find the shipper's name, please respond with 'Unknown'." + str(
            ocr_content)
        result = await structured_supplier_llm.ainvoke(input)
        supplier = result.supplier
        if supplier != "Unknown":
            return supplier
    return "Unknown"
async def extract_supplier_shortname(supplier: str) -> str:
    
    shortname_json = await post_json_data(settings.Supplier_URL, {},settings.inter_CN)
    if shortname_json:
        shortname_list = ','.join(shortname_json['data'])
    else:
        shortname_list = "Tyrolit,Alois Berger,Rubix,Veith,Simon,HARSHA"
        logger.info('Failed to get shortname list from api, use default shortname list')
    # input = "Answer the following question. " + f"The short name list are Tyrolit,Alois Berger,Rubix,Veith,Simon,HARSHA,Schaeffler Vehicle Lifetime Solutions. Can you found one of the short name in the given full name {supplier}?"
    # input = "Answer the following question. " + f"The short name list are {shortname_list},Schaeffler Vehicle Lifetime Solutions. Give one of the short name in the list that occurs in the given full name {supplier}.Short name words must fully exist in the full name; no fuzzy matching."
    input = f"The short name list are {shortname_list},Schaeffler Vehicle Lifetime Solutions.From the provided list, identify the short name that appears within the full name {supplier}."

    result = await structured_supplier_shortname_llm.ainvoke(input)
    supplier_shortname = result.supplier_shortname

    return supplier_shortname


async def extract_supplier_shortname_ap(supplier: str) -> str:
    shortname_json = await post_json_data(settings.Supplier_URL_AP, {},inter=settings.inter_AP)
    if shortname_json:
        shortname_list = ','.join(shortname_json['data'])
    else:
        shortname_list = "Tyrolit,Alois Berger,Rubix,Veith,Simon,HARSHA"
        logger.info('Failed to get shortname list from api, use default shortname list')
    # input = "Answer the following question. " + f"The short name list are Tyrolit,Alois Berger,Rubix,Veith,Simon,HARSHA,Schaeffler Vehicle Lifetime Solutions. Can you found one of the short name in the given full name {supplier}?"
    # input = "Answer the following question. " + f"The short name list are {shortname_list},Schaeffler Vehicle Lifetime Solutions. Give one of the short name in the list that occurs in the given full name {supplier}.Short name words must fully exist in the full name; no fuzzy matching."
    input = f"The short name list are {shortname_list}.From the provided list, identify the short name that appears within the full name {supplier}."

    result = await structured_supplier_shortname_AP_llm.ainvoke(input)
    supplier_shortname = result.supplier_shortname

    return supplier_shortname

async def extract_country_form(ocr_content: list[str]) -> str:
        
    input = "Answer the following question. " + f"From the following text, identify the country and form in Certificate of Origin.These information are always on the first page in the beginning.\\n\\n" + str(
            ocr_content[0])
    result = await structured_country_form_llm.ainvoke(input)
    country = result.country
    form = result.form
    return country,form

async def extract_consignee_id(consignee_name: str,consignee_address: str, consignee_info_new:pd.DataFrame) -> str:
    if len(consignee_info_new) == 0:
        return "Unable to get consignee ID because consignee info from database is empty"
    else:
        consignee_list = dataframe_to_string_list(consignee_info_new)
        structured_consignee_llm = get_structured_consignee_llm(consignee_name,
                                                            consignee_address)
        consignee_id = await structured_consignee_llm.ainvoke(', '.join(consignee_list))
        return consignee_id.id
async def extract_abstract(
    # session: AsyncSession,
    area: Area,
    ocr_contents: list[list[str]],
    pagenumber_chunk: list[list[int]],
    pdf_bytes: bytes,
    extract_method: ExtractMethod = ExtractMethod.OCR,
    business_type: BusinessType = BusinessType.SHIP,
) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:

    # ocr_dict = defaultdict(list)
    abstract_dict = defaultdict(dict)
    type_list = []



    if area == Area.AP:
        # 1. 在这里定义缓存变量
        _structured_cache_ap = None

        # 2. 定义内部获取供应商函数
        async def get_structured_abstract_AP_llm_cache(url_AP: str):

            nonlocal _structured_cache_ap
            if _structured_cache_ap is None:
                # 只有第一次调用时会执行这里的网络请求
                supplier = await extract_supplier_name(ocr_contents)  # 遍历ocr_contents中的文件识别供应商名字，直到成功识别到为止
                supplier_shortname = await extract_supplier_shortname_ap(supplier)
                structured_inv_abstract_AP_llm, structured_pk_abstract_AP_llm, \
                    structured_bl_abstract_AP_llm, structured_mbl_abstract_AP_llm, supplier_version, invExtractionLevel, plExtractionLevel = await get_structured_abstract_AP_llm(
                    url_AP, supplier_shortname)
                _structured_cache_ap = (structured_inv_abstract_AP_llm, structured_pk_abstract_AP_llm,
                                        structured_bl_abstract_AP_llm, structured_mbl_abstract_AP_llm, supplier_version,
                                        invExtractionLevel, plExtractionLevel, supplier_shortname)
            return _structured_cache_ap

        consignee_info_new = await get_consignee_info_new(settings.PROMPT_URL_AP,inter=settings.inter_AP)
        structured_abstract_AP_llm = get_structured_document_type_AP_llm()  # 先进行文件分类的llm，后续根据分类结果调用不同的抽取llm

        if extract_method == ExtractMethod.OCR:
            for ocr_content, pagenumber in zip(ocr_contents, pagenumber_chunk):
                input = "Answer the following question. " + str(
                    "\n".join(ocr_content))

                if business_type in (BusinessType.SHIP):
                    abstract = await structured_abstract_AP_llm.ainvoke(input)
                    docu_type = abstract['docu_type']
                    unique_number = abstract['unique_number']
                    file_name = docu_type + '_' + unique_number # 想一下文件名字怎么写，必须要有unique_number，如果没有的话，就会因为重名而被覆盖
                else:
                    docu_type = business_type
                    unique_number = generate_unique_id()



                if docu_type in ('Commercial Invoice', BusinessType.INV):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    structured_inv_abstract_AP_llm,_,_,_,supplier_version,invExtractionLevel,plExtractionLevel,supplier_shortname = _structured_cache_ap
                    abstract_invoice = await structured_inv_abstract_AP_llm.ainvoke(input)
                    abstract_invoice['supplier_version'] = supplier_version
                    abstract_invoice['invExtractionLevel'] = invExtractionLevel
                    abstract_invoice['plExtractionLevel'] = plExtractionLevel
                    abstract_invoice['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_invoice['consignee_name'],
                                                              abstract_invoice['consignee_address'], consignee_info_new)
                    abstract_invoice['consignee_id'] = consignee_id
                    abstract_invoice['page'] = pagenumber[0]
                    file_name = 'Commercial Invoice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_invoice]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('I')
                elif docu_type in ('packing list', BusinessType.PL):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    _, structured_pk_abstract_AP_llm, _, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    abstract_pk = await structured_pk_abstract_AP_llm.ainvoke(input)
                    abstract_pk['supplier_version'] = supplier_version
                    abstract_pk['invExtractionLevel'] = invExtractionLevel
                    abstract_pk['plExtractionLevel'] = plExtractionLevel
                    abstract_pk['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_pk['consignee_name'],
                                                              abstract_pk['consignee_address'], consignee_info_new)
                    abstract_pk['consignee_id'] = consignee_id
                    abstract_pk['page'] = pagenumber[0]
                    file_name = 'packing list' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_pk]  # 将文件名和分块后的abstract内容放入字典

                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('D')
                elif docu_type in ('bill of lading', BusinessType.BL):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    _, _, structured_bl_abstract_AP_llm, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    abstract_bl = await structured_bl_abstract_AP_llm.ainvoke(input)
                    abstract_bl['supplier_version'] = supplier_version
                    abstract_bl['invExtractionLevel'] = invExtractionLevel
                    abstract_bl['plExtractionLevel'] = plExtractionLevel
                    consignee_id = await extract_consignee_id(abstract_bl['consignee_name'],abstract_bl['consignee_address'], consignee_info_new)
                    # consignee_id = find_similar_consignee_id(abstract_bl[0]['consignee_name'],consignee_info_new, n_results=1)
                    abstract_bl['consignee_id'] = consignee_id
                    abstract_bl['supplier_shortname'] = supplier_shortname
                    abstract_bl['page'] = pagenumber[0]
                    file_name = 'bill of lading' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_bl]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('B')
                elif docu_type in ('MBL', BusinessType.MBL):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    _, _, _, structured_mbl_abstract_AP_llm, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    abstract_mbl = await structured_mbl_abstract_AP_llm.ainvoke(input)
                    abstract_mbl['supplier_version'] = supplier_version
                    abstract_mbl['invExtractionLevel'] = invExtractionLevel
                    abstract_mbl['plExtractionLevel'] = plExtractionLevel
                    abstract_mbl['page'] = pagenumber[0]
                    file_name = 'MBL' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_mbl]
                    type_list.append('M')
                elif docu_type in ('Certificate of origin', BusinessType.CO):
                    country_form = await extract_country_form(ocr_content) # 在extractor函数里写一个函数抽取文件里的country form
                    structured_abstract_co_AP_llm, prompt_version = await get_structured_abstract_co_AP_llm(settings.PROMPT_CO_URL_AP, country_form) # 修改为新的接口,且这里不需要cache，因为每次都要重新调取prompt版本，这个函数输出countryform，和对应的prompt和version
                    abstract_CO = await structured_abstract_co_AP_llm.ainvoke(input)
                    abstract_CO['prompt_version'] = prompt_version
                    abstract_CO['country_form'] = country_form
                    consignee_id = await extract_consignee_id(abstract_CO['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_CO['consignee_id'] = consignee_id
                    abstract_CO['page'] = pagenumber[0]
                    file_name = 'Certificate of origin' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_CO]
                    type_list.append('C')
                elif docu_type in ('Arrival Notice', BusinessType.AN):
                    abstract_AN = await structured_abstract_AN_AP_llm.ainvoke(input)
                    consignee_id = await extract_consignee_id(abstract_AN['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_AN['consignee_id'] = consignee_id
                    abstract_AN['page'] = pagenumber[0]
                    file_name = 'Arrival Notice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_AN]
                    type_list.append('A')

                elif docu_type in ('Freight Invoice', BusinessType.FI):
                    abstract_FI = await structured_abstract_FI_AP_llm.ainvoke(input)
                    consignee_id = await extract_consignee_id(abstract_FI['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_FI['consignee_id'] = consignee_id
                    abstract_FI['page'] = pagenumber[0]
                    file_name = 'Freight Invoice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_FI]
                    type_list.append('F')
                elif docu_type == 'Others':
                    abstract_dict[file_name]['abstract'] = []  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('O')
            #
            # for ocr_content in ocr_contents:
            #     input = "Answer the following question. " + "Make sure to return a JSON blob with keys 'docu_type','unique_number','abstract_invoice','abstract_pk','abstract_bl','abstract_AN','abstract_FI','abstract_CO'.\\n\\n" + str(
            #         "\n".join(ocr_content))
            #     abstract = await structured_abstract_AP_llm.ainvoke(input)
            #     docu_type = abstract['docu_type']
            #     unique_number = abstract['unique_number']
            #     abstract_invoice = abstract['abstract_invoice']
            #     abstract_pk = abstract['abstract_pk']
            #     abstract_bl = abstract['abstract_bl']
            #     abstract_AN = abstract['abstract_AN']
            #     abstract_FI = abstract['abstract_FI']
            #     abstract_CO = abstract['abstract_CO']
            #
            #     file_name = docu_type + '_' + unique_number
            #     # ocr_dict[file_name] = ocr_content_truncate  # 将文件名和分块后的ocr内容放入字典
            #     if docu_type == 'Commercial Invoice':
            #         abstract_dict[file_name]['abstract'] = abstract_invoice  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('I')
            #     elif docu_type == 'packing list':
            #         abstract_dict[file_name]['abstract'] = abstract_pk  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('D')
            #     elif docu_type == 'bill of lading':
            #         abstract_dict[file_name]['abstract'] = abstract_bl  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('B')
            #     elif docu_type == 'Arrival Notice':
            #         abstract_dict[file_name]['abstract'] = abstract_AN  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('A')
            #     elif docu_type == 'Freight Invoice':
            #         abstract_dict[file_name]['abstract'] = abstract_FI  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('F')
            #     elif docu_type == 'Certification of Origin':
            #         abstract_dict[file_name]['abstract'] = abstract_CO  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('C')
            #     elif docu_type == 'Others':
            #         abstract_dict[file_name]['abstract'] = []  # 将文件名和分块后的abstract内容放入字典
            #         # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
            #         # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
            #         type_list.append('O')

        else: #extract_method == ExtractMethod.AI_OCR

            # 构建图片code用于llm
            image_uris = uri_process_from_bytes(pdf_bytes)
            image_uris_reshape = reshape_list(image_uris, pagenumber_chunk)
            for ocr_content, image_uri, pagenumber in zip(ocr_contents, image_uris_reshape, pagenumber_chunk):
                input = "Answer the following question. " + str(
                    "\n".join(ocr_content))

                if business_type in (BusinessType.SHIP):
                    abstract = await structured_abstract_AP_llm.ainvoke(input)
                    docu_type = abstract['docu_type']
                    unique_number = abstract['unique_number']
                    file_name = docu_type + '_' + unique_number
                else:
                    docu_type = business_type
                    unique_number = generate_unique_id()

                prompt = create_dynamic_prompt(image_uri)

                input_data = {}
                input_data["ocr_text"] = str("\n".join(ocr_content))

                if docu_type in ('Commercial Invoice', BusinessType.INV):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    structured_inv_abstract_AP_llm, _, _, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    chain = prompt | structured_inv_abstract_AP_llm
                    abstract_invoice = await chain.ainvoke(
                        input_data
                    )
                    abstract_invoice['supplier_version'] = supplier_version
                    abstract_invoice['invExtractionLevel'] = invExtractionLevel
                    abstract_invoice['plExtractionLevel'] = plExtractionLevel
                    abstract_invoice['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_invoice['consignee_name'],
                                                              abstract_invoice['consignee_address'],
                                                              consignee_info_new)
                    abstract_invoice['consignee_id'] = consignee_id
                    abstract_invoice['page'] = pagenumber[0]
                    file_name = 'Commercial Invoice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_invoice]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('I')
                elif docu_type in ('packing list', BusinessType.PL):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    _, structured_pk_abstract_AP_llm, _, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    chain = prompt | structured_pk_abstract_AP_llm
                    abstract_pk = await chain.ainvoke(
                        input_data
                    )
                    abstract_pk['supplier_version'] = supplier_version
                    abstract_pk['invExtractionLevel'] = invExtractionLevel
                    abstract_pk['plExtractionLevel'] = plExtractionLevel
                    abstract_pk['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_pk['consignee_name'],
                                                              abstract_pk['consignee_address'], consignee_info_new)
                    abstract_pk['consignee_id'] = consignee_id
                    abstract_pk['page'] = pagenumber[0]
                    file_name = 'packing list' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_pk]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('D')
                elif docu_type in ('bill of lading', BusinessType.BL):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    _, _, structured_bl_abstract_AP_llm, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    chain = prompt | structured_bl_abstract_AP_llm
                    abstract_bl = await chain.ainvoke(
                        input_data
                    )
                    abstract_bl['supplier_version'] = supplier_version
                    abstract_bl['invExtractionLevel'] = invExtractionLevel
                    abstract_bl['plExtractionLevel'] = plExtractionLevel
                    consignee_id = await extract_consignee_id(abstract_bl['consignee_name'],
                                                              abstract_bl['consignee_address'], consignee_info_new)
                    # consignee_id = find_similar_consignee_id(abstract_bl[0]['consignee_name'],consignee_info_new, n_results=1)
                    abstract_bl['consignee_id'] = consignee_id
                    abstract_bl['supplier_shortname'] = supplier_shortname
                    abstract_bl['page'] = pagenumber[0]
                    file_name = 'bill of lading' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_bl]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('B')
                elif docu_type in ('MBL', BusinessType.MBL):
                    _structured_cache_ap = await get_structured_abstract_AP_llm_cache(settings.PROMPT_URL_AP)
                    _, _, _, structured_mbl_abstract_AP_llm, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_ap
                    chain = prompt | structured_mbl_abstract_AP_llm
                    abstract_mbl = await chain.ainvoke(
                        input_data
                    )
                    abstract_mbl['supplier_version'] = supplier_version
                    abstract_mbl['invExtractionLevel'] = invExtractionLevel
                    abstract_mbl['plExtractionLevel'] = plExtractionLevel
                    abstract_mbl['page'] = pagenumber[0]
                    file_name = 'MBL' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_mbl]
                    type_list.append('M')
                elif docu_type in ('Certificate of origin', BusinessType.CO):
                    country_form = await extract_country_form(ocr_content)  # 在extractor函数里写一个函数抽取文件里的country form
                    structured_abstract_co_AP_llm, prompt_version = await get_structured_abstract_co_AP_llm(
                        settings.PROMPT_CO_URL_AP,
                        country_form)  # 修改为新的接口,且这里不需要cache，因为每次都要重新调取prompt版本，这个函数输出countryform对应的prompt和version
                    chain = prompt | structured_abstract_co_AP_llm
                    abstract_CO = await chain.ainvoke(
                        input_data
                    )
                    abstract_CO['prompt_version'] = prompt_version
                    abstract_CO['country_form'] = country_form
                    consignee_id = await extract_consignee_id(abstract_CO['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_CO['consignee_id'] = consignee_id
                    abstract_CO['page'] = pagenumber[0]
                    file_name = 'Certificate of origin' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_CO]
                    type_list.append('C')
                elif docu_type in ('Arrival Notice', BusinessType.AN):
                    chain = prompt | structured_abstract_AN_AP_llm
                    abstract_AN = await chain.ainvoke(
                        input_data
                    )

                    consignee_id = await extract_consignee_id(abstract_AN['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_AN['consignee_id'] = consignee_id
                    abstract_AN['page'] = pagenumber[0]
                    file_name = 'Arrival Notice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_AN]
                    type_list.append('A')

                elif docu_type in ('Freight Invoice', BusinessType.FI):
                    chain = prompt | structured_abstract_FI_AP_llm
                    abstract_FI = await chain.ainvoke(
                        input_data
                    )   
                    consignee_id = await extract_consignee_id(abstract_FI['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_FI['consignee_id'] = consignee_id
                    abstract_FI['page'] = pagenumber[0]
                    file_name = 'Freight Invoice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_FI]
                    type_list.append('F')
                elif docu_type == 'Others':
                    abstract_dict[file_name]['abstract'] = []  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('O')

    else:#area == Area.CHINA
        # 获取供应商名字的功能，同时将url添加到函数的输入参数，修改所有引用到这个函数的地方
        # supplier = await extract_supplier_name(ocr_contents)  # 遍历ocr_contents中的文件识别供应商名字，直到成功识别到为止
        # supplier_shortname = await extract_supplier_shortname(supplier)
        # 1. 在这里定义缓存变量
        _structured_cache_cn = None

        # 2. 定义内部获取供应商函数
        async def get_structured_abstract_CN_llm_cache(url: str):

            nonlocal _structured_cache_cn
            if _structured_cache_cn is None:
                # 只有第一次调用时会执行这里的网络请求
                supplier = await extract_supplier_name(ocr_contents)  # 遍历ocr_contents中的文件识别供应商名字，直到成功识别到为止
                supplier_shortname = await extract_supplier_shortname(supplier)
                structured_inv_abstract_CN_llm, structured_pk_abstract_CN_llm, \
                structured_bl_abstract_CN_llm,structured_mbl_abstract_CN_llm,supplier_version,invExtractionLevel,plExtractionLevel = await get_structured_abstract_CN_llm(url, supplier_shortname)
                _structured_cache_cn = (structured_inv_abstract_CN_llm, structured_pk_abstract_CN_llm,
                structured_bl_abstract_CN_llm,structured_mbl_abstract_CN_llm,supplier_version,invExtractionLevel,plExtractionLevel,supplier_shortname)
            return _structured_cache_cn

        consignee_info_new = await get_consignee_info_new(settings.PROMPT_URL,inter=settings.inter_CN)
        structured_abstract_CN_llm = get_structured_document_type_CN_llm() # 先进行文件分类的llm，后续根据分类结果调用不同的抽取llm

        # structured_inv_abstract_CN_llm,structured_pk_abstract_CN_llm,\
        # structured_bl_abstract_CN_llm,structured_mbl_abstract_CN_llm,supplier_version,invExtractionLevel,plExtractionLevel = await get_structured_abstract_CN_llm(settings.PROMPT_URL,supplier_shortname)

        
        if extract_method == ExtractMethod.OCR:

            for ocr_content, pagenumber in zip(ocr_contents, pagenumber_chunk):
                input = "Answer the following question. " + str(
                    "\n".join(ocr_content))

                if business_type in (BusinessType.SHIP):
                    abstract = await structured_abstract_CN_llm.ainvoke(input)
                    docu_type = abstract['docu_type']
                    unique_number = abstract['unique_number']
                    file_name = docu_type + '_' + unique_number # 想一下文件名字怎么写，必须要有unique_number，如果没有的话，就会因为重名而被覆盖
                else:
                    docu_type = business_type
                    unique_number = generate_unique_id()



                    
                    
                # ocr_dict[file_name] = ocr_content_truncate  # 将文件名和分块后的ocr内容放入字典
                if docu_type in ('Commercial Invoice', BusinessType.INV):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    structured_inv_abstract_CN_llm,_,_,_,supplier_version,invExtractionLevel,plExtractionLevel,supplier_shortname = _structured_cache_cn
                    abstract_invoice = await structured_inv_abstract_CN_llm.ainvoke(input)
                    abstract_invoice['supplier_version'] = supplier_version
                    abstract_invoice['invExtractionLevel'] = invExtractionLevel
                    abstract_invoice['plExtractionLevel'] = plExtractionLevel
                    abstract_invoice['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_invoice['consignee_name'],
                                                              abstract_invoice['consignee_address'], consignee_info_new)
                    abstract_invoice['consignee_id'] = consignee_id
                    abstract_invoice['page'] = pagenumber[0]
                    file_name = 'Commercial Invoice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_invoice]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('I')
                elif docu_type in ('packing list', BusinessType.PL):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    _, structured_pk_abstract_CN_llm, _, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    abstract_pk = await structured_pk_abstract_CN_llm.ainvoke(input)
                    abstract_pk['supplier_version'] = supplier_version
                    abstract_pk['invExtractionLevel'] = invExtractionLevel
                    abstract_pk['plExtractionLevel'] = plExtractionLevel
                    abstract_pk['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_pk['consignee_name'],
                                                              abstract_pk['consignee_address'], consignee_info_new)
                    abstract_pk['consignee_id'] = consignee_id
                    abstract_pk['page'] = pagenumber[0]
                    file_name = 'packing list' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_pk]  # 将文件名和分块后的abstract内容放入字典

                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('D')
                elif docu_type in ('bill of lading', BusinessType.BL):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    _, _, structured_bl_abstract_CN_llm, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    abstract_bl = await structured_bl_abstract_CN_llm.ainvoke(input)
                    abstract_bl['supplier_version'] = supplier_version
                    abstract_bl['invExtractionLevel'] = invExtractionLevel
                    abstract_bl['plExtractionLevel'] = plExtractionLevel
                    consignee_id = await extract_consignee_id(abstract_bl['consignee_name'],abstract_bl['consignee_address'], consignee_info_new)
                    # consignee_id = find_similar_consignee_id(abstract_bl[0]['consignee_name'],consignee_info_new, n_results=1)
                    abstract_bl['consignee_id'] = consignee_id
                    abstract_bl['supplier_shortname'] = supplier_shortname
                    abstract_bl['page'] = pagenumber[0]
                    file_name = 'bill of lading' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_bl]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('B')
                elif docu_type in ('MBL', BusinessType.MBL):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    _, _, _, structured_mbl_abstract_CN_llm, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    abstract_mbl = await structured_mbl_abstract_CN_llm.ainvoke(input)
                    abstract_mbl['supplier_version'] = supplier_version
                    abstract_mbl['invExtractionLevel'] = invExtractionLevel
                    abstract_mbl['plExtractionLevel'] = plExtractionLevel
                    abstract_mbl['page'] = pagenumber[0]
                    file_name = 'MBL' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_mbl]
                    type_list.append('M')
                elif docu_type in ('Certificate of origin', BusinessType.CO):
                    country_form = await extract_country_form(ocr_content) # 在extractor函数里写一个函数抽取文件里的country form
                    structured_abstract_co_CN_llm, prompt_version = await get_structured_abstract_co_CN_llm(settings.PROMPT_CO_URL, country_form) # 修改为新的接口,且这里不需要cache，因为每次都要重新调取prompt版本，这个函数输出countryform，和对应的prompt和version
                    abstract_CO = await structured_abstract_co_CN_llm.ainvoke(input)
                    abstract_CO['prompt_version'] = prompt_version
                    abstract_CO['country_form'] = country_form
                    consignee_id = await extract_consignee_id(abstract_CO['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_CO['consignee_id'] = consignee_id
                    abstract_CO['page'] = pagenumber[0]
                    file_name = 'Certificate of origin' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_CO]
                    type_list.append('C')
                elif docu_type == 'Others':
                    abstract_dict[file_name]['abstract'] = []  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('O')
        else: #extract_method == ExtractMethod.AI_OCR
            # 构建图片code用于llm
            image_uris = uri_process_from_bytes(pdf_bytes)
            image_uris_reshape = reshape_list(image_uris, pagenumber_chunk)
            for ocr_content, image_uri, pagenumber in zip(ocr_contents, image_uris_reshape, pagenumber_chunk):
                input = "Answer the following question. " + str(
                    "\n".join(ocr_content))

                if business_type in (BusinessType.SHIP):
                    abstract = await structured_abstract_CN_llm.ainvoke(input)
                    docu_type = abstract['docu_type']
                    unique_number = abstract['unique_number']
                    file_name = docu_type + '_' + unique_number
                else:
                    docu_type = business_type
                    unique_number = generate_unique_id()
                
                prompt = create_dynamic_prompt(image_uri)

                input_data = {}
                input_data["ocr_text"] = str("\n".join(ocr_content))
                # chain = prompt | structured_abstract_CN_llm
                # abstract = await chain.ainvoke(
                #     input_data
                # )

                # docu_type = abstract['docu_type']
                # unique_number = abstract['unique_number']
                # abstract_invoice = abstract['abstract_invoice']
                # abstract_pk = abstract['abstract_pk']
                # abstract_bl = abstract['abstract_bl']
                # abstract_mbl = abstract['abstract_mbl']

                # file_name = docu_type + '_' + unique_number
                # ocr_dict[file_name] = ocr_content_truncate  # 将文件名和分块后的ocr内容放入字典
                if docu_type in ('Commercial Invoice', BusinessType.INV):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    structured_inv_abstract_CN_llm, _, _, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    chain = prompt | structured_inv_abstract_CN_llm
                    abstract_invoice = await chain.ainvoke(
                        input_data
                    )
                    abstract_invoice['supplier_version'] = supplier_version
                    abstract_invoice['invExtractionLevel'] = invExtractionLevel
                    abstract_invoice['plExtractionLevel'] = plExtractionLevel
                    abstract_invoice['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_invoice['consignee_name'],
                                                              abstract_invoice['consignee_address'],
                                                              consignee_info_new)
                    abstract_invoice['consignee_id'] = consignee_id
                    abstract_invoice['page'] = pagenumber[0]
                    file_name = 'Commercial Invoice' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_invoice]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('I')
                elif docu_type in ('packing list', BusinessType.PL):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    _, structured_pk_abstract_CN_llm, _, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    chain = prompt | structured_pk_abstract_CN_llm
                    abstract_pk = await chain.ainvoke(
                        input_data
                    )
                    abstract_pk['supplier_version'] = supplier_version
                    abstract_pk['invExtractionLevel'] = invExtractionLevel
                    abstract_pk['plExtractionLevel'] = plExtractionLevel
                    abstract_pk['supplier_shortname'] = supplier_shortname
                    consignee_id = await extract_consignee_id(abstract_pk['consignee_name'],
                                                              abstract_pk['consignee_address'], consignee_info_new)
                    abstract_pk['consignee_id'] = consignee_id
                    abstract_pk['page'] = pagenumber[0]
                    file_name = 'packing list' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_pk]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('D')
                elif docu_type in ('bill of lading', BusinessType.BL):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    _, _, structured_bl_abstract_CN_llm, _, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    chain = prompt | structured_bl_abstract_CN_llm
                    abstract_bl = await chain.ainvoke(
                        input_data
                    )
                    abstract_bl['supplier_version'] = supplier_version
                    abstract_bl['invExtractionLevel'] = invExtractionLevel
                    abstract_bl['plExtractionLevel'] = plExtractionLevel
                    consignee_id = await extract_consignee_id(abstract_bl['consignee_name'],
                                                        abstract_bl['consignee_address'], consignee_info_new)
                    # consignee_id = find_similar_consignee_id(abstract_bl[0]['consignee_name'],consignee_info_new, n_results=1)
                    abstract_bl['consignee_id'] = consignee_id
                    abstract_bl['supplier_shortname'] = supplier_shortname
                    abstract_bl['page'] = pagenumber[0]
                    file_name = 'bill of lading' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_bl]  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('B')
                elif docu_type in ('MBL', BusinessType.MBL):
                    _structured_cache_cn = await get_structured_abstract_CN_llm_cache(settings.PROMPT_URL)
                    _, _, _, structured_mbl_abstract_CN_llm, supplier_version, invExtractionLevel, plExtractionLevel, supplier_shortname = _structured_cache_cn
                    chain = prompt | structured_mbl_abstract_CN_llm
                    abstract_mbl = await chain.ainvoke(
                        input_data
                    )
                    abstract_mbl['supplier_version'] = supplier_version
                    abstract_mbl['invExtractionLevel'] = invExtractionLevel
                    abstract_mbl['plExtractionLevel'] = plExtractionLevel
                    abstract_mbl['page'] = pagenumber[0]
                    file_name = 'MBL' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_mbl]
                    type_list.append('M')
                elif docu_type in ('Certificate of origin', BusinessType.CO):
                    country_form = await extract_country_form(ocr_content)# 在extractor函数里写一个函数抽取文件里的country form
                    structured_abstract_co_CN_llm, prompt_version = await get_structured_abstract_co_CN_llm(settings.PROMPT_CO_URL, country_form) # 修改为新的接口,且这里不需要cache，因为每次都要重新调取prompt版本，这个函数输出countryform对应的prompt和version
                    chain = prompt | structured_abstract_co_CN_llm
                    abstract_CO = await chain.ainvoke(
                        input_data
                    )
                    abstract_CO['prompt_version'] = prompt_version
                    abstract_CO['country_form'] = country_form
                    consignee_id = await extract_consignee_id(abstract_CO['consignee_name'],
                                                              '', consignee_info_new)
                    abstract_CO['consignee_id'] = consignee_id
                    abstract_CO['page'] = pagenumber[0]
                    file_name = 'Certificate of origin' + '_' + unique_number
                    abstract_dict[file_name]['abstract'] = [abstract_CO]
                    type_list.append('C')
                elif docu_type == 'Others':
                    abstract_dict[file_name]['abstract'] = []  # 将文件名和分块后的abstract内容放入字典
                    # abstract_dict[file_name]['ori_file'] = file  # 将文件名和分块后属于的原始file名字放入字典
                    # abstract_dict[file_name]['ori_page'] = pagerange  # 将文件名和分块后属于的原始file中的页码放入字典
                    type_list.append('O')
                
                
    return abstract_dict,type_list
