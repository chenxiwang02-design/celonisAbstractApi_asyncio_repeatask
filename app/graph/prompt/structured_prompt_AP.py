# structured output
from pydantic import BaseModel, Field
from typing_extensions import Annotated, TypedDict, Optional
from typing import List
from .get_prompt_ap import get_co_prompt_from_json_ap,get_prompt_from_json_ap
from .get_prompt import post_json_data
from core.config import settings
from core.logging import logger

class Abstract_pre_AP(TypedDict):
    """Always use this tool to structure your response to the user."""
    # BL 和MBL的区别要重新明确一下
    docu_type: Annotated[
        Optional[
            str], None, (
            "What kind of document is it, the answer has 5 option:1.If it is invoice, give Commercial Invoice; "
            "2.if it is packing list or delivery note, give packing list; 3.if it is bill of lading, Air waybill, or Sea Waybill, consignee is NOT related to schaeffler or EWELLIX or GE Hangwei Medical Systems or CRRC Changchun Railway or CRRC Yongji Electric Co., Ltd or Powertec Holding Limited or Comet Enterprise Corp. or Hota Industrial MFG. Co., Ltd or HongKong Jinbore International Group Co., Ltd. or DALIAN WORLD MACHINERY & ELECTRIC CO.,LTD, give MBL; "
            "4.if it is bill of lading, Air waybill, or Sea Waybill, or consignment note,consignee is related to schaeffler or EWELLIX or GE Hangwei Medical Systems or CRRC Changchun Railway or CRRC Yongji Electric Co., Ltd or Powertec Holding Limited or Comet Enterprise Corp. or Hota Industrial MFG. Co., Ltd or HongKong Jinbore International Group Co., Ltd. or DALIAN WORLD MACHINERY & ELECTRIC CO.,LTD, give bill of lading."
            "5.if it is a certificate of origin, then give Certificate of origin.6.if it is a Arrival Notice, then give Arrival Notice.7.if it is a Freight Invoice, then give Freight Invoice. "
            "8.if it is none of above, give Others. ")
    ]
    unique_number: Annotated[
        Optional[
            str], None, "If document is invoice,packing list, the answer is ‘invoice number’. If document is bill of lading or Air waybill,the answer is bill of lading or Air waybill number.If document is certification of origin, then give unique number on it. If document is Arrival Notice, then give unique number on it.if it is a Freight Invoice,then give unique number on it.Do not include spaces in the answer"
    ]
async def create_dynamic_abstract_co_ap(url_co_ap,country_form): # 此处url要改一下，等AP的接口做好了再改;# 新增commidity name之后的内容
    country = country_form
    prompt_json = await post_json_data(url_co_ap, {
        "country": "{country_form[0]}",
        "form": "{country_form[1]}"
    },inter=settings.inter_AP)
    prompt_item_co_descriptions, prompt_abstract_co_descriptions, \
        prompt_inv_pair_co_descriptions, prompt_version = get_co_prompt_from_json_ap(prompt_json)

    origin_inv_pair_descriptions = {
        "invoice_number": "invoice number,refer to the visual snapshot to find the area of column of column '12 Number and date of invoices',give each invoice number one by one, if there are three invoice numbers, then you should give three invoice numbers in three pairs.",
        "invoice_date": "Date of Invoice for each invoice number, find the date of invoice for each invoice number in the column '12 Number and date of invoices'，convert to the format of YYYY-MM-DD"
    }

    origin_item_co_descriptions = {
        "material_code": "part number of each items,also called as Part number,material code,Customer material number,Customer product number",
        "material_description": "description of each items,do not give other numbers,most time combination of character and number",
        "HS_code": "HS code of each items,check ocr text as data source",
        "material_quantity": "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty",
        "FOB_price": "FOB price of each items,return null if not found",
        "POS": "PO Item of each items,also called as POS,No.This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified."
    }

    origin_co_abstract_descriptions = {
        "seller_name": "Good  Consigned from",
        "consignee_name": "Good  Consigned to",
        "currency": "Currency of this document,return null if not found",
        "package_quantity": "total package number or pallet number in this document,return null if not found",
        "vessel_name": "Vessel Name/Vessel, do not give vessel route numbers",
        "vessel_route": "Vessel's route number, always combination of number and character",
        "commodity_name": "Commodity name",
        "package_type": "Package type",
        "total_gross_weight": "total gross weight(kg)",
        "departure_date": "Date of Issue/ Departure Date, convert to the format of YYYY-MM-DD",
        "port_of_discharge": "Port of Discharge/P.O.D"
    }

    item_co = TypedDict('item_co', {
        'material_code': Annotated[Optional[str], None, prompt_item_co_descriptions.get('material_code',
                                                                                        origin_item_co_descriptions[
                                                                                            'material_code'])],
        'material_description': Annotated[Optional[str], None, prompt_item_co_descriptions.get('material_description',
                                                                                         origin_item_co_descriptions[
                                                                                             'material_description'])],
        'HS_code': Annotated[Optional[str], None, prompt_item_co_descriptions.get('HS_code',
                                                                                                origin_item_co_descriptions[
                                                                                                    'HS_code'])],
        'material_quantity': Annotated[Optional[float], None, prompt_item_co_descriptions.get('material_quantity',
                                                                                             origin_item_co_descriptions[
                                                                                                 'material_quantity'])],
        'FOB_price': Annotated[
            Optional[float], None, prompt_item_co_descriptions.get('FOB_price',
                                                                  origin_item_co_descriptions[
                                                                      'FOB_price'])],
        'POS': Annotated[Optional[int], None, prompt_item_co_descriptions.get('POS',
                                                                                              origin_item_co_descriptions[
                                                                                                  'POS'])]
    })

    inv_pair = TypedDict('inv_pair', {
        'invoice_number': Annotated[Optional[str], None, prompt_inv_pair_co_descriptions.get('invoice_number',
                                                                                        origin_inv_pair_descriptions[
                                                                                            'invoice_number'])],
        'invoice_date': Annotated[Optional[str], None, prompt_inv_pair_co_descriptions.get('invoice_date',
                                                                                               origin_inv_pair_descriptions[
                                                                                                   'invoice_date'])]

    })

    Abstract_co = TypedDict('Abstract_co', {
        'seller_name': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('seller_name',
                                                                                        origin_co_abstract_descriptions[
                                                                                            'seller_name'])],
        'consignee_name': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('consignee_name',
                                                                                               origin_co_abstract_descriptions[
                                                                                                   'consignee_name'])],
        'currency': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('currency',
                                                                                  origin_co_abstract_descriptions[
                                                                                      'currency'])],
        'package_quantity': Annotated[Optional[int], None, prompt_abstract_co_descriptions.get('package_quantity',
                                                                                            origin_co_abstract_descriptions[
                                                                                                'package_quantity'])],
        'vessel_name': Annotated[
            Optional[str], None, prompt_abstract_co_descriptions.get('vessel_name',
                                                                 origin_co_abstract_descriptions[
                                                                     'vessel_name'])],
        'vessel_route': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('vessel_route',
                                                                                origin_co_abstract_descriptions[
                                                                                    'vessel_route'])],
        'commodity_name': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('commodity_name',
                                                                                            origin_co_abstract_descriptions[
                                                                                                'commodity_name'])],
        'package_type': Annotated[Optional[List[str]], None, prompt_abstract_co_descriptions.get('package_type',
                                                                                                origin_co_abstract_descriptions[
                                                                                                    'package_type'])],
        'total_gross_weight': Annotated[Optional[float], None, prompt_abstract_co_descriptions.get('total_gross_weight',
                                                                                                    origin_co_abstract_descriptions[
                                                                                                        'total_gross_weight'])],
        'departure_date': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('departure_date',
                                                                                                  origin_co_abstract_descriptions[
                                                                                                        'departure_date'])],
        'port_of_discharge': Annotated[Optional[str], None, prompt_abstract_co_descriptions.get('port_of_discharge',
                                                                                                    origin_co_abstract_descriptions[
                                                                                                        'port_of_discharge'])],
        'item_co': Annotated[Optional[List[
            item_co]], None, "each items information(material_code,material_description,HS_code,material_quantity,FOB_price,POS) in this document"],
        'inv_pair': Annotated[Optional[List[
            inv_pair]], None, "each pairs of information(invoice number and date of invoice) in this document,refer to the visual snapshot. You should give the pairs number according to the invoice number's number, for example, if there are three invoice numbers in this document, then give three pairs of information one by one according to the invoice number of each pair, in each pair should contains only one pair(one invoice number and one date of invoice"]

    })

    return Abstract_co, prompt_version


