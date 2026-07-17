import pandas as pd
from typing_extensions import Annotated, TypedDict, Optional
from typing import List,Union,Dict
import json
import requests
from core.logging import logger
from core.config import settings
import aiohttp
import asyncio


async def post_json_data(url: str, data: dict, inter: bool = False) -> Optional[Union[List, Dict]]:
    """
    Send POST request to the specified URL with JSON data asynchronously.
    """
    # proxy_url = settings.HTTP_PROXY
    proxy_url = 'http://sfl-hkg-prx-02.schaeffler.com:8080'
    try:
        async with aiohttp.ClientSession() as session:
            if not inter:
                async with session.post(url, json=data, proxy=proxy_url) as response:
                    response.raise_for_status()
                    result = await response.json()
            else:
                async with session.post(url, json=data) as response:
                    response.raise_for_status()
                    result = await response.json()
        await asyncio.sleep(0.25)
        return result

    except aiohttp.ClientResponseError as e:
        # 对应 requests.exceptions.HTTPError (比如 404, 500)
        print(f"failed with getting json data from prompt api (HTTP Error): {e}")
        return None

    except aiohttp.ClientError as e:
        # 对应 requests.exceptions.RequestException (网络断开、DNS失败、超时等)
        print(f"failed with getting json data from prompt api (Connection/Timeout): {e}")
        return None

async def get_consignee_info_new(url: str,inter:bool) -> pd.DataFrame:
    """inter是内网的时候为True（AP），外网的时候为False（CN）"""
    prompt_json = await post_json_data(url, {
        "shipperShortName": ""
    },inter=inter)
    consignee_info_new = pd.DataFrame(columns=['ids', 'documents'])
    for item in prompt_json["data"]["consignee"]:
        id = item["id"]
        address = item['shortName']  # item['receiverName']+" "+item["deliveryAddr"]
        consignee_info_new = pd.concat([consignee_info_new, pd.DataFrame({'ids': [id], 'documents': [address]})],
                                       ignore_index=True)
    return consignee_info_new

def get_co_prompt_from_json(prompt_json: Union[List[dict], None]) -> tuple[dict, dict, dict, str]:
    prompt_item_co_descriptions = {}
    prompt_abstract_co_descriptions = {}
    prompt_inv_pair_co_descriptions = {}
    prompt_version = None

    if prompt_json is None:  # 前一步获取失败
        logger.info('Country and form not recognized, use default country+form prompt')
        return prompt_item_co_descriptions, prompt_abstract_co_descriptions,\
    prompt_inv_pair_co_descriptions, prompt_version

    if prompt_json['flag'] == False:  # api返回错误
        logger.info('Failed to get prompt from country+form api, use default certificate of origin prompt')
        logger.info('message from prompt api: {}'.format(prompt_json.get('message', 'No message provided')))
        return prompt_item_co_descriptions, prompt_abstract_co_descriptions,\
    prompt_inv_pair_co_descriptions, prompt_version

    else:
        if prompt_json["data"]["prompt"]:  # country+form定制化prompt

            # 开始创建prompt描述字典前缀
            prompt_inv_pair_co_descriptions_pre = {
                "invoice_number": "invoice number,refer to the visual snapshot to find the area of column ' Number and date of invoices',give each invoice number one by one, if there are three invoice numbers, then you should give three invoice numbers in three pairs.Also called as",
                "invoice_date": "Date of Invoice for each invoice number, find the date of invoice for each invoice number，convert to the format of YYYY-MM-DD,also called as"
            }

            prompt_item_co_descriptions_pre = {
                "material_code": "part number of each items,also called as",
                "material_description": "description of each items,do not give other numbers,most time combination of character and number,also called as",
                "HS_code": "HS code of each items,check ocr text as data source,also called as",
                "material_quantity": "quantity of each items,also called as",
                "FOB_price": "FOB price of each items,return null if not found.Also called as",
                "POS": "PO Item of each items,also called as POS,No.This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified. Also called as"
            }

            prompt_abstract_co_descriptions_pre = {
                "seller_name": "Good  Consigned from. Also called as",
                "consignee_name": "Good  Consigned to. Also called as",
                "currency": "Currency of this document,return null if not found. Also called as",
                "package_quantity": "total package number or pallet number in this document,return null if not found. Also called as",
                "vessel_name": "Vessel Name/Vessel, do not give vessel route numbers. Also called as",
                "vessel_route": "Vessel's route number, always combination of number and character. Also called as"
            }

            for entry in prompt_json["data"]["prompt"]:
                if entry["type"] == "certificate_field" and entry["subType"] == "material":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_item_co_descriptions_pre.get(field_code, "")
                        prompt_item_co_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
                elif entry["type"] == "certificate_field" and entry["subType"] == "file":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_abstract_co_descriptions_pre.get(field_code, "")
                        prompt_abstract_co_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
                elif entry["type"] == "certificate_field" and entry["subType"] == "inv_pair":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_inv_pair_co_descriptions_pre.get(field_code, "")
                        prompt_inv_pair_co_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
            
        prompt_version = prompt_json["data"].get("promptVersion", None)

        return prompt_item_co_descriptions, prompt_abstract_co_descriptions,\
    prompt_inv_pair_co_descriptions, prompt_version

