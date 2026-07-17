from pydantic import BaseModel, Field
class ResponseFormatter_supplier(BaseModel):
    """Always use this tool to structure your response to the user."""
    supplier: str = Field(description="What is the Shipper's English name in this document？")
    consignee: str = Field(description="What is the Consignee's English name in this document？")
    
class ResponseFormatter_supplier_shortname_AP(BaseModel):
    """Always use this tool to structure your response to the user."""
    supplier_shortname: str = Field(description="Give one of the following shipper's short name in list that can be found in the shipper's full name"
                                                # "If the shipper's full name is Schaeffler Vehicle Lifetime Solutions, then give Schaeffler Vehicle Lifetime Solutions."
                                                "Requirements:1.All words of the chosen short name from list must be present in the full name (exact word matching only)."
                                                "2.If there are multiple valid matches, select the one that contains the maximum number of words (the longest specific match)."
                                                "3.If there is no match,give Unknown."
                                                "4. The answer should be either Unknown or one of the short name in list, do not make up the answer by yourself")


def get_response_formatter_consignee(consignee_name: str,consignee_address: str) -> type[BaseModel]:

    class ResponseFormatter_consignee(BaseModel):
        """Always use this tool to structure your response to the user."""
        id: str = Field(description=f"The given consignee's name is {consignee_name}"
                                    "which of the following consignee short name in list is most match with this given consignee's name,return the id before short name."
                                    "Requirements:1.All words of the chosen short name from list must be present in the full name (exact word matching only)."
                                                "2.If there are multiple valid matches, select the one that contains the maximum number of words (the longest specific match)."
                                                "3.If there are still multiple valid matches with same maximum number of match words,choose the one with the shortest length (the most concise match)."
                                                "4.If there is no match,give Unknown."
                                                "5. The answer should be either Unknown or id of one of short name in list, do not make up the answer by yourself")

    return ResponseFormatter_consignee


class ResponseFormatter_country_form(BaseModel):
    """Always use this tool to structure your response to the user."""
    country: str = Field(description="What is the country of origin of the goods in this document? It is always after the keyword 'issued in', transfer the country name to the two-letter country code(e.g.,VN,KR). For example,"
                                     "if the ocr content shows /'issued in VIETNAM', then return VN ")
    form: str = Field(description="What is the form type of this document? If you cannot determine the form type, please answer Unknown. Return the big character of the form type, for example, if the form types is Form E,return E.")
    
class ResponseFormatter_carrier(BaseModel):
    """Always use this tool to structure your response to the user."""
    carrier: str = Field(description="What is the Carrier's English name in this document？ If you cannot determine the Carrier's English name, please answer Unknown.")
    
class ResponseFormatter_carrier_shortname(BaseModel):
    """Always use this tool to structure your response to the user."""
    carrier_shortname: str = Field(description="Give one of the following carrier's short name in list that can be found in the carrier's full name"
                                                # "If the carrier's full name is Schaeffler Vehicle Lifetime Solutions, then give Schaeffler Vehicle Lifetime Solutions."
                                                "Requirements:1.All words of the chosen short name from list must be present in the full name (exact word matching only)."
                                                "2.If there are multiple valid matches, select the one that contains the maximum number of words (the longest specific match)."
                                                "3.If there is no match,give Unknown."
                                                "4. The answer should be either Unknown or one of the short name in list, do not make up the answer by yourself")