async def create_dynamic_abstract_pre_ap(url_ap, supplier):# 先不做套包相关的，url改为ap专用的supplier prompt接口
    # if supplier == "Unknown": # 如果供应商未知，就不调用接口，直接用默认的描述
    #     prompt_json = None

    prompt_json = await post_json_data(url_ap, {
        "shipperShortName": "{}".format(supplier)
    },inter=settings.inter_AP)

    prompt_item_inv_descriptions, prompt_abstract_inv_descriptions, \
        prompt_item_pk_descriptions, prompt_abstract_pk_descriptions, \
        prompt_abstract_bl_descriptions, incoterm_info_new_dict, supplier_version, invExtractionLevel, plExtractionLevel, invOtherCost = get_prompt_from_json_ap(
        prompt_json)  # 此处get_prompt_from_json里面，其实如果调用接口后的json不会返回None，因为已经在上一步判断了，但函数里仍然写了json可能是none，应该写到外面，不应该在函数里面

    # 当供应商是"Schaeffler Vehicle Lifetime Solutions"，从接口里获得consignee_info_new,incoterm_info_new_dict，直接用有子物料的固定模板
    # if supplier == "Schaeffler Vehicle Lifetime Solutions":
    #     # 构建origin的dict描述信息
    #     origin_sub_item_inv_descriptions = {
    #         "component_no": "component number of each kit contain items",
    #         "component_quantity": "Comp.quantity of each kit contain items",
    #         "apportioned_netvalue": "Apportioned Netvalue of each kit contain items",
    #         "country_of_origin": "country of origin of each kit contain items,using the two-letter country code(e.g.,US,CN),do not give two-letter abbreviations for continents (e.g.EU,AS),do not infer or guess from other information,return null if not found"
    #     }
    #
    #     origin_item_inv_descriptions = {
    #         "order_number": "Purchase order no. of each items,like 0038829622,find exactly purchase order number, not order number,if there is no purchase order number, then give the previous purchase order number",
    #         "material_code": "customer article no. of each items,like 094178607-0000-00",
    #         "material_description": "Article no. of each items,always number only, like 6020025000",
    #         "material_quantity": "quantity of each items,return null if not found",
    #         "material_quantity_unit": "Measurement unit of the quantity for each items,return null if not found",
    #         "item_total_price": "total net price of each items,also called as Amount,total,total price,Value",
    #         "country_of_origin": "country of origin of each items,using the two-letter country code(e.g.,US,CN),give two letter answer,do not give two-letter abbreviations for continents (e.g.EU,AS),do not infer or guess from other information,return null if not found",
    #         "item_net_weight": "net weight of each items,return null if not found",
    #         "item_net_weight_unit": "Measurement unit of net weight for each items,return null if not found",
    #         "POS": "PO Item of each items,also called as POS,No.This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified."
    #     }
    #
    #     origin_inv_abstract_descriptions = {
    #         "shipper_name": "Shipper's name or company",
    #         "consignee_name": "consignee's Name",
    #         "consignee_address": "consignee's name with address",
    #         "invoice_number": "invoice number",
    #         "delivery_number": "delivery note number,also called as Delivery no.",
    #         "incoterm": "incoterm of this invoice",
    #         "total_good_value": "Taxable amount of this invoice",
    #         "currency": "Currency of this invoice",
    #         "net_weight": "total net weight of this invoice,return null if not found",
    #         "net_weight_unit": "Measurement unit of total net weight for this invoice,return null if not found",
    #         "gross_weight": "total gross weight of this invoice,return null if not found",
    #         "gross_weight_unit": "Measurement unit of total gross weight for this invoice,return null if not found",
    #         "package_number": "No. packages in this document"
    #     }
    #
    #     origin_item_pk_descriptions = {
    #         "material_code": "Cust. article no. of each items,like 095036350-0000-00,always give the answer in structure XXXXXXXXX-XXXX-XX,which is 15 digits",
    #         "material_description": "Article no. of each items,number only,like 6020025000",
    #         "material_quantity": "quantity of each items",
    #         "item_net_weight": "Net weight of each items",
    #         "country_of_origin": """
    #                 EXTRACT LOGIC:
    #                 This document uses a 'Trailing Label' format. The 'Country of origin' line marks the END of the current item's data block, occurring just BEFORE the next item index starts.
    #
    #                 STRICT RULES:
    #                 1. ATTRIBUTION: Any 'Country of origin' found in the text MUST be attributed to the item index (e.g., 004) that appeared BEFORE it.
    #                 2. BOUNDARY: An item's data range starts at its index (e.g., 004) and ends ONLY when the NEXT index (e.g., 005) appears.
    #                 3. THE 'BEFORE' RULE: If 'P.R. of China' appears in the text and the next index is '005', then 'P.R. of China' belongs to '004'.
    #                 4. CROSS-PAGE: Ignore all headers, footers, and addresses. Treat the text as one continuous string. e.g. Do not stop searching for 004's country until you hit the string '005'.
    #                 5. TWO LETTER CODE: Always return the two-letter country code (e.g., CN for China, US for United States). Do NOT return full country names or continent codes.
    #                 EXAMPLE:
    #                 - Text: '...004... [Page Break] ...Country of origin P.R. of China... 005...'
    #                 - Result: POS 4 = CN, POS 5 = (search in the next segment).
    #                 DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.
    #                 """,
    #         # "country_of_origin": "country of origin of each items,also called as Origin,using the two-letter country code(e.g.,US,CN),give two letter answer,do not give two-letter abbreviations for continents (e.g.EU,AS),do not infer or guess from other information,return null if not found",
    #         "POS": "PO Item of each items,also called as POS,No.This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified."
    #     }
    #
    #     origin_abstract_pk_descriptions = {
    #         "shipper_name": "Shipper's name",
    #         "consignee_name": "consignee's Name",
    #         "consignee_address": "consignee's name with address",
    #         "invoice_number": "invoice number",
    #         "delivery_number": "Delivery note no.",
    #         "incoterm": "incoterm",
    #         "net_weight": "Total net",
    #         "package_number": "Qty. packages of this documents",
    #         "total_gross_weight": "total gross"
    #     }
    #
    #     origin_abstract_bl_descriptions = {
    #         "BL_no": "Bill of lading number",
    #         "shipper_name": "shipper's name",
    #         "consignee_name": "consignee's Name",
    #         "consignee_address": "consignee's name with address",
    #         "package_number": "total package number or No. of Pieces RCP in this document",
    #         "total_gross_weight": "total gross weight(kg)",
    #         "port_of_loading": "Port of Loading/P.O.L",
    #         "shipping_country": "Give the short name of country for Port of Loading/P.O.L. if port of loading is not null.Give the country short name with two characters like US,CN,DE and so on...do not give two-letter abbreviations for continents (e.g.EU,AS).Return null if port_of_loading is null",
    #         "incoterm": "incoterm,also called as Incoterm,terms of delivery,Incoterm®2020,INCO terms,Delivery terms.",
    #         "payment_term": "Prepaid or Collect,search for standalone 'Prepaid' or 'Collect' in text description. Ignore headers of columns like 'PPD','COLL','Prepaid','Collect','Total Prepaic','Total Collect'.If not found return null, do not infer by yourself",
    #         "DN_SN": "DN or SN No.",
    #         "invoice_number": "invoice numbers"
    #     }
    #
    #     # change_incoterm_prompt_cn函数用于更改incoterm信息,实际上只修改了origin部分里的invoice和packinglist,BL文件级别的提示词，接口来的prompt部分没有修改，因为接口的prompt根本没有内容
    #     # 更改incoterm信息，分别对接口prompt和origin的prompt修改
    #     prompt_abstract_inv_descriptions, prompt_abstract_pk_descriptions, prompt_abstract_bl_descriptions, \
    #         origin_inv_abstract_descriptions, origin_abstract_pk_descriptions, origin_abstract_bl_descriptions = change_incoterm_prompt_ap(
    #         prompt_abstract_inv_descriptions, prompt_abstract_pk_descriptions, prompt_abstract_bl_descriptions,
    #         origin_inv_abstract_descriptions, origin_abstract_pk_descriptions, origin_abstract_bl_descriptions,
    #         incoterm_info_new_dict)
    #     # 构建typedict和class
    #
    #     sub_item_inv = TypedDict('sub_item_inv', {
    #         'component_no': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('component_no',
    #                                                                                         origin_sub_item_inv_descriptions[
    #                                                                                             'component_no'])],
    #         'component_quantity': Annotated[Optional[int], None, prompt_item_inv_descriptions.get('component_quantity',
    #                                                                                               origin_sub_item_inv_descriptions[
    #                                                                                                   'component_quantity'])],
    #         'apportioned_netvalue': Annotated[
    #             Optional[float], None, prompt_item_inv_descriptions.get('apportioned_netvalue',
    #                                                                     origin_sub_item_inv_descriptions[
    #                                                                         'apportioned_netvalue'])],
    #         'country_of_origin': Annotated[
    #             Optional[List[str]], None, prompt_item_inv_descriptions.get('country_of_origin',
    #                                                                         origin_sub_item_inv_descriptions[
    #                                                                             'country_of_origin'])]
    #     })
    #
    #     item_inv = TypedDict('item_inv', {
    #         'order_number': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('order_number',
    #                                                                                         origin_item_inv_descriptions[
    #                                                                                             'order_number'])],
    #         'material_code': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('material_code',
    #                                                                                          origin_item_inv_descriptions[
    #                                                                                              'material_code'])],
    #         'material_description': Annotated[
    #             Optional[str], None, prompt_item_inv_descriptions.get('material_description',
    #                                                                   origin_item_inv_descriptions[
    #                                                                       'material_description'])],
    #         'material_quantity': Annotated[Optional[int], None, prompt_item_inv_descriptions.get('material_quantity',
    #                                                                                              origin_item_inv_descriptions[
    #                                                                                                  'material_quantity'])],
    #         'material_quantity_unit': Annotated[
    #             Optional[str], None, prompt_item_inv_descriptions.get('material_quantity_unit',
    #                                                                   origin_item_inv_descriptions[
    #                                                                       'material_quantity_unit'])],
    #         'item_total_price': Annotated[Optional[float], None, prompt_item_inv_descriptions.get('item_total_price',
    #                                                                                               origin_item_inv_descriptions[
    #                                                                                                   'item_total_price'])],
    #         'country_of_origin': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('country_of_origin',
    #                                                                                              origin_item_inv_descriptions[
    #                                                                                                  'country_of_origin'])],
    #         'item_net_weight': Annotated[Optional[float], None, prompt_item_inv_descriptions.get('item_net_weight',
    #                                                                                              origin_item_inv_descriptions[
    #                                                                                                  'item_net_weight'])],
    #         'item_net_weight_unit': Annotated[
    #             Optional[str], None, prompt_item_inv_descriptions.get('item_net_weight_unit',
    #                                                                   origin_item_inv_descriptions[
    #                                                                       'item_net_weight_unit'])
    #         ],
    #         'POS': Annotated[
    #             Optional[int], None, prompt_item_inv_descriptions.get('POS', origin_item_inv_descriptions['POS'])],
    #         'sub_item_inv': Annotated[Optional[List[
    #             sub_item_inv]], None, "if the item is kit contain, then give the sub items information(component_no,component_quantity,apportioned_netvalue,country_of_origin) in this item"]
    #     })
    #
    #     Abstract_invoice = TypedDict('Abstract_invoice', {
    #         'shipper_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('shipper_name',
    #                                                                                             origin_inv_abstract_descriptions[
    #                                                                                                 'shipper_name'])],
    #         'consignee_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_name',
    #                                                                                               origin_inv_abstract_descriptions[
    #                                                                                                   'consignee_name'])],
    #         'consignee_address': Annotated[
    #             Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_address',
    #                                                                       origin_inv_abstract_descriptions[
    #                                                                           'consignee_address'])],
    #         'invoice_number': Annotated[
    #             Optional[List[str]], None, prompt_abstract_inv_descriptions.get('invoice_number',
    #                                                                             origin_inv_abstract_descriptions[
    #                                                                                 'invoice_number'])],
    #         'delivery_number': Annotated[
    #             Optional[List[str]], None, prompt_abstract_inv_descriptions.get('delivery_number',
    #                                                                             origin_inv_abstract_descriptions[
    #                                                                                 'delivery_number'])],
    #         'incoterm': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('incoterm',
    #                                                                                         origin_inv_abstract_descriptions[
    #                                                                                             'incoterm'])],
    #         'total_good_value': Annotated[
    #             Optional[float], None, prompt_abstract_inv_descriptions.get('total_good_value',
    #                                                                         origin_inv_abstract_descriptions[
    #                                                                             'total_good_value'])],
    #         'currency': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('currency',
    #                                                                                         origin_inv_abstract_descriptions[
    #                                                                                             'currency'])],
    #         'net_weight': Annotated[Optional[float], None, prompt_abstract_inv_descriptions.get('net_weight',
    #                                                                                             origin_inv_abstract_descriptions[
    #                                                                                                 'net_weight'])],
    #         'net_weight_unit': Annotated[
    #             Optional[str], None, prompt_abstract_inv_descriptions.get('net_weight_unit',
    #                                                                       origin_inv_abstract_descriptions[
    #                                                                           'net_weight_unit'])
    #         ],
    #         'gross_weight': Annotated[Optional[List[float]], None, prompt_abstract_inv_descriptions.get('gross_weight',
    #                                                                                                     origin_inv_abstract_descriptions[
    #                                                                                                         'gross_weight'])],
    #         'gross_weight_unit': Annotated[
    #             Optional[str], None, prompt_abstract_inv_descriptions.get('gross_weight_unit',
    #                                                                       origin_inv_abstract_descriptions[
    #                                                                           'gross_weight_unit'])
    #         ],
    #         'package_number': Annotated[Optional[int], None, prompt_abstract_inv_descriptions.get('package_number',
    #                                                                                               origin_inv_abstract_descriptions[
    #                                                                                                   'package_number'])],
    #         'item_inv': Annotated[Optional[List[
    #             item_inv]], None, "each items information(material_code,material_description,material_quantity,material_quantity_unit,item_total_price,country_of_origin,item_net_weight,item_net_weight_unit,POS) in invoice.MAKE SURE TO RETURN ALL ITEM IN INVOICE, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
    #     })
    #
    #     item_pk = TypedDict('item_pk', {
    #         'material_code': Annotated[Optional[str], None, prompt_item_pk_descriptions.get('material_code',
    #                                                                                         origin_item_pk_descriptions[
    #                                                                                             'material_code'])],
    #         'material_description': Annotated[
    #             Optional[str], None, prompt_item_pk_descriptions.get('material_description',
    #                                                                  origin_item_pk_descriptions[
    #                                                                      'material_description'])],
    #         'material_quantity': Annotated[Optional[int], None, prompt_item_pk_descriptions.get('material_quantity',
    #                                                                                             origin_item_pk_descriptions[
    #                                                                                                 'material_quantity'])],
    #         'item_net_weight': Annotated[Optional[float], None, prompt_item_pk_descriptions.get('item_net_weight',
    #                                                                                             origin_item_pk_descriptions[
    #                                                                                                 'item_net_weight'])],
    #         'country_of_origin': Annotated[
    #             Optional[List[str]], None, prompt_item_pk_descriptions.get('country_of_origin',
    #                                                                        origin_item_pk_descriptions[
    #                                                                            'country_of_origin'])],
    #         'POS': Annotated[
    #             Optional[int], None, prompt_item_pk_descriptions.get('POS', origin_item_pk_descriptions['POS'])]
    #     })
    #
    #     Abstract_pk = TypedDict('Abstract_pk', {
    #         'shipper_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('shipper_name',
    #                                                                                            origin_abstract_pk_descriptions[
    #                                                                                                'shipper_name'])],
    #         'consignee_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_name',
    #                                                                                              origin_abstract_pk_descriptions[
    #                                                                                                  'consignee_name'])],
    #         'consignee_address': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_address',
    #                                                                                                 origin_abstract_pk_descriptions[
    #                                                                                                     'consignee_address'])],
    #         'invoice_number': Annotated[Optional[List[str]], None, prompt_abstract_pk_descriptions.get('invoice_number',
    #                                                                                                    origin_abstract_pk_descriptions[
    #                                                                                                        'invoice_number'])],
    #         'delivery_number': Annotated[
    #             Optional[List[str]], None, prompt_abstract_pk_descriptions.get('delivery_number',
    #                                                                            origin_abstract_pk_descriptions[
    #                                                                                'delivery_number'])],
    #         'incoterm': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('incoterm',
    #                                                                                        origin_abstract_pk_descriptions[
    #                                                                                            'incoterm'])],
    #         'net_weight': Annotated[Optional[float], None, prompt_abstract_pk_descriptions.get('net_weight',
    #                                                                                            origin_abstract_pk_descriptions[
    #                                                                                                'net_weight'])],
    #         'package_number': Annotated[Optional[int], None, prompt_abstract_pk_descriptions.get('package_number',
    #                                                                                              origin_abstract_pk_descriptions[
    #                                                                                                  'package_number'])],
    #         'total_gross_weight': Annotated[
    #             Optional[float], None, prompt_abstract_pk_descriptions.get('total_gross_weight',
    #                                                                        origin_abstract_pk_descriptions[
    #                                                                            'total_gross_weight'])],
    #         'item_pk': Annotated[Optional[List[
    #             item_pk]], None, "each items information(material_code,material_description,material_quantity,item_net_weight,country_of_origin,POS) in packing list.MAKE SURE TO RETURN ALL ITEM IN PACKING LIST, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
    #     }
    #                             )
    #     Abstract_bl = TypedDict('Abstract_bl', {
    #         'BL_no': Annotated[
    #             Optional[str], None, prompt_abstract_bl_descriptions.get('BL_no',
    #                                                                      origin_abstract_bl_descriptions['BL_no'])],
    #         'shipper_name': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('shipper_name',
    #                                                                                            origin_abstract_bl_descriptions[
    #                                                                                                'shipper_name'])],
    #         'consignee_name': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('consignee_name',
    #                                                                                              origin_abstract_bl_descriptions[
    #                                                                                                  'consignee_name'])],
    #         'consignee_address': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('consignee_address',
    #                                                                                                 origin_abstract_bl_descriptions[
    #                                                                                                     'consignee_address'])],
    #         'package_number': Annotated[Optional[int], None, prompt_abstract_bl_descriptions.get('package_number',
    #                                                                                              origin_abstract_bl_descriptions[
    #                                                                                                  'package_number'])],
    #         'total_gross_weight': Annotated[
    #             Optional[float], None, prompt_abstract_bl_descriptions.get('total_gross_weight',
    #                                                                        origin_abstract_bl_descriptions[
    #                                                                            'total_gross_weight'])],
    #         'port_of_loading': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('port_of_loading',
    #                                                                                               origin_abstract_bl_descriptions[
    #                                                                                                   'port_of_loading'])],
    #
    #         'shipping_country': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('shipping_country',
    #                                                                                                origin_abstract_bl_descriptions[
    #                                                                                                    'shipping_country'])],
    #
    #         'incoterm': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('incoterm',
    #                                                                                        origin_abstract_bl_descriptions[
    #                                                                                            'incoterm'])],
    #         'payment_term': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('payment_term',
    #                                                                                            origin_abstract_bl_descriptions[
    #                                                                                                'payment_term'])],
    #         'DN_SN': Annotated[Optional[List[str]], None, prompt_abstract_bl_descriptions.get('DN_SN',
    #                                                                                           origin_abstract_bl_descriptions[
    #                                                                                               'DN_SN'])],
    #         'invoice_number': Annotated[Optional[List[str]], None, prompt_abstract_bl_descriptions.get('invoice_number',
    #                                                                                                    origin_abstract_bl_descriptions[
    #                                                                                                        'invoice_number'])]
    #     }
    #                             )
    #
    #     # 此处Abstract_mbl并没有根据接口供应商动态赋值，也不涉及incoterm的重定义
    #     Abstract_mbl = TypedDict('Abstract_mbl', {
    #         'BL_no': Annotated[
    #             Optional[str], None, "Bill of lading number or sea way bill number"],
    #         'package_number': Annotated[
    #             Optional[int], None, "total package number or No. of Pieces RCP in this document"],
    #         'total_gross_weight': Annotated[Optional[float], None, "total gross weight(kg)"]
    #     }
    #                              )
    #     # class Abstract_pre_CN(TypedDict):
    #     #     """Always use this tool to structure your response to the user."""
    #     #     docu_type: Annotated[
    #     #         Optional[
    #     #             str], None, ("What kind of document is it, the answer has 5 option:1.If it is invoice, give Commercial Invoice; "
    #     #                          "2.if it is packing list or delivery note, give packing list; 3.if it is bill of lading, Air waybill, or Sea Waybill, consignee is not related to schaeffler or EWELLIX or GE Hangwei Medical Systems or CRRC Changchun Railway or CRRC Yongji Electric Co., Ltd or Powertec Holding Limited or Comet Enterprise Corp. or Hota Industrial MFG. Co., Ltd or HongKong Jinbore International Group Co., Ltd. or DALIAN WORLD MACHINERY & ELECTRIC CO.,LTD, give MBL; "
    #     #                          "4.if it is bill of lading, Air waybill, or Sea Waybill,or consignment note, consignee is related to schaeffler or EWELLIX or GE Hangwei Medical Systems or CRRC Changchun Railway or CRRC Yongji Electric Co., Ltd or Powertec Holding Limited or Comet Enterprise Corp. or Hota Industrial MFG. Co., Ltd or HongKong Jinbore International Group Co., Ltd. or DALIAN WORLD MACHINERY & ELECTRIC CO.,LTD, give bill of lading;5.if it is none of above, give Others.")
    #     #     ]
    #     #
    #     #     unique_number: Annotated[
    #     #         Optional[
    #     #             str], None, "If document is invoice,packing list, the answer is ‘invoice number’. If document is bill of lading or Air waybill,the answer is bill of lading or Air waybill number. Do not include spaces in the answer"
    #     #     ]
    #
    #     # abstract_invoice: Annotated[
    #     #     Optional[list[
    #     #         Abstract_invoice]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Commercial Invoice, then output None. If it is Commercial Invoice, the key is shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,total_good_value,currency,net_weight,net_weight_unit,gross_weight,gross_weight_unit,package_number,item_inv"
    #     # ]
    #     # abstract_pk: Annotated[
    #     #     Optional[list[
    #     #         Abstract_pk]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not packing list, then output None. If it is packing list, the key is shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,net_weight,package_number,total_gross_weight,item_pk."
    #     # ]
    #     # abstract_bl: Annotated[
    #     #     Optional[list[
    #     #         Abstract_bl]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not bill of lading or Air waybill, then output None.If it is bill of lading or Air waybill, the key is BL_no,shipper_name,consignee_name,consignee_address,package_number,total_gross_weight,port_of_loading,shipping_country,incoterm,payment_term,DN_SN,invoice_number"
    #     # ]
    #     # abstract_mbl: Annotated[
    #     #     Optional[list[
    #     #         Abstract_mbl]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not MBL, then output None.If it is MBL, the key is BL_no,total_gross_weight，package_number"
    #     # ]
    #
    #     return Abstract_invoice, Abstract_pk, Abstract_bl, Abstract_mbl, supplier_version, invExtractionLevel, plExtractionLevel






    # else:  # supplier != "Schaeffler Vehicle Lifetime Solutions":

    origin_item_inv_descriptions = {
        "order_number": "order number of each items,also called as your PO,PO#,Purchase order number,your number,Customer PO number",
        "material_code": "part number of each items,also called as Part number,material code,Customer material number,Customer product number,your partnumber",
        "material_description": "description of each items,do not give other numbers,most time combination of character and number",
        "material_quantity": "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty.return None if not found",
        "material_quantity_unit": "Measurement unit of quantity of each items.return None if not found",
        "item_total_price": "total net price of each items,also called as Amount,total,total price,Value",
        "country_of_origin": """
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
DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.
""",
        "item_net_weight": "net weight of each items,return None if not found",
        "item_net_weight_unit": "Measurement unit of net weight for each items,return None if not found",
        "POS": "PO Item of each items,also called as POS,No. This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified."
    }
    origin_inv_abstract_descriptions = {
        "shipper_name": "Shipper's name or company",
        "consignee_name": "consignee's Name",
        "consignee_address": "consignee's name with address",
        "invoice_number": "invoice number",
        "delivery_number": "delivery note number,also called as Delivery note,Delivery No.,Delivery number",
        "incoterm": "incoterm,also called as Incoterm,terms of delivery,Incoterm®2020,INCO terms,Delivery terms.",
        "total_good_value": "Total price of this invoice, can also be called as total,total amount,total Value",
        "currency": "Currency of this invoice",
        "net_weight": "total net weight of this invoice,return None if not found.",
        "net_weight_unit": "Measurement unit of total net weight for this invoice,return None if not found",
        "gross_weight": "total gross weight of this invoice,can also be called as gross,total weight,return None if not found",
        "gross_weight_unit": "Measurement unit of total gross weight for this invoice,return None if not found",
        "package_number": "total package number or No. of Pieces RCP in this document"
    }
    origin_item_pk_descriptions = {
        "material_code": "part number of each items,also called as Part number,material code,Customer material number,Customer product number",
        "material_description": "description of each items,do not give other numbers,most time combination of character and number",
        "material_quantity": "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty",
        "item_net_weight": "net weight of each items",
        "country_of_origin": """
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
DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.
""",
        # "country_of_origin": "country of origin of each items,also called as Origin,using the two-letter country code(e.g.,US,CN),give two letter answer,do not give two-letter abbreviations for continents (e.g.EU,AS),DO NOT INFER OR GUESS FROM OTHER INFO,RETURN NULL IF NOT FOUND.",
        "POS": "PO Item of each items,also called as POS,No. This field represents a sequential index starting from 1, incrementing by 1 for each distinct material line item identified."
    }
    origin_abstract_pk_descriptions = {
        "shipper_name": "Shipper's name",
        "consignee_name": "consignee's Name",
        "consignee_address": "consignee's name with address",
        "invoice_number": "invoice number",
        "delivery_number": "Delivery/Item",
        "incoterm": "incoterm,also called as Incoterm,terms of delivery,Incoterm®2020,INCO terms,Delivery terms.",
        "net_weight": "total net weight of this document,can also be called as net",
        "package_number": "total package number or No. of Pieces RCP in this document",
        "total_gross_weight": "total gross weight(kg)"
    }
    origin_abstract_bl_descriptions = {
        "BL_no": "Bill of lading number",
        "shipper_name": "shipper's name",
        "consignee_name": "consignee's Name",
        "consignee_address": "consignee's name with address",
        "package_number": "total package number or No. of Pieces RCP in this document",
        "total_gross_weight": "total gross weight(kg)",
        "port_of_loading": "Port of Loading/P.O.L",
        "shipping_country": "Give the short name of country for Port of Loading/P.O.L. if port of loading is not null.Give the country short name with two characters like US,CN,DE and so on...do not give two-letter abbreviations for continents (e.g.EU,AS).Return null if port_of_loading is null",
        "incoterm": "incoterm,also called as Incoterm,terms of delivery,Incoterm®2020,INCO terms,Delivery terms.",
        "payment_term": "Prepaid or Collect,search for standalone 'Prepaid' or 'Collect' in text description. Ignore headers of columns like 'PPD','COLL','Prepaid','Collect','Total Prepaic','Total Collect'.If not found return null, do not infer by yourself",
        "DN_SN": "DN or SN No.",
        "invoice_number": "invoice numbers"
    }

    # 更改incoterm信息，分别对接口prompt和origin的prompt修改
    prompt_abstract_inv_descriptions, prompt_abstract_pk_descriptions, prompt_abstract_bl_descriptions, \
        origin_inv_abstract_descriptions, origin_abstract_pk_descriptions, origin_abstract_bl_descriptions = change_incoterm_prompt_ap(
        prompt_abstract_inv_descriptions, prompt_abstract_pk_descriptions, prompt_abstract_bl_descriptions,
        origin_inv_abstract_descriptions, origin_abstract_pk_descriptions, origin_abstract_bl_descriptions,
        incoterm_info_new_dict)

    if invExtractionLevel == "file" or not invExtractionLevel:
        item_inv = TypedDict('item_inv', {
            'order_number': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('order_number',
                                                                                            origin_item_inv_descriptions[
                                                                                                'order_number'])],
            'material_code': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('material_code',
                                                                                             origin_item_inv_descriptions[
                                                                                                 'material_code'])],
            'material_description': Annotated[
                Optional[str], None, prompt_item_inv_descriptions.get('material_description',
                                                                      origin_item_inv_descriptions[
                                                                          'material_description'])],
            'material_quantity': Annotated[
                Optional[float], None, prompt_item_inv_descriptions.get('material_quantity',
                                                                        origin_item_inv_descriptions[
                                                                            'material_quantity'])],
            'material_quantity_unit': Annotated[
                Optional[str], None, prompt_item_inv_descriptions.get('material_quantity_unit',
                                                                      origin_item_inv_descriptions[
                                                                          'material_quantity_unit'])
            ],
            'item_total_price': Annotated[
                Optional[float], None, prompt_item_inv_descriptions.get('item_total_price',
                                                                        origin_item_inv_descriptions[
                                                                            'item_total_price'])],
            'country_of_origin': Annotated[
                Optional[List[str]], None, prompt_item_inv_descriptions.get('country_of_origin',
                                                                            origin_item_inv_descriptions[
                                                                                'country_of_origin'])],
            'POS': Annotated[
                Optional[int], None, prompt_item_inv_descriptions.get('POS', origin_item_inv_descriptions['POS'])]
        })
        if invOtherCost:
            Abstract_invoice = TypedDict('Abstract_invoice', {
                'shipper_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('shipper_name',
                                                                                                    origin_inv_abstract_descriptions[
                                                                                                        'shipper_name'])],
                'consignee_name': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_name',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_name'])],
                'consignee_address': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_address',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_address'])],
                'invoice_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('invoice_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'invoice_number'])],
                'delivery_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('delivery_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'delivery_number'])],
                'incoterm': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('incoterm',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'incoterm'])],
                'total_good_value': Annotated[
                    Optional[float], None, prompt_abstract_inv_descriptions.get('total_good_value',
                                                                                origin_inv_abstract_descriptions[
                                                                                    'total_good_value'])],
                'currency': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('currency',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'currency'])],
                'net_weight': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('net_weight',
                                                                                      origin_inv_abstract_descriptions[
                                                                                          'net_weight'])],
                'net_weight_unit': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('net_weight_unit',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'net_weight_unit'])
                ],
                'gross_weight': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('gross_weight',
                                                                                      origin_inv_abstract_descriptions[
                                                                                          'gross_weight'])],
                'gross_weight_unit': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('gross_weight_unit',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'gross_weight_unit'])
                ],
                'package_number': Annotated[
                    Optional[int], None, prompt_abstract_inv_descriptions.get('package_number',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'package_number'])],
                'other_cost_positive': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('other_cost_positive',
                                                                                      None)],
                'other_cost_negative': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('other_cost_negative',
                                                                                      None)],
                'item_inv': Annotated[Optional[List[
                    item_inv]], None, "each items information(material_code,material_description,material_quantity,item_total_price,country_of_origin,POS) in invoice.MAKE SURE TO RETURN ALL ITEM IN INVOICE, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
            })

            key_inv = "shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,total_good_value,currency,net_weight,net_weight_unit,gross_weight,gross_weight_unit,package_number,other_cost_positive,other_cost_negative,item_inv"
        else:  # invOtherCost not exist
            Abstract_invoice = TypedDict('Abstract_invoice', {
                'shipper_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('shipper_name',
                                                                                                    origin_inv_abstract_descriptions[
                                                                                                        'shipper_name'])],
                'consignee_name': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_name',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_name'])],
                'consignee_address': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_address',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_address'])],
                'invoice_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('invoice_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'invoice_number'])],
                'delivery_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('delivery_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'delivery_number'])],
                'incoterm': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('incoterm',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'incoterm'])],
                'total_good_value': Annotated[
                    Optional[float], None, prompt_abstract_inv_descriptions.get('total_good_value',
                                                                                origin_inv_abstract_descriptions[
                                                                                    'total_good_value'])],
                'currency': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('currency',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'currency'])],
                'net_weight': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('net_weight',
                                                                                      origin_inv_abstract_descriptions[
                                                                                          'net_weight'])],
                'net_weight_unit': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('net_weight_unit',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'net_weight_unit'])
                ],
                'gross_weight': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('gross_weight',
                                                                                      origin_inv_abstract_descriptions[
                                                                                          'gross_weight'])],
                'gross_weight_unit': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('gross_weight_unit',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'gross_weight_unit'])
                ],
                'package_number': Annotated[
                    Optional[int], None, prompt_abstract_inv_descriptions.get('package_number',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'package_number'])],

                'item_inv': Annotated[Optional[List[
                    item_inv]], None, "each items information(material_code,material_description,material_quantity,item_total_price,country_of_origin,POS) in invoice.MAKE SURE TO RETURN ALL ITEM IN INVOICE, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
            })

            key_inv = "shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,total_good_value,currency,net_weight,net_weight_unit,gross_weight,gross_weight_unit,package_number,item_inv"
    else:  # invExtractionLevel == "material"
        item_inv = TypedDict('item_inv', {
            'order_number': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('order_number',
                                                                                            origin_item_inv_descriptions[
                                                                                                'order_number'])],
            'material_code': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('material_code',
                                                                                             origin_item_inv_descriptions[
                                                                                                 'material_code'])],
            'material_description': Annotated[
                Optional[str], None, prompt_item_inv_descriptions.get('material_description',
                                                                      origin_item_inv_descriptions[
                                                                          'material_description'])],
            'material_quantity': Annotated[
                Optional[float], None, prompt_item_inv_descriptions.get('material_quantity',
                                                                        origin_item_inv_descriptions[
                                                                            'material_quantity'])],
            'material_quantity_unit': Annotated[
                Optional[str], None, prompt_item_inv_descriptions.get('material_quantity_unit',
                                                                      origin_item_inv_descriptions[
                                                                          'material_quantity_unit'])
            ],
            'item_total_price': Annotated[
                Optional[float], None, prompt_item_inv_descriptions.get('item_total_price',
                                                                        origin_item_inv_descriptions[
                                                                            'item_total_price'])],
            'country_of_origin': Annotated[
                Optional[List[str]], None, prompt_item_inv_descriptions.get('country_of_origin',
                                                                            origin_item_inv_descriptions[
                                                                                'country_of_origin'])],
            'item_net_weight': Annotated[Optional[float], None, prompt_item_inv_descriptions.get('item_net_weight',
                                                                                                 origin_item_inv_descriptions[
                                                                                                     'item_net_weight'])],
            'item_net_weight_unit': Annotated[
                Optional[str], None, prompt_item_inv_descriptions.get('item_net_weight_unit',
                                                                      origin_item_inv_descriptions[
                                                                          'item_net_weight_unit'])
            ],
            'POS': Annotated[
                Optional[int], None, prompt_item_inv_descriptions.get('POS', origin_item_inv_descriptions['POS'])]
        })
        if invOtherCost:
            Abstract_invoice = TypedDict('Abstract_invoice', {
                'shipper_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('shipper_name',
                                                                                                    origin_inv_abstract_descriptions[
                                                                                                        'shipper_name'])],
                'consignee_name': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_name',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_name'])],
                'consignee_address': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_address',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_address'])],
                'invoice_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('invoice_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'invoice_number'])],
                'delivery_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('delivery_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'delivery_number'])],
                'incoterm': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('incoterm',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'incoterm'])],
                'total_good_value': Annotated[
                    Optional[float], None, prompt_abstract_inv_descriptions.get('total_good_value',
                                                                                origin_inv_abstract_descriptions[
                                                                                    'total_good_value'])],
                'currency': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('currency',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'currency'])],
                'gross_weight': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('gross_weight',
                                                                                      origin_inv_abstract_descriptions[
                                                                                          'gross_weight'])],
                'gross_weight_unit': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('gross_weight_unit',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'gross_weight_unit'])
                ],
                'package_number': Annotated[
                    Optional[int], None, prompt_abstract_inv_descriptions.get('package_number',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'package_number'])],
                'other_cost_positive': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('other_cost_positive',
                                                                                      None)],
                'other_cost_negative': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('other_cost_negative',
                                                                                      None)],
                'item_inv': Annotated[Optional[List[
                    item_inv]], None, "each items information(material_code,material_description,material_quantity,item_total_price,country_of_origin,item_net_weight,item_net_weight_unit,POS) in invoice.MAKE SURE TO RETURN ALL ITEM IN INVOICE, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
            })

            key_inv = "shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,total_good_value,currency,gross_weight,gross_weight_unit,package_number,other_cost_positive,other_cost_negative,item_inv"
        else:  # invOtherCost not exist
            Abstract_invoice = TypedDict('Abstract_invoice', {
                'shipper_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('shipper_name',
                                                                                                    origin_inv_abstract_descriptions[
                                                                                                        'shipper_name'])],
                'consignee_name': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_name',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_name'])],
                'consignee_address': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_address',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'consignee_address'])],
                'invoice_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('invoice_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'invoice_number'])],
                'delivery_number': Annotated[
                    Optional[List[str]], None, prompt_abstract_inv_descriptions.get('delivery_number',
                                                                                    origin_inv_abstract_descriptions[
                                                                                        'delivery_number'])],
                'incoterm': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('incoterm',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'incoterm'])],
                'total_good_value': Annotated[
                    Optional[float], None, prompt_abstract_inv_descriptions.get('total_good_value',
                                                                                origin_inv_abstract_descriptions[
                                                                                    'total_good_value'])],
                'currency': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('currency',
                                                                                                origin_inv_abstract_descriptions[
                                                                                                    'currency'])],
                'gross_weight': Annotated[
                    Optional[List[float]], None, prompt_abstract_inv_descriptions.get('gross_weight',
                                                                                      origin_inv_abstract_descriptions[
                                                                                          'gross_weight'])],
                'gross_weight_unit': Annotated[
                    Optional[str], None, prompt_abstract_inv_descriptions.get('gross_weight_unit',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'gross_weight_unit'])
                ],
                'package_number': Annotated[
                    Optional[int], None, prompt_abstract_inv_descriptions.get('package_number',
                                                                              origin_inv_abstract_descriptions[
                                                                                  'package_number'])],

                'item_inv': Annotated[Optional[List[
                    item_inv]], None, "each items information(material_code,material_description,material_quantity,item_total_price,country_of_origin,item_net_weight,item_net_weight_unit,POS) in invoice.MAKE SURE TO RETURN ALL ITEM IN INVOICE, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
            })

            key_inv = "shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,total_good_value,currency,gross_weight,gross_weight_unit,package_number,item_inv"
    # item_inv = TypedDict('item_inv', {
    #     'order_number': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('order_number',origin_item_inv_descriptions['order_number'])],
    #     'material_code': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('material_code', origin_item_inv_descriptions['material_code'])],
    #     'material_description': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('material_description', origin_item_inv_descriptions['material_description'])],
    #     'material_quantity': Annotated[Optional[int], None, prompt_item_inv_descriptions.get('material_quantity', origin_item_inv_descriptions['material_quantity'])],
    #     'material_quantity_unit': Annotated[
    #         Optional[str], None, prompt_item_inv_descriptions.get('material_quantity_unit', origin_item_inv_descriptions['material_quantity_unit'])
    #     ],
    #     'item_total_price': Annotated[Optional[float], None, prompt_item_inv_descriptions.get('item_total_price', origin_item_inv_descriptions['item_total_price'])],
    #     'country_of_origin': Annotated[Optional[str], None, prompt_item_inv_descriptions.get('country_of_origin', origin_item_inv_descriptions['country_of_origin'])],
    #     'item_net_weight': Annotated[Optional[float], None, prompt_item_inv_descriptions.get('item_net_weight', origin_item_inv_descriptions['item_net_weight'])],
    #     'item_net_weight_unit': Annotated[
    #         Optional[str], None, prompt_item_inv_descriptions.get('item_net_weight_unit', origin_item_inv_descriptions['item_net_weight_unit'])
    #     ],
    #     'POS': Annotated[Optional[int], None, prompt_item_inv_descriptions.get('POS', origin_item_inv_descriptions['POS'])]
    #     })
    # Abstract_invoice = TypedDict('Abstract_invoice', {
    #     'shipper_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('shipper_name',origin_inv_abstract_descriptions['shipper_name'])],
    #     'consignee_name': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_name',origin_inv_abstract_descriptions['consignee_name'])],
    #     'consignee_address': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('consignee_address',
    #                                                                                           origin_inv_abstract_descriptions[
    #                                                                                               'consignee_address'])],
    #     'invoice_number': Annotated[Optional[List[str]], None, prompt_abstract_inv_descriptions.get('invoice_number',origin_inv_abstract_descriptions['invoice_number'])],
    #     'delivery_number': Annotated[Optional[List[str]], None, prompt_abstract_inv_descriptions.get('delivery_number',origin_inv_abstract_descriptions['delivery_number'])],
    #     'incoterm': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('incoterm',origin_inv_abstract_descriptions['incoterm'])],
    #     'total_good_value': Annotated[Optional[float], None, prompt_abstract_inv_descriptions.get('total_good_value',origin_inv_abstract_descriptions['total_good_value'])],
    #     'currency': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('currency',origin_inv_abstract_descriptions['currency'])],
    #     'net_weight': Annotated[Optional[List[float]], None, prompt_abstract_inv_descriptions.get('net_weight',origin_inv_abstract_descriptions['net_weight'])],
    #     'net_weight_unit': Annotated[
    #         Optional[str], None, prompt_abstract_inv_descriptions.get('net_weight_unit',origin_inv_abstract_descriptions['net_weight_unit'])
    #     ],
    #     'gross_weight': Annotated[Optional[float], None, prompt_abstract_inv_descriptions.get('gross_weight',origin_inv_abstract_descriptions['gross_weight'])],
    #     'gross_weight_unit': Annotated[
    #         Optional[str], None, prompt_abstract_inv_descriptions.get('gross_weight_unit',origin_inv_abstract_descriptions['gross_weight_unit'])
    #     ],
    #     'package_number': Annotated[Optional[int], None, prompt_abstract_inv_descriptions.get('package_number',origin_inv_abstract_descriptions['package_number'])],
    #     'country_of_origin': Annotated[Optional[str], None, prompt_abstract_inv_descriptions.get('country_of_origin',
    #                                                                                          origin_inv_abstract_descriptions[
    #                                                                                              'country_of_origin'])],
    #     'item_inv': Annotated[Optional[List[item_inv]], None, "each items information(material_code,material_description,material_quantity,item_total_price,country_of_origin,item_net_weight,POS) in invoice"]
    #     })

    if plExtractionLevel == "file" or not plExtractionLevel:
        item_pk = TypedDict('item_pk', {
            'material_code': Annotated[Optional[str], None, prompt_item_pk_descriptions.get('material_code',
                                                                                            origin_item_pk_descriptions[
                                                                                                'material_code'])],
            'material_description': Annotated[
                Optional[str], None, prompt_item_pk_descriptions.get('material_description',
                                                                     origin_item_pk_descriptions[
                                                                         'material_description'])],
            'material_quantity': Annotated[
                Optional[float], None, prompt_item_pk_descriptions.get('material_quantity',
                                                                       origin_item_pk_descriptions[
                                                                           'material_quantity'])],

            'country_of_origin': Annotated[
                Optional[List[str]], None, prompt_item_pk_descriptions.get('country_of_origin',
                                                                           origin_item_pk_descriptions[
                                                                               'country_of_origin'])],
            'POS': Annotated[
                Optional[int], None, prompt_item_pk_descriptions.get('POS', origin_item_pk_descriptions['POS'])]
        })
        Abstract_pk = TypedDict('Abstract_pk', {
            'shipper_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('shipper_name',
                                                                                               origin_abstract_pk_descriptions[
                                                                                                   'shipper_name'])],
            'consignee_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_name',
                                                                                                 origin_abstract_pk_descriptions[
                                                                                                     'consignee_name'])],
            'consignee_address': Annotated[
                Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_address',
                                                                         origin_abstract_pk_descriptions[
                                                                             'consignee_address'])],
            'invoice_number': Annotated[
                Optional[List[str]], None, prompt_abstract_pk_descriptions.get('invoice_number',
                                                                               origin_abstract_pk_descriptions[
                                                                                   'invoice_number'])],
            'delivery_number': Annotated[
                Optional[List[str]], None, prompt_abstract_pk_descriptions.get('delivery_number',
                                                                               origin_abstract_pk_descriptions[
                                                                                   'delivery_number'])],
            'incoterm': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('incoterm',
                                                                                           origin_abstract_pk_descriptions[
                                                                                               'incoterm'])],
            'net_weight': Annotated[Optional[float], None, prompt_abstract_pk_descriptions.get('net_weight',
                                                                                               origin_abstract_pk_descriptions[
                                                                                                   'net_weight'])],
            'package_number': Annotated[Optional[int], None, prompt_abstract_pk_descriptions.get('package_number',
                                                                                                 origin_abstract_pk_descriptions[
                                                                                                     'package_number'])],

            'total_gross_weight': Annotated[
                Optional[float], None, prompt_abstract_pk_descriptions.get('total_gross_weight',
                                                                           origin_abstract_pk_descriptions[
                                                                               'total_gross_weight'])],
            'item_pk': Annotated[Optional[List[
                item_pk]], None, "each items information(material_code,material_description,material_quantity,country_of_origin,POS) in packing list.MAKE SURE TO RETURN ALL ITEM IN PACKING LIST, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
        }
                                )
        key_pk = "shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,net_weight,package_number,total_gross_weight,item_pk"
    else:  # plExtractionLevel == "material"
        item_pk = TypedDict('item_pk', {
            'material_code': Annotated[Optional[str], None, prompt_item_pk_descriptions.get('material_code',
                                                                                            origin_item_pk_descriptions[
                                                                                                'material_code'])],
            'material_description': Annotated[
                Optional[str], None, prompt_item_pk_descriptions.get('material_description',
                                                                     origin_item_pk_descriptions[
                                                                         'material_description'])],
            'material_quantity': Annotated[
                Optional[float], None, prompt_item_pk_descriptions.get('material_quantity',
                                                                       origin_item_pk_descriptions[
                                                                           'material_quantity'])],
            'item_net_weight': Annotated[Optional[float], None, prompt_item_pk_descriptions.get('item_net_weight',
                                                                                                origin_item_pk_descriptions[
                                                                                                    'item_net_weight'])],
            'country_of_origin': Annotated[
                Optional[List[str]], None, prompt_item_pk_descriptions.get('country_of_origin',
                                                                           origin_item_pk_descriptions[
                                                                               'country_of_origin'])],
            'POS': Annotated[
                Optional[int], None, prompt_item_pk_descriptions.get('POS', origin_item_pk_descriptions['POS'])]
        })
        Abstract_pk = TypedDict('Abstract_pk', {
            'shipper_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('shipper_name',
                                                                                               origin_abstract_pk_descriptions[
                                                                                                   'shipper_name'])],
            'consignee_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_name',
                                                                                                 origin_abstract_pk_descriptions[
                                                                                                     'consignee_name'])],
            'consignee_address': Annotated[
                Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_address',
                                                                         origin_abstract_pk_descriptions[
                                                                             'consignee_address'])],
            'invoice_number': Annotated[
                Optional[List[str]], None, prompt_abstract_pk_descriptions.get('invoice_number',
                                                                               origin_abstract_pk_descriptions[
                                                                                   'invoice_number'])],
            'delivery_number': Annotated[
                Optional[List[str]], None, prompt_abstract_pk_descriptions.get('delivery_number',
                                                                               origin_abstract_pk_descriptions[
                                                                                   'delivery_number'])],
            'incoterm': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('incoterm',
                                                                                           origin_abstract_pk_descriptions[
                                                                                               'incoterm'])],

            'package_number': Annotated[Optional[int], None, prompt_abstract_pk_descriptions.get('package_number',
                                                                                                 origin_abstract_pk_descriptions[
                                                                                                     'package_number'])],
            'total_gross_weight': Annotated[
                Optional[float], None, prompt_abstract_pk_descriptions.get('total_gross_weight',
                                                                           origin_abstract_pk_descriptions[
                                                                               'total_gross_weight'])],
            'item_pk': Annotated[Optional[List[
                item_pk]], None, "each items information(material_code,material_description,material_quantity,item_net_weight,country_of_origin,POS) in packing list.MAKE SURE TO RETURN ALL ITEM IN PACKING LIST, DO NOT OMIT ANY ITEM. CHECK THE TOTAL ITEM NUMBER AND THE QUANTITY OF EACH ITEM TO MAKE SURE ALL ITEMS ARE RETURNED."]
        }
                                )
        key_pk = "shipper_name,consignee_name,consignee_address,invoice_number,delivery_number,incoterm,package_number,total_gross_weight,item_pk"

    # item_pk = TypedDict('item_pk', {
    #     'material_code': Annotated[Optional[str], None, prompt_item_pk_descriptions.get('material_code', origin_item_pk_descriptions['material_code'])],
    #     'material_description': Annotated[Optional[str], None, prompt_item_pk_descriptions.get('material_description', origin_item_pk_descriptions['material_description'])],
    #     'material_quantity': Annotated[Optional[int], None, prompt_item_pk_descriptions.get('material_quantity', origin_item_pk_descriptions['material_quantity'])],
    #     'item_net_weight': Annotated[Optional[float], None, prompt_item_pk_descriptions.get('item_net_weight', origin_item_pk_descriptions['item_net_weight'])],
    #     'country_of_origin': Annotated[Optional[str], None, prompt_item_pk_descriptions.get('country_of_origin', origin_item_pk_descriptions['country_of_origin'])]
    # })
    # Abstract_pk = TypedDict('Abstract_pk', {
    #     'shipper_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('shipper_name',origin_abstract_pk_descriptions['shipper_name'])],
    #     'consignee_name': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_name',origin_abstract_pk_descriptions['consignee_name'])],
    #     'consignee_address': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('consignee_address',
    #                                                                                          origin_abstract_pk_descriptions[
    #                                                                                              'consignee_address'])],
    #     'invoice_number': Annotated[Optional[List[str]], None, prompt_abstract_pk_descriptions.get('invoice_number',origin_abstract_pk_descriptions['invoice_number'])],
    #     'delivery_number': Annotated[Optional[List[str]], None, prompt_abstract_pk_descriptions.get('delivery_number',origin_abstract_pk_descriptions['delivery_number'])],
    #     'incoterm': Annotated[Optional[str], None, prompt_abstract_pk_descriptions.get('incoterm',origin_abstract_pk_descriptions['incoterm'])],
    #     'net_weight': Annotated[Optional[float], None, prompt_abstract_pk_descriptions.get('net_weight',origin_abstract_pk_descriptions['net_weight'])],
    #     'package_number': Annotated[Optional[int], None, prompt_abstract_pk_descriptions.get('package_number',origin_abstract_pk_descriptions['package_number'])],
    #     'total_gross_weight': Annotated[Optional[float], None, prompt_abstract_pk_descriptions.get('total_gross_weight',origin_abstract_pk_descriptions['total_gross_weight'])],
    #     'country_of_origin': Annotated[
    #         Optional[str], None, prompt_abstract_pk_descriptions.get('country_of_origin',
    #                                                                   origin_abstract_pk_descriptions[
    #                                                                       'country_of_origin'])],
    #     'item_pk': Annotated[Optional[List[item_pk]], None, "each items information(material_code,material_description,material_quantity,item_net_weight,country_of_origin) in packing list"]
    # }
    # )

    Abstract_bl = TypedDict('Abstract_bl', {
        'BL_no': Annotated[
            Optional[str], None, prompt_abstract_bl_descriptions.get('BL_no',
                                                                     origin_abstract_bl_descriptions['BL_no'])],
        'shipper_name': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('shipper_name',
                                                                                           origin_abstract_bl_descriptions[
                                                                                               'shipper_name'])],
        'consignee_name': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('consignee_name',
                                                                                             origin_abstract_bl_descriptions[
                                                                                                 'consignee_name'])],
        'consignee_address': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('consignee_address',
                                                                                                origin_abstract_bl_descriptions[
                                                                                                    'consignee_address'])],
        'package_number': Annotated[Optional[int], None, prompt_abstract_bl_descriptions.get('package_number',
                                                                                             origin_abstract_bl_descriptions[
                                                                                                 'package_number'])],
        # 'package_number_reason': Annotated[Optional[str], None, 'why you give this package number as answer'],
        'total_gross_weight': Annotated[
            Optional[float], None, prompt_abstract_bl_descriptions.get('total_gross_weight',
                                                                       origin_abstract_bl_descriptions[
                                                                           'total_gross_weight'])],
        'port_of_loading': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('port_of_loading',
                                                                                              origin_abstract_bl_descriptions[
                                                                                                  'port_of_loading'])],

        'shipping_country': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('shipping_country',
                                                                                               origin_abstract_bl_descriptions[
                                                                                                   'shipping_country'])],

        'incoterm': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('incoterm',
                                                                                       origin_abstract_bl_descriptions[
                                                                                           'incoterm'])],
        'payment_term': Annotated[Optional[str], None, prompt_abstract_bl_descriptions.get('payment_term',
                                                                                           origin_abstract_bl_descriptions[
                                                                                               'payment_term'])],
        'DN_SN': Annotated[Optional[List[str]], None, prompt_abstract_bl_descriptions.get('DN_SN',
                                                                                          origin_abstract_bl_descriptions[
                                                                                              'DN_SN'])],
        'invoice_number': Annotated[Optional[List[str]], None, prompt_abstract_bl_descriptions.get('invoice_number',
                                                                                                   origin_abstract_bl_descriptions[
                                                                                                       'invoice_number'])]
    }
                            )

    # 此处Abstract_mbl并没有动态赋值，也不涉及incoterm的重定义
    Abstract_mbl = TypedDict('Abstract_mbl', {
        'BL_no': Annotated[
            Optional[str], None, "Bill of lading number or sea way bill number"],
        'package_number': Annotated[
            Optional[int], None, "total package number or No. of Pieces RCP in this document"],
        'total_gross_weight': Annotated[Optional[float], None, "total gross weight(kg)"]
    }
                             )

    logger.info(
        f"Abstract_pre_CN created with supplier: {supplier}, item_inv: {item_inv}, Abstract_invoice: {Abstract_invoice}, "
        f"item_pk: {item_pk}, Abstract_pk: {Abstract_pk}, Abstract_bl: {Abstract_bl}, Abstract_mbl: {Abstract_mbl}")

    # class Abstract_pre_CN(TypedDict):
    #     """Always use this tool to structure your response to the user."""
    #     docu_type: Annotated[
    #         Optional[
    #             str], None, ("What kind of document is it, the answer has 5 option:1.If it is invoice, give Commercial Invoice; "
    #                          "2.if it is packing list or delivery note, give packing list; 3.if it is bill of lading, Air waybill, or Sea Waybill, consignee is NOT related to schaeffler or EWELLIX or GE Hangwei Medical Systems or CRRC Changchun Railway or CRRC Yongji Electric Co., Ltd or Powertec Holding Limited or Comet Enterprise Corp. or Hota Industrial MFG. Co., Ltd or HongKong Jinbore International Group Co., Ltd. or DALIAN WORLD MACHINERY & ELECTRIC CO.,LTD, give MBL; "
    #                          "4.if it is bill of lading, Air waybill, or Sea Waybill, or consignment note,consignee is related to schaeffler or EWELLIX or GE Hangwei Medical Systems or CRRC Changchun Railway or CRRC Yongji Electric Co., Ltd or Powertec Holding Limited or Comet Enterprise Corp. or Hota Industrial MFG. Co., Ltd or HongKong Jinbore International Group Co., Ltd. or DALIAN WORLD MACHINERY & ELECTRIC CO.,LTD, give bill of lading."
    #                          "5.if it is none of above, give Others. ")
    #     ]
    #
    #
    #     unique_number: Annotated[
    #         Optional[
    #             str], None, "If document is invoice,packing list, the answer is ‘invoice number’. If document is bill of lading or Air waybill,the answer is bill of lading or Air waybill number. Do not include spaces in the answer"
    #     ]
    # reason: Annotated[
    #     Optional[str], None, "give the reason why the document type is given"
    # ]

    # abstract_invoice: Annotated[
    #     Optional[list[
    #         Abstract_invoice]], None, f"The abstract of the document, output in dict format, depending on docu_type. If it is not Commercial Invoice, then output None. If it is Commercial Invoice, the key is {key_inv}"
    # ]
    # abstract_pk: Annotated[
    #     Optional[list[
    #         Abstract_pk]], None, f"The abstract of the document, output in dict format, depending on docu_type. If it is not packing list, then output None. If it is packing list, the key is {key_pk}."
    # ]
    # abstract_bl: Annotated[
    #     Optional[list[
    #         Abstract_bl]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not bill of lading or Air waybill, then output None.If it is bill of lading or Air waybill, the key is BL_no,shipper_name,consignee_name,consignee_address,package_number,total_gross_weight,port_of_loading,shipping_country,incoterm,payment_term,DN_SN,invoice_number"
    # ]
    # abstract_mbl: Annotated[
    #     Optional[list[
    #         Abstract_mbl]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not MBL, then output None.If it is MBL, the key is BL_no,total_gross_weight，package_number"
    # ]
    return Abstract_invoice, Abstract_pk, Abstract_bl, Abstract_mbl, supplier_version, invExtractionLevel, plExtractionLevel