def get_prompt_from_json(prompt_json: Union[List[dict], None]) -> tuple[dict, dict, dict, dict, dict]:
    prompt_item_inv_descriptions = {}
    prompt_abstract_inv_descriptions = {}
    prompt_item_pk_descriptions = {}
    prompt_abstract_pk_descriptions = {}
    prompt_abstract_bl_descriptions = {}
    # consignee_info_new = pd.DataFrame(columns=['ids','documents']) # 用于存储更新后的供应商的收货人信息，用于构建chromadb以及给出查询好的ID
    incoterm_info_new_dict = {}
    supplier_version = None

    # if prompt_json is None: # 前一步获取失败
    #     logger.info('Not special supplier, use default prompt')
    #     return (prompt_item_inv_descriptions, prompt_abstract_inv_descriptions,
    #             prompt_item_pk_descriptions, prompt_abstract_pk_descriptions,
    #             prompt_abstract_bl_descriptions,consignee_info_new,incoterm_info_new_dict,supplier_version)
    
    # if prompt_json["data"]["supplierPrompt"] is None: # 供应商没有定制化prompt
    #     logger.info('No custom prompt for this supplier, use default prompt')
    #     return (prompt_item_inv_descriptions, prompt_abstract_inv_descriptions,
    #             prompt_item_pk_descriptions, prompt_abstract_pk_descriptions,
    #             prompt_abstract_bl_descriptions,consignee_info_new,incoterm_info_new_dict,supplier_version)
    
    if prompt_json['flag'] == False: # api返回错误
        logger.info('Failed to get prompt from api, use default prompt')
        logger.info('message from prompt api: {}'.format(prompt_json.get('message', 'No message provided')))
        return (prompt_item_inv_descriptions, prompt_abstract_inv_descriptions,
                prompt_item_pk_descriptions, prompt_abstract_pk_descriptions,
                prompt_abstract_bl_descriptions,incoterm_info_new_dict,supplier_version, None, None,False)


    else: # 开始解析json内容
        if prompt_json["data"]["supplierPrompt"]: # 供应商定制化prompt

            # 开始创建prompt描述字典前缀
            prompt_item_inv_descriptions_pre = {
                "order_number": "order number of each items,also called as",
                "material_code": "For each items,looks for keyword ",
                "material_description": "description of each items,do not give other numbers,most time combination of character and number,also called as",
                "material_quantity": "quantity of each items,also called as",
                "item_total_price": "total net price of each items,also called as", # 有修改，以前是unit_price
                "country_of_origin":  """
    EXTRACT LOGIC: 
    This document uses a 'Trailing Label' format. The 'Country of origin' line marks the END of the current item's data block, occurring just BEFORE the next item index starts.
    
    STRICT RULES:
    1. ATTRIBUTION: Any 'Country of origin' found in the text MUST be attributed to the item index (e.g., 004) that appeared BEFORE it. 
    2. BOUNDARY: An item's data range starts at its index (e.g., 004) and ends ONLY when the NEXT index (e.g., 005) appears. 
    3. THE 'BEFORE' RULE: If 'P.R. of China' appears in the text and the next index is '005', then 'P.R. of China' belongs to '004'. 
    4. CROSS-PAGE: Ignore all headers, footers, and addresses. Treat the text as one continuous string. Do not stop searching for 004's country until you hit the string '005'.
    5. RESULT: Return ONLY the 2-letter ISO code (e.g., CN, DE, CZ) for the country of origin. Do NOT return full country names, continent codes, or any other format.
    
    EXAMPLE: 
    - Text: '...004... [Page Break] ...Country of origin P.R. of China... 005...'
    - Result: POS 4 = CN, POS 5 = (search in the next segment).
    DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.Alao called as
    """, 
                "item_net_weight": "net weight of each items,also called as",
                "POS": "PO Item of each items,also called as"
            }
            prompt_abstract_inv_descriptions_pre = {
                "shipper_name": "Shipper's name or company,also called as",
                "consignee_name": "consignee's Name,also called as",
                "invoice_number": "invoice number,also called as",
                "delivery_number": "delivery note number,also called as",
                "incoterm": "incoterm,also called as",
                "total_good_value": "Total price of this invoice, can also be called as",
                "currency": "Currency of this invoice,also called as",
                "net_weight": "total net weight of this invoice,can also be called as",
                "gross_weight": "total gross weight of this invoice,can also be called as",
                "package_number": "For this document,looks for keyword",
                "other_cost_positive": "other cost of this invoice(positive), give null if not found, can also be called as",
                "other_cost_negative": "other cost of this invoice(negative), give null if not found, can also be called as"
            }
            prompt_item_pk_descriptions_pre = {
                "material_code": "For each items,looks for keyword ",
                "material_description": "description of each items,do not give other numbers,most time combination of character and number,also called as",
                "material_quantity": "For each items,looks for keyword",
                "item_net_weight": "net weight of each items,also called as",
                "country_of_origin":  """
    EXTRACT LOGIC: 
    This document uses a 'Trailing Label' format. The 'Country of origin' line marks the END of the current item's data block, occurring just BEFORE the next item index starts.
    
    STRICT RULES:
    1. ATTRIBUTION: Any 'Country of origin' found in the text MUST be attributed to the item index (e.g., 004) that appeared BEFORE it. 
    2. BOUNDARY: An item's data range starts at its index (e.g., 004) and ends ONLY when the NEXT index (e.g., 005) appears. 
    3. THE 'BEFORE' RULE: If 'P.R. of China' appears in the text and the next index is '005', then 'P.R. of China' belongs to '004'. 
    4. CROSS-PAGE: Ignore all headers, footers, and addresses. Treat the text as one continuous string. Do not stop searching for 004's country until you hit the string '005'.
    5. RESULT: Return ONLY the 2-letter ISO code (e.g., CN, DE, CZ) for the country of origin. Do NOT return full country names, continent codes, or any other format.
    
    EXAMPLE: 
    - Text: '...004... [Page Break] ...Country of origin P.R. of China... 005...'
    - Result: POS 4 = CN, POS 5 = (search in the next segment).
    DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.Also called as 
    """,
                # "country_of_origin": """
                #     EXTRACT LOGIC: 
                #     This document uses a 'Trailing Label' format. The 'Country of origin' line marks the END of the current item's data block, occurring just BEFORE the next item index starts.
                # 
                #     STRICT RULES:
                #     1. ATTRIBUTION: Any 'Country of origin' found in the text MUST be attributed to the item index (e.g., 004) that appeared BEFORE it. 
                #     2. BOUNDARY: An item's data range starts at its index (e.g., 004) and ends ONLY when the NEXT index (e.g., 005) appears. 
                #     3. THE 'BEFORE' RULE: If 'P.R. of China' appears in the text and the next index is '005', then 'P.R. of China' belongs to '004'. 
                #     4. CROSS-PAGE: Ignore all headers, footers, and addresses. Treat the text as one continuous string. e.g. Do not stop searching for 004's country until you hit the string '005'.
                #     5. TWO LETTER CODE: Always return the two-letter country code (e.g., CN for China, US for United States). Do NOT return full country names or continent codes.
                #     EXAMPLE: 
                #     - Text: '...004... [Page Break] ...Country of origin P.R. of China... 005...'
                #     - Result: POS 4 = CN, POS 5 = (search in the next segment).
                #     DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.Also called as
                #     """,
                # "country_of_origin": "country of origin of each items,using the two-letter country code(e.g.,US,CN),DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.give two letter answer,do not give two-letter abbreviations for continents (e.g.EU,AS),also called as",
                "POS": "PO Item of each items.This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified.In this document,looks for keyword "
            }
            prompt_abstract_pk_descriptions_pre = {
                "shipper_name": "Shipper's name,also called as",
                "consignee_name": "consignee's Name,also called as",
                "invoice_number": "invoice number,also called as",
                "delivery_number": "Delivery/Item,also called as",
                "incoterm": "incoterm,also called as",
                "net_weight": "total net weight of this document,can also be called as",
                "package_number": "For this document,looks for keyword",
                "total_gross_weight": "total gross weight(kg),also called as"
                            }
            prompt_abstract_bl_descriptions_pre = {
                "BL_no": "Bill of lading number,also called as",
                "shipper_name": "shipper's name,also called as",
                "consignee_name": "consignee's Name,also called as",
                "package_number": "For this document,looks for keyword",
                "total_gross_weight": "total gross weight(kg),also called as",
                "port_of_loading": "Port of Loading,also called as",
                "shipping_country": "Give the short name of country for Port of Loading/P.O.L. if port of loading is not null.Give the country short name with two characters like US,CN,DE and so on...do not give two-letter abbreviations for continents (e.g.EU,AS).Return null if port_of_loading is null. Also called as",
                "payment_term": "Prepaid or Collect,search for standalone 'Prepaid' or 'Collect' in text description. Ignore headers of columns like 'PPD','COLL','Prepaid','Collect','Total Prepaic','Total Collect'.If not found return null, do not infer by yourself,also called as",
                "incoterm": "incoterm,also called as",
                "DN_SN": "DN or SN No.,also called as",
                "invoice_number": "invoice numbers,also called as"
            }
            for entry in prompt_json["data"]["supplierPrompt"]:
                if entry["type"] == "invoice_field" and entry["subType"] == "material":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_item_inv_descriptions_pre.get(field_code, "")
                        prompt_item_inv_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
                elif entry["type"] == "invoice_field" and entry["subType"] == "file":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_abstract_inv_descriptions_pre.get(field_code, "")
                        prompt_abstract_inv_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
                elif entry["type"] == "packinglist_field" and entry["subType"] == "material":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_item_pk_descriptions_pre.get(field_code, "")
                        prompt_item_pk_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
                elif entry["type"] == "packinglist_field" and entry["subType"] == "file":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_abstract_pk_descriptions_pre.get(field_code, "")
                        prompt_abstract_pk_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"
                elif entry["type"] == "bill_of_lading" and entry["subType"] == "file":
                    for item in entry["items"]:
                        field_code = item["fieldCode"]
                        prompt_desc = item["prompt"]
                        prompt_desc_pre = prompt_abstract_bl_descriptions_pre.get(field_code, "")
                        prompt_abstract_bl_descriptions[field_code] = f"{prompt_desc_pre} {prompt_desc}"

        # elif prompt_json["data"]["supplierPrompt"] is None: # 供应商没有定制化prompt
        #     logger.info('No custom prompt for this supplier, use default prompt')

        # # 开始创建consignee的df，用于后续consignee_id的构建
        # for item in prompt_json["data"]["consignee"]:
        #     id = item["id"]
        #     address = item['shortName']# item['receiverName']+" "+item["deliveryAddr"]
        #     consignee_info_new = pd.concat([consignee_info_new, pd.DataFrame({'ids': [id], 'documents': [address]})], ignore_index=True)

        # 开始构建incoterm的dict，用于后续对incoterm的prompt构建
        for item in prompt_json["data"]["incoterm"]:

            incoterm_info_new_dict[item['code']] = item['keyWord']

        # supplier_version = '1'
        supplier_version = prompt_json["data"]["supplierVersion"]
        # if "invExtractionLevel" in prompt_json["data"]:
        invExtractionLevel = prompt_json["data"]["invExtractionLevel"]
        # else:
        #     invExtractionLevel = None
        # if "plExtractionLevel" in prompt_json["data"]:
        plExtractionLevel = prompt_json["data"]["plExtractionLevel"]
        # else:
        #     plExtractionLevel = None
        invOtherCost = "other_cost_positive" in prompt_abstract_inv_descriptions or "other_cost_negative" in prompt_abstract_inv_descriptions

        return prompt_item_inv_descriptions, prompt_abstract_inv_descriptions,\
            prompt_item_pk_descriptions, prompt_abstract_pk_descriptions, prompt_abstract_bl_descriptions,\
            incoterm_info_new_dict,supplier_version,invExtractionLevel,plExtractionLevel,invOtherCost
