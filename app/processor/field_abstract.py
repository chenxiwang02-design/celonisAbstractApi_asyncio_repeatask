from app.graph.openai import llm
from app.graph.structured_prompt import Abstract_pre
from collections import defaultdict

structured_llm_pre = llm.with_structured_output(Abstract_pre)

ocr_dict = defaultdict(list) # 用于存放文件名,分块后的ocr内容
abstract_dict = defaultdict(dict) # 用于存放文件名,分块后的abstract内容

def flatten_lists(ori_ocr_content_all, ori_page_list,ori_file_list)->Tuple[List[Any], List[Any], List[Any]]:
    """将分块后的多层嵌套列表展平成单层列表"""
    ocr_flattened = []
    page_flattened = []
    file_flattened = []
    for ocr_sublist1, page_list1,file_list1 in zip(ori_ocr_content_all, ori_page_list,ori_file_list):#[[['ocr_page1','ocr_page2'],['ocr_page3','ocr_page4','ocr_page5']],[[ocr_page1],[ocr_page2,ocr_page3]]]
        for ocr_sublist2, page_sublist2 in zip(ocr_sublist1, page_list1):
            ocr_flattened.append(ocr_sublist2)#[['ocr_page1','ocr_page2'],['ocr_page3','ocr_page4','ocr_page5'],[ocr_page1],[ocr_page2,ocr_page3]]
            page_flattened.append(page_sublist2)
            file_flattened.append(file_list1)
    return ocr_flattened, page_flattened,file_flattened

def get_abstract(ori_ocr_content_all, ori_page_list,ori_file_list):
    """对分块后的ocr文件内容进行gpt摘要，取文件名，文件类，放入字典ocr_dict,abstract_dict"""
    ocr_flattened, page_flattened,file_flattened = flatten_lists(ori_ocr_content_all, ori_page_list,ori_file_list)

    ocr_dict = defaultdict(list)  # 用于存放文件名,分块后的ocr内容
    abstract_dict = defaultdict(dict)  # 用于存放文件名,分块后的abstract内容
    i = 0
    for ocr_content_truncate,pagerange,file in zip(ocr_flattened,page_flattened,file_flattened): # [['ocr_page1','ocr_page2'],['ocr_page3','ocr_page4','ocr_page5'],[ocr_page1],[ocr_page2,ocr_page3]]

        i+= 1
        input = "Answer the following question. "+"Make sure to return a JSON blob with keys 'docu_type','unique_number','abstract_invoice','abstract_pk','abstract_bl','abstract_AN','abstract_FI','abstract_CO'.\\n\\n"+str(ocr_content_truncate)
        pre_answer = structured_llm_pre.invoke(input)
        # docu_type = pre_answer.docu_type
        # unique_number = pre_answer.unique_number
        # abstract = pre_answer.abstract
        docu_type = pre_answer['docu_type']
        unique_number = pre_answer['unique_number']
        abstract_invoice = pre_answer['abstract_invoice']
        abstract_pk = pre_answer['abstract_pk']
        abstract_bl = pre_answer['abstract_bl']
        abstract_AN = pre_answer['abstract_AN']
        abstract_FI = pre_answer['abstract_FI']
        abstract_CO = pre_answer['abstract_CO']
        print('+++++++++++++++++++++++++++++++++++++++++++++第{}份摘要++++++++++++++++++++++++++++++++++++++++++++++'.format(i))
        print(docu_type)
        print(unique_number)
        print(abstract_invoice)
        print(abstract_pk)
        print(abstract_bl)
        print(abstract_AN)
        print(abstract_FI)
        print(abstract_CO)

        if len(ocr_content_truncate) > 0: # 如果分块后的内容不为空
            # file_name = file_list[ocr_content_all.index(ocr_content_truncate)][0] # 获取文件名
            # file_class = file_name.split('\\')[-1].split('_')[0] # 获取文件类
            file_name = docu_type+'_'+unique_number
            ocr_dict[file_name] = ocr_content_truncate # 将文件名和分块后的ocr内容放入字典
            if docu_type =='Commercial Invoice':
                abstract_dict[file_name]['abstract'] = abstract_invoice # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
            elif docu_type =='packing list':
                abstract_dict[file_name]['abstract'] = abstract_pk # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
            elif docu_type =='bill of lading':
                abstract_dict[file_name]['abstract'] = abstract_bl # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
            elif docu_type =='Arrival Notice':
                abstract_dict[file_name]['abstract'] = abstract_AN # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
            elif docu_type =='Freight Invoice':
                abstract_dict[file_name]['abstract'] = abstract_FI # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
            elif docu_type =='Certification of Origin':
                abstract_dict[file_name]['abstract'] = abstract_CO # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
            elif docu_type =='Others':
                abstract_dict[file_name]['abstract'] = [] # 将文件名和分块后的abstract内容放入字典
                abstract_dict[file_name]['ori_file'] = file # 将文件名和分块后属于的原始file名字放入字典
                abstract_dict[file_name]['ori_page'] = pagerange # 将文件名和分块后属于的原始file中的页码放入字典
    return ocr_dict, abstract_dict