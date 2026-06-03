# from langchain_openai import AzureChatOpenAI
# import os
#
# api_key = os.getenv("AZURE_INFERENCE_CREDENTIAL", 'f3c2ef3b962d44a6a15e868b5a6508fc')
# endpoint = "https://DXASchaefflerAzureOpenAI-SE-Central.openai.azure.com/"
# deployment_name = "gpt-4.1-2"
#
# llm = AzureChatOpenAI(
#     azure_endpoint=endpoint,
#     azure_deployment=deployment_name,
#     openai_api_version="2024-12-01-preview",
#     api_key = api_key,
#     max_tokens=32768,
#     temperature=0,
#     top_p=0.9,
#     stop=[]
# )

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from langchain_openai import AzureChatOpenAI
from core.config import settings

token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default")

llm = AzureChatOpenAI(
    azure_ad_token_provider=token_provider,
    model=settings.OPENAI_MODEL_NAME,
    api_version=settings.OPENAI_API_VERSION,
    azure_endpoint=settings.OPENAI_ENDPOINT,
    # temperature=settings.OPENAI_MODEL_TEMPERATURE,
    top_p=settings.OPENAI_MODEL_TOP_P,
    frequency_penalty=settings.OPENAI_MODEL_FREQUENCY_PENALTY,
    presence_penalty=settings.OPENAI_MODEL_PRESENCE_PENALTY,
    model_kwargs={"seed": settings.OPENAI_SEED},
    # request_timeout=settings.OPENAI_MODEL_REQUEST_TIMEOUT,
    max_completion_tokens=settings.OPENAI_MODEL_MAX_TOKENS,
    max_retries=settings.OPENAI_MODEL_MAX_RETRIES,
    reasoning_effort=settings.OPENAI_REASON_EFFORT,
)

