from azure.core.credentials import AzureKeyCredential
# from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.aio import DocumentIntelligenceClient
import os
from core.config import settings
from core.logging import logger

os.environ['AZURE_CORE_USE_MSAL_HTTP_CACHE'] = 'false'

os.environ["HTTP_PROXY"] = settings.HTTP_PROXY
os.environ["HTTPS_PROXY"] = settings.HTTPS_PROXY
os.environ["NO_PROXY"] = settings.NO_PROXY

os.environ["AZURE_CLIENT_ID"] = settings.AZURE_CLIENT_ID
os.environ["AZURE_TENANT_ID"] = settings.AZURE_TENANT_ID
os.environ["AZURE_CLIENT_SECRET"] = settings.AZURE_CLIENT_SECRET

# endpoint = settings.AZURE_DOCUMENT_INTELLIGENCE_ENDPOINTgit
# key = settings.AZURE_DOCUMENT_INTELLIGENCE_KEY


# def get_document_intelligence_client():
#     document_intelligence_client = DocumentIntelligenceClient(endpoint=endpoint, credential=AzureKeyCredential(key))
#     return document_intelligence_client
# def azure_document_processor_page(page_num, f_content,document_intelligence_client) -> str:
# 
#     poller = document_intelligence_client.begin_analyze_document(
#         "prebuilt-layout",
#         # analyze_request=f,
#         # output_content_format="markdown",
#         content_type="application/octet-stream",
#         pages=str(page_num),  # start from 1 ,represent the first page
#         body=f_content
#     )
#     ocr_result = poller.result()
#     ocr_content = ocr_result.content
#     return(ocr_content)

# def close(document_intelligence_client) -> None:
#     """
#     Closes the Azure Document Intelligence client and releases resources.
# 
#     This method should be called when the processor is no longer needed.
#     """
#     # if not self._closed and hasattr(self, "_client"):
#     logger.debug("Closing Azure Document Intelligence client.")
#     document_intelligence_client.close()
#     # self._closed = True


class AzureDocumentProcessor:
    def __init__(self, endpoint: str | None = None, key: str | None = None):
        """
        Initializes the AzureDocumentProcessor.

        Args:
            endpoint: Azure Document Intelligence endpoint URL.
            key: Optional Azure API key. If not provided, uses DefaultAzureCredential.

        Raises:
            ValueError: If endpoint is not provided.
        """

        endpoint = endpoint or settings.AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT
        if not endpoint:
            raise ValueError("Azure Document Intelligence endpoint must be provided or set as an environment variable.")

        if key:
            credential = AzureKeyCredential(key)
            logger.debug("Using AzureKeyCredential for Azure Document Intelligence.")
        else:
            logger.debug("Using DefaultAzureCredential for Azure Document Intelligence.")
            credential = AzureKeyCredential(settings.AZURE_DOCUMENT_INTELLIGENCE_KEY)

        self._client = DocumentIntelligenceClient(endpoint, credential)
        self._closed = False
        logger.info("Connected to Azure Document Intelligence service.")

    async def close(self) -> None:
        """
        Closes the Azure Document Intelligence client and releases resources.

        This method should be called when the processor is no longer needed.
        """
        if not self._closed and hasattr(self, "_client"):
            logger.debug("Closing Azure Document Intelligence client.")
            await self._client.close()
            self._closed = True

    async def __aenter__(self) -> "AzureDocumentProcessor":
        """Context manager entry point."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit, ensures the client is properly closed."""
        await self.close()

    async def azure_document_processor_page(self,page_num, f_content) -> str:

        poller = await self._client.begin_analyze_document(
            "prebuilt-layout",
            # analyze_request=f,
            # output_content_format="markdown",
            content_type="application/octet-stream",
            pages=str(page_num),  # start from 1 ,represent the first page
            body=f_content
        )
        ocr_result = await poller.result()
        ocr_content = ocr_result.content
        return ocr_content