def change_incoterm_prompt_ap(prompt_abstract_inv_descriptions: dict, prompt_abstract_pk_descriptions: dict,
                              prompt_abstract_bl_descriptions: dict,
                              origin_inv_abstract_descriptions: dict, origin_abstract_pk_descriptions: dict,
                              origin_abstract_bl_descriptions: dict,
                              incoterm_info_new_dict: dict):
    # 更改prompt中涉及到incoterm的部分
    if incoterm_info_new_dict:
        incoterm_terms = ','.join(str(key) for key in incoterm_info_new_dict.keys())
        incoterm_comment = [f", if the incoterm shows {value}, then give {key}" for key, value in
                            incoterm_info_new_dict.items() if value]
        incoterm_add_prompt = f"Identify the Incoterm from the document. Choose strictly from the following allowed values: {incoterm_terms}{' '.join(incoterm_comment)}. IF NO MATCHING VALUE IS FOUND,MUST RETURN NULL！DO NOT INFER!"
        prompt_abstract_inv_descriptions['incoterm'] = prompt_abstract_inv_descriptions.get('incoterm',
                                                                                            '') + "." + incoterm_add_prompt
        prompt_abstract_pk_descriptions['incoterm'] = prompt_abstract_pk_descriptions.get('incoterm',
                                                                                          '') + "." + incoterm_add_prompt
        prompt_abstract_bl_descriptions['incoterm'] = prompt_abstract_bl_descriptions.get('incoterm',
                                                                                          '') + "." + incoterm_add_prompt
        origin_inv_abstract_descriptions['incoterm'] = origin_inv_abstract_descriptions.get('incoterm',
                                                                                            '') + "." + incoterm_add_prompt
        origin_abstract_pk_descriptions['incoterm'] = origin_abstract_pk_descriptions.get('incoterm',
                                                                                          '') + "." + incoterm_add_prompt
        origin_abstract_bl_descriptions['incoterm'] = origin_abstract_bl_descriptions.get('incoterm',
                                                                                          '') + "." + incoterm_add_prompt
    return prompt_abstract_inv_descriptions, prompt_abstract_pk_descriptions, prompt_abstract_bl_descriptions, \
        origin_inv_abstract_descriptions, origin_abstract_pk_descriptions, origin_abstract_bl_descriptions


