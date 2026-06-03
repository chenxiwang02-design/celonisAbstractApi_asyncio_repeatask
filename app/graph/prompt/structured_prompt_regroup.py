from pydantic import BaseModel, Field
class ResponseFormatter_page(BaseModel):
    """Always use this tool to structure your response to the user."""
    # pagenumber: str = Field(description="What is the page number in this page？")
    # is_firstpage: bool = Field(description="Is the given content the first page of a document？If there is no page number, then it is first page")
    pagenumber: str = Field(description="What is the page number in this page？For example,if Vordruke 2/2, then page number is 2; if page 1/2,then page number is 1. If there is no page number, then give null")
    keyword: str = Field(description="If there is keyword like general provisions?")
    is_firstpage: bool = Field(description="Is the given content the first page of a document？The standarization is: "
                                           "1.if the text has keyword general provisions, then it is not first page,even if the pagenumber is 1 ;"
                                           "2.if the text has the meaning that this is a continuation of previous page, then it is not first page;"
                                           "3.if there is no page number, then it is first page;"
                                           "4.if the pagenumber is 1 and no keyword like general provisions and this is not a continuation of previous page, then it is first page")
    # reason_pagenumber: str = Field(description="where do you find the page number?")