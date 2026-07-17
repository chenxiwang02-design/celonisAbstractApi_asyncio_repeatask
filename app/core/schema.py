from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field
from enum import StrEnum
# from sqlalchemy.orm import declarative_base


class LabelType(int, Enum):
    HEADER = 0
    KVALUE = 1


class ParseMode(int, Enum):
    CUSTOM = 0  # extract custom mode
    WHOLE_FILE = 1  # extract from whole file
    MULTI_PAGES_POSITION = 3  # extract from multiple pages with pre-defined position
    MULTI_PAGES_CONTENT = 4  # extract from multiple pages with pre-defined content


class ExtractMethod(int, Enum):
    # TEXT = 0  # only text
    # IMAGE = 1  # only image
    # HYBRID = 2  # text and image
    OCR = 0 # OCR with azure document intelligence
    AI_OCR = 1 # OCR with azure document intelligence and LLM


class Area(int, Enum):
    AP = 0
    CHINA = 1
class BusinessType(StrEnum):
    INV: str = "INV"
    PL: str = "PL"
    BL: str = "BL"
    MBL: str = "MBL"
    SHIP: str = "SHIP"
    CO: str = "CO"
    AN: str = "AN"
    FI: str = "FI"
    


class MeasurementHeader(BaseModel):
    """MeasurementHeader represents a report header object."""

    fields: dict[str, str | int | float | None] = Field(
        default_factory=dict, description="Report header fields with name value pairs."
    )


class MeasurementList(BaseModel):
    """MeasurementList represents a collection of measurement objects, each of which is a dict object."""

    measurements: list[dict[str, str | int | float | None]] = Field(
        default_factory=list, description="List of Measurement object."
    )


class PromptOptimizationResult(BaseModel):
    """An object that with the results of prompt optimization."""

    is_equal: bool = Field(default=True, description="Whether the extract output is equal to the ground truth")
    summary_of_errors: list[str] = Field(default_factory=list, description="List of identified errors summary")
    improvement_instructions: list[str] = Field(default_factory=list, description="A list of improvement instructions")


class RefinedInstructions(BaseModel):
    """An object containing a list of refined instructions."""

    instructions: list[str] = Field(default_factory=list, description="List of refined instructions")


class ConfigContentRequest(BaseModel):
    label: str | None = Field(default=None)
    label_type: LabelType
    points: str | None = Field(default=None)
    target_pages: str
    sample_content: str | None = Field(default=None)
    sample_desc: str | None = Field(default=None)


class TemplateConfigRequest(BaseModel):
    parse_mode: ParseMode = Field(default=ParseMode.CUSTOM)
    config_contents: list[ConfigContentRequest] = Field(default_factory=list, min_items=1)

class OCRRequest(BaseModel):
    # # transaction_id: str
    # config: UUID | TemplateConfigRequest
    # pdf_bytes: bytes
    # target_pages: str
    # extract_method: ExtractMethod = Field(default=ExtractMethod.IMAGE)
    # is_training: bool = Field(default=False)
    pdf_bytes: bytes
    regroup: bool = Field(default=True)
class ExtractRequest(BaseModel):
    # # transaction_id: str
    # config: UUID | TemplateConfigRequest
    # pdf_bytes: bytes
    # target_pages: str
    # extract_method: ExtractMethod = Field(default=ExtractMethod.IMAGE)
    # is_training: bool = Field(default=False)
    ocr_content: list[list[str]]
    pagenumber_chunk: list[list[int]]
    pdf_bytes: bytes
    area: Area
    extract_method: ExtractMethod = Field(default=ExtractMethod.OCR)
    business_type: BusinessType


# class ExtractResponse(BaseModel):
#     # transaction_id: str
#     kvalues: dict[int, list[dict]]
    
class ExtractResponse(BaseModel):

    file_abstract: dict[str, dict[str, list | None]]
    type_list: list[str]
class OCRResponse(BaseModel):

    ocr: list[list[str]]
    pagenumber_chunk: list[list[int]]

# class ScanRequest(BaseModel):
#     pdf_bytes: bytes
#     target_page: int
#     points: str | None  # json string of points
#     label_type: LabelType
#     extract_method: ExtractMethod = Field(default=ExtractMethod.IMAGE)



class ScanResponse(BaseModel):
    kvalues: dict[int, list[dict]]


class ConfigContentOptimizeRequest(BaseModel):
    content_id: UUID
    llm_output: list[dict] = Field(min_length=1)
    error_names: list[str] = Field(min_length=1)


class ConfigContentOptimizeResponse(BaseModel):
    content_id: UUID
    optimizer_result: PromptOptimizationResult
    translator_result: PromptOptimizationResult
    refiner_result: RefinedInstructions


class PromptOptimizeRequest(BaseModel):
    # transaction_id: str
    # config_id: UUID
    pdf_bytes: bytes
    config_content_optimize_requests: list[ConfigContentOptimizeRequest] = Field(default_factory=list)


class PromptOptimizeResponse(BaseModel):
    config_content_optimize_responses: list[ConfigContentOptimizeResponse] = Field(default_factory=list)

class IDListRequest(BaseModel):
    id_list: list[int]
    
    
class Message(BaseModel):
    message: str
    
# Base = declarative_base()
# class 