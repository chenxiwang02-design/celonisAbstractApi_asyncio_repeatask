from pydantic_settings import BaseSettings, SettingsConfigDict
from .schema import ExtractMethod
from dotenv import load_dotenv
import os

# 加载 .env 文件
load_dotenv(override=True)
class Settings(BaseSettings):
    APP_NAME: str = "IDP Abstract Extraction Service"
    API_PREFIX: str = "/ai/api/v1"
    VERSION: str = "0.1.0"

    DEFAULT_EXTRACT_METHOD: ExtractMethod = ExtractMethod.OCR  # ocr 0
    DEFAULT_REGROUP: bool = True

    db_driver : str = "{ODBC Driver 18 for SQL Server}"
    db_server : str = "ws009380"
    db_name : str = "IDOC_DEV_LOGIX"
    db_username : str = "idoc_logix_sys"
    db_password : str = "Ndj8P2ugqPBf"

    HTTP_PROXY: str = "set value in .env file"
    HTTPS_PROXY: str = "set value in .env file"
    NO_PROXY: str = "set value in .env file"

    AZURE_CLIENT_ID: str = "set value in .env file"
    AZURE_TENANT_ID: str = "set value in .env file"
    AZURE_CLIENT_SECRET: str = "set value in .env file"

    OPENAI_MODEL_NAME: str = "set value in .env file"
    OPENAI_API_VERSION: str = "set value in .env file"
    OPENAI_ENDPOINT: str = "set value in .env file"
    OPENAI_MODEL_TEMPERATURE: float = 0.0
    OPENAI_MODEL_TOP_P: float = 1.0
    OPENAI_MODEL_FREQUENCY_PENALTY: float = 0.0
    OPENAI_MODEL_PRESENCE_PENALTY: float = 0.0
    # OPENAI_MODEL_REQUEST_TIMEOUT
    # model_kwargs = {"seed": 42},
    OPENAI_SEED: int = 42
    OPENAI_MODEL_MAX_TOKENS: int = 128000
    OPENAI_MODEL_MAX_RETRIES: int = 3
    OPENAI_REASON_EFFORT: str = "medium"

    AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT: str = "set value in .env file"
    AZURE_DOCUMENT_INTELLIGENCE_KEY: str = "set value in .env file"

    PROMPT_URL: str = "https://logixq.schaefflercn.com/api/idoc-core-service/metadata/all"
    Supplier_URL: str = "https://logixq.schaefflercn.com//api/idoc-core-service/metadata/short-name/list"
    PROMPT_CO_URL: str = "https://logixq.schaefflercn.com/api/idoc-core-service/co/search"
    log_file: str = "logs/idp_app.log"
    #chromadb_path: str = "chromadb"
    REDIS_URL: str = "redis://localhost:6379"

    endpoint: str = "https://openai-sweden-central-idptest.openai.azure.com/"
    model_name: str = "text-embedding-3-small"
    deployment: str = "text-embedding-3-small"
    api_version: str = "2024-12-01-preview"
    EMMBEDDING_API_KEY: str = "set value in .env file"




settings = Settings()