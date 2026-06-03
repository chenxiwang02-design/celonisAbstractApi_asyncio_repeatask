import json
from typing import Any, Dict, List
import uuid
import asyncio
from redis.asyncio import Redis

def convert_dict_to_json(pre_answer):
  """
  Converts a dictionary to a JSON string.  Handles None values gracefully.

  Args:
    pre_answer: The dictionary to convert.  Expected to have keys:
      'docu_type', 'unique_number', 'abstract_invoice', 'abstract_pk',
      'abstract_bl', 'abstract_AN', 'abstract_FI', 'abstract_CO'

  Returns:
    A JSON string representation of the dictionary.  Returns None if an error occurs.
  """
  try:
    # Create a copy to avoid modifying the original dictionary.  This is important
    # if the dictionary is used elsewhere.
    data = pre_answer.copy()

    # # Convert None values to null (JSON representation of None)
    # for key, value in data.items():
    #   if value is None:
    #     data[key] = None  # Explicitly set to None for json.dumps to handle

    # Convert the dictionary to a JSON string
    json_string = json.dumps(data, indent=2, ensure_ascii=False)  # indent for readability, ensure_ascii to handle unicode

    return json_string

  except Exception as e:
    print(f"Error converting to JSON: {e}")
    return None  # Or raise the exception, depending on how you want to handle errors

def reshape_list(one_level_list: List[Any], two_level_list: List[List[Any]]) -> List[List[Any]]:
    """将一层列表的元素按照二层列表的结构改写。

    Args:
        one_level_list: 一层列表。
        two_level_list: 二层列表，用于指定结构。

    Returns:
        一个新的二层列表，其中包含来自 one_level_list 的元素，并按照 two_level_list 的结构组织。
    """
    reshaped_list = []
    index = 0
    for sublist in two_level_list:
      new_sublist = []
      for _ in range(len(sublist)):
        new_sublist.append(one_level_list[index])
        index += 1
      reshaped_list.append(new_sublist)

    return reshaped_list

def dataframe_to_string_list(df):
    """
    Converts a Pandas DataFrame to a list of strings, where each string
    represents a row of the DataFrame.
    
    Args:
    df: The Pandas DataFrame to convert.
    
    Returns:
    A list of strings, where each string represents a row.
    """
    string_list = []
    for index, row in df.iterrows():
        row_string = '. '.join(str(value) for value in row.values)
        string_list.append(row_string)
    return string_list

def generate_unique_id():
    """
    生成一个完全唯一的随机 ID
    """
    return str(uuid.uuid4())

def remove_empty_keys(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    递归移除字典中值为 None 的键
    """
    return {
        k: v for k, v in data.items() 
        if v is not None  # 如果你还想排除空列表 [] 或空字符串 ""，可以改为: if v is not None and v != [] and v != ""
    }

# 将列表切块的工具函数
def chunk_list(data: list, size: int):
    for i in range(0, len(data), size):
        yield data[i:i + size]

async def acquire_lock(redis: Redis, id_list: list, timeout=120):
    locked_ids =[]
    for id_val in id_list:
        # 使用 lock:id: 作为前缀
        if await redis.set(f"lock:id:{id_val}", "1", nx=True, ex=timeout):
            locked_ids.append(id_val)
    return locked_ids

async def release_lock(redis: Redis, id_list: list):
    # 使用 pipeline 批量删除锁，减少网络 IO
    async with redis.pipeline(transaction=False) as pipe:
        for id_val in id_list:
            pipe.delete(f"lock:id:{id_val}")
        await pipe.execute()