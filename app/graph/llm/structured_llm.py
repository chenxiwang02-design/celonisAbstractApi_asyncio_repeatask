from .openai import llm
from graph.prompt.structured_prompt_regroup import ResponseFormatter_page
from graph.prompt.structured_prompt_AP import Abstract_pre_AP,create_dynamic_abstract_co_ap, create_dynamic_abstract_pre_ap, Abstract_AN, Abstract_FI
from graph.prompt.structured_prompt_CN import create_dynamic_abstract_pre_cn, Abstract_pre_CN, create_dynamic_abstract_co_cn
from graph.prompt.structured_prompt_supplier import ResponseFormatter_supplier,ResponseFormatter_supplier_shortname,get_response_formatter_consignee,ResponseFormatter_country_form
from graph.prompt.structured_prompt_supplier_ap import ResponseFormatter_supplier_shortname_AP,ResponseFormatter_carrier,ResponseFormatter_carrier_shortname


structured_page_llm = llm.with_structured_output(ResponseFormatter_page,include_raw=False)
structured_abstract_AP_llm = llm.with_structured_output(Abstract_pre_AP)
structured_supplier_llm = llm.with_structured_output(ResponseFormatter_supplier)
structured_supplier_shortname_AP_llm = llm.with_structured_output(ResponseFormatter_supplier_shortname_AP)
structured_supplier_shortname_llm = llm.with_structured_output(ResponseFormatter_supplier_shortname)
structured_country_form_llm = llm.with_structured_output(ResponseFormatter_country_form) # 先用供应商短名的格式，后续如果需要区分国家产地证再改一个新的格式
# structured_country_form_AP_llm = llm.with_structured_output(ResponseFormatter_country_form_AP) # 先用供应商短名的格式，后续如果需要区分国家产地证再改一个新的格式
structured_abstract_AN_AP_llm = llm.with_structured_output(Abstract_AN)
structured_abstract_FI_AP_llm = llm.with_structured_output(Abstract_FI)
structured_carrier_llm = llm.with_structured_output(ResponseFormatter_carrier)
structured_carrier_shortname_llm = llm.with_structured_output(ResponseFormatter_carrier_shortname)

# async def get_structured_abstract_CN_llm(url: str, supplier_shortname: str):
#     Abstract_pre_CN,Abstract_invoice,Abstract_pk,Abstract_bl,Abstract_mbl,consignee_info_new,supplier_version,invExtractionLevel,plExtractionLevel = await create_dynamic_abstract_pre_cn(url, supplier_shortname)
#     structured_abstract_CN_llm = llm.with_structured_output(Abstract_pre_CN)
#     structured_inv_abstract_CN_llm = llm.with_structured_output(Abstract_invoice)
#     structured_pk_abstract_CN_llm = llm.with_structured_output(Abstract_pk)
#     structured_bl_abstract_CN_llm = llm.with_structured_output(Abstract_bl)
#     structured_mbl_abstract_CN_llm = llm.with_structured_output(Abstract_mbl)
#     return structured_abstract_CN_llm,structured_inv_abstract_CN_llm,structured_pk_abstract_CN_llm,\
#     structured_bl_abstract_CN_llm,structured_mbl_abstract_CN_llm,consignee_info_new,supplier_version,invExtractionLevel,plExtractionLevel
def get_structured_document_type_CN_llm():
    structured_abstract_CN_llm = llm.with_structured_output(Abstract_pre_CN)
    return structured_abstract_CN_llm # 需要修改对应的prompt给文件分类

def get_structured_document_type_AP_llm():
    structured_abstract_AP_llm = llm.with_structured_output(Abstract_pre_AP)
    return structured_abstract_AP_llm # 需要修改对应的prompt给文件分类

async def get_structured_abstract_co_CN_llm(url: str, country_form: str):
    Abstract_co,prompt_version = await create_dynamic_abstract_co_cn(url,country_form)
    structured_abstract_co_CN_llm = llm.with_structured_output(Abstract_co)
    return structured_abstract_co_CN_llm, prompt_version
async def get_structured_abstract_co_AP_llm(url_ap: str, country_form: str):
    Abstract_co,prompt_version = await create_dynamic_abstract_co_ap(url_ap,country_form)
    structured_abstract_co_AP_llm = llm.with_structured_output(Abstract_co)
    return structured_abstract_co_AP_llm, prompt_version


async def get_structured_abstract_CN_llm(url: str, supplier_shortname: str):
    Abstract_invoice,Abstract_pk,Abstract_bl,Abstract_mbl,supplier_version,invExtractionLevel,plExtractionLevel = await create_dynamic_abstract_pre_cn(url, supplier_shortname)
    # structured_abstract_CN_llm = llm.with_structured_output(Abstract_pre_CN)
    structured_inv_abstract_CN_llm = llm.with_structured_output(Abstract_invoice)
    structured_pk_abstract_CN_llm = llm.with_structured_output(Abstract_pk)
    structured_bl_abstract_CN_llm = llm.with_structured_output(Abstract_bl)
    structured_mbl_abstract_CN_llm = llm.with_structured_output(Abstract_mbl)
    return structured_inv_abstract_CN_llm,structured_pk_abstract_CN_llm,\
    structured_bl_abstract_CN_llm,structured_mbl_abstract_CN_llm,supplier_version,invExtractionLevel,plExtractionLevel
async def get_structured_abstract_AP_llm(url: str, supplier_shortname: str):
    # 此函数待修改，等产地证做出来，完善了中国区的整体提示词路由逻辑，再改AP的

    Abstract_invoice, Abstract_pk, Abstract_bl, Abstract_mbl, supplier_version, invExtractionLevel, plExtractionLevel = await create_dynamic_abstract_pre_ap(url, supplier_shortname)
    # structured_abstract_CN_llm = llm.with_structured_output(Abstract_pre_CN)
    structured_inv_abstract_AP_llm = llm.with_structured_output(Abstract_invoice)
    structured_pk_abstract_AP_llm = llm.with_structured_output(Abstract_pk)
    structured_bl_abstract_AP_llm = llm.with_structured_output(Abstract_bl)
    structured_mbl_abstract_AP_llm = llm.with_structured_output(Abstract_mbl)
    return structured_inv_abstract_AP_llm,structured_pk_abstract_AP_llm,\
    structured_bl_abstract_AP_llm,structured_mbl_abstract_AP_llm,supplier_version,invExtractionLevel,plExtractionLevel

def get_structured_consignee_llm(consignee_name: str,consignee_address: str):
    ResponseFormatter_consignee = get_response_formatter_consignee(consignee_name,consignee_address)
    structured_consignee_llm = llm.with_structured_output(ResponseFormatter_consignee)
    return structured_consignee_llm