class item_inv(TypedDict):
    "structure of each items in invoice"
    material_code:Annotated[
        Optional[str], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number,article no"
    ]
    material_description: Annotated[
        Optional[str], None, ("description of each items,do not give other numbers,most time combination of character and number")
    ]
    material_quantity: Annotated[
        Optional[int], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty,Order quantity"
    ]
    PO_number: Annotated[
        Optional[str], None, "order number of each items,also called as Order number,order no.,your PO,PO#,Purchase order number,Purchase order no.,your number,Customer PO number"
    ]
    item_total_price: Annotated[
        Optional[float], None, "total net price of each items,also called as Amount,total,total price,Value"
    ]
    # 修改过，以前是unit_price
class Abstract_invoice(TypedDict):
    """structure of invoice。the key is invoice number, delivery note, supplier, net weight of each items, total net weight, net price of each items, Total amount//total//total price//total Value, country of origin, order number, quantity, part number,drawing number,incoterm,gross weight，shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    seller_name: Annotated[
        Optional[str], None, "Seller's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's Name"
    ]
    invoice_number: Annotated[
        Optional[List[str]], None, "invoice number"
    ]
    delivery_number: Annotated[
        Optional[List[str]], None, "delivery note number,also called as Delivery note,Delivery No.,Delivery number"
    ]
    incoterm: Annotated[
        Optional[str], None, "incoterm,also called as Incoterm,terms of delivery,Incoterm®2020,INCO terms,Delivery terms,Delivery conditions"
    ]

    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]

    total_good_value: Annotated[
        Optional[float], None, "Total price of this invoice, can also be called as total,total amount,total Value"
    ]
    item_inv: Annotated[
        Optional[List[item_inv]], None, "each items information(material_code,material_description,material_quantity,PO_number,item_total_price) in invoice"
    ]


class item_pk(TypedDict):
    """structure of each items in packing list:material_code,material_description,material_quantity,PO_number"""
    material_code: Annotated[
        Optional[
            str], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number,article no"
    ]
    material_description: Annotated[
        Optional[str], None, (
            "description of each items,do not give other numbers,most time combination of character and number")
    ]
    material_quantity: Annotated[
        Optional[int], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty,Order quantity"
    ]
    PO_number: Annotated[
        Optional[
            str], None, "order number of each items,also called as Order number,order no.,your PO,PO#,Purchase order number,Purchase order no.,your number,Customer PO number"
    ]


class Abstract_pk(TypedDict):
    """structure of packing list"""
    """delivery note，country of origin，order number，quantity，part number,drawing number,incoterm,net weight,gross weight，shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    seller_name: Annotated[
        Optional[str], None, "Seller's name"
    ]
    consignee_name: Annotated[
        Optional[str], None, "consignee's Name"
    ]
    invoice_number: Annotated[
        Optional[List[str]], None, "invoice number"
    ]
    delivery_number: Annotated[
        Optional[List[str]], None, "delivery note number,also called as Delivery note,Delivery No.,Delivery number"
    ]
    # material_code: Annotated[
    #     Optional[List[
    #         str]], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number"
    # ]
    # material_description: Annotated[
    #     Optional[List[
    #         str]], None, "description of each items,do not give other numbers,most time combination of character and number"
    # ]
    # material_quantity: Annotated[
    #     Optional[List[int]], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty"
    # ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]

    item_pk: Annotated[
        Optional[List[
            item_pk]], None, "each items information(material_code,material_description,material_quantity,PO_number) in packing list"
    ]

class Abstract_bl(TypedDict):
    """structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    shipper_name: Annotated[
        Optional[str], None, "shipper's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's name"
    ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]
    departure_date: Annotated[
        Optional[str], None, "Date of Issue/ Departure Date"
    ]
    vessel_name: Annotated[
        Optional[str], None, "Vessel Name/Vessel"
    ]
    port_of_loading: Annotated[
        Optional[str], None, "Port of Loading/P.O.L"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
class Abstract_AN(TypedDict):
    """Arrival Notice structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    shipper_name: Annotated[
        Optional[str], None, "shipper's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's name"
    ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]
    # departure_date: Annotated[
    #     Optional[str], None, "Date of Issue/ Departure Date"
    # ]
    vessel_name: Annotated[
        Optional[str], None, "Vessel Name/Vessel"
    ]
    port_of_loading: Annotated[
        Optional[str], None, "Port of Loading/P.O.L"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
class Abstract_FI(TypedDict):
    """Fright Invoice structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    shipper_name: Annotated[
        Optional[str], None, "shipper's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's name"
    ]
    # commodity_name: Annotated[
    #     Optional[str], None, "commodity name"
    # ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]
    # departure_date: Annotated[
    #     Optional[str], None, "Date of Issue/ Departure Date"
    # ]
    # vessel_name: Annotated[
    #     Optional[str], None, "Vessel Name/Vessel"
    # ]
    port_of_loading: Annotated[
        Optional[str], None, "Port of Loading/P.O.L"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
    transportation_cost: Annotated[
        Optional[float], None, "Transportation Cost,also called as CHARGE (VND)"
    ]

# class item_co(TypedDict):
#     """structure of each items in Certification of Origin:material_code,material_description,material_quantity,PO_number"""
#     # material_code:Annotated[
#     #     Optional[str], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number"
#     # ]
#     # material_description: Annotated[
#     #     Optional[str], None, ("description of each items,do not give other numbers,most time combination of character and number")
#     # ]
#     material_quantity: Annotated[
#         Optional[int], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty"
#     ]
#     # PO_number: Annotated[
#     #     Optional[List[str]], None, "order number of each items,also called as Order number,order no.,your PO,PO#,Purchase order number,Purchase order no.,your number,Customer PO number"
#     # ]

class Abstract_CO(TypedDict):
    """Certification of Origin structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    seller_name: Annotated[
        Optional[str], None, "Good  Consigned from"
    ]
    consignee_name : Annotated[
        Optional[str], None, "Good  Consigned to"
    ]
    invoice_number: Annotated[
        Optional[List[str]], None, "invoice number"
    ]
    invoice_date: Annotated[
        Optional[List[str]], None, "Date of Invoice"
    ]
    material_quantity: Annotated[
        Optional[List[int]], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty,Order quantity"
    ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    departure_date: Annotated[
        Optional[str], None, "Date of Issue/ Departure Date"
    ]
    vessel_name: Annotated[
        Optional[str], None, "Vessel Name/Vessel"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
    FOB_value: Annotated[
        Optional[float], None, "FOB Value"
    ]
    # item_co: Annotated[
    #     Optional[List[item_co]], None, "each items information(material_quantity) in Certification of Origin"
    # ]


# class Abstract_pre_AP(TypedDict):
#     """Always use this tool to structure your response to the user."""
#     docu_type: Annotated[
#         Optional[
#             str], None, "What kind of document is it, Commercial Invoice, packing list, bill of lading,Arrival Notice,Freight Invoice ,Certification of Origin？Or Others？"
#     ]
# 
#     unique_number: Annotated[
#         Optional[
#             str], None, "If document is invoice,packing list or Certification of Origin, the answer is ‘invoice number’. If document is bill of lading,Arrival Notice,Freight Invoice,the answer is bill of lading number. If it is other document, the answer is a unique number to represent the document.Do not include spaces in the answer"
#     ]
# 
#     abstract_invoice: Annotated[
#         Optional[list[
#             Abstract_invoice]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Commercial Invoice, then output None. If it is Commercial Invoice, the key is Seller name,Consignee Name,Invoice number,Incoterm,Commodity Name,Total Good Value,item_inv"
#     ]
#     abstract_pk: Annotated[
#         Optional[list[
#             Abstract_pk]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not packing list, then output None. If it is packing list, the key is  Seller name,Consignee Name,Invoice number,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),item_pk"
#     ]
#     abstract_bl: Annotated[
#         Optional[list[
#             Abstract_bl]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not bill of lading, then output None.If it is bill of lading, the key is Shipper Name,Consignee Name,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),Bill of Lading no,Date of Issue/ Departure Date,Vessel Name/Vessel,Port of Loading/P.O.L,Port of Discharge/P.O.D."
#     ]
#     abstract_AN: Annotated[
#         Optional[list[
#             Abstract_AN]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Arrival Notice, then output None.If it is Arrival Notice, the key is Shipper Name,Consignee Name,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),Bill of Lading no,Vessel Name/Vessel,Port of Loading/P.O.L,Port of Discharge/P.O.D."
#     ]
#     abstract_FI: Annotated[
#         Optional[list[
#             Abstract_FI]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Freight Invoice,then output None.If it is Freight Invoice, the key is Shipper Name,Consignee Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),Bill of Lading no,Port of Loading/P.O.L,Port of Discharge/P.O.D.,Transportation Cost"
#     ]
#     abstract_CO: Annotated[
#         Optional[list[
#             Abstract_CO]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Certification of Origin, then output None. If it is Certification of Origin, the key is  Seller name,Consignee Name,Invoice number,Date of Invoice,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Date of Issue/ Departure Date,Vessel Name/Vessel,Port of Discharge/P.O.D,FOB Value,item_co."
#     ]


