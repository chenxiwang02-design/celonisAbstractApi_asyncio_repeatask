from langchain_core.prompts import ChatPromptTemplate, HumanMessagePromptTemplate, SystemMessagePromptTemplate
from typing import List

SYSTEM_TEXT = """
You are a text extraction specialist. Your task is to extract and reconstruct text from PDF pages while preserving the original layout and formatting.

**Input Sources:**
- PDF page snapshot (visual)
- OCR text output (may contain errors and omissions)

**OCR Error Patterns to Correct:**
- Mathematical symbols: +/- signs may be misread
- Character confusion: 0/O/o, 1/l/I, 5/S, 6/G, etc.
- Missing or extra spaces
- Incorrect line breaks

**Processing Rules:**
1. Use the visual snapshot as your primary reference for layout
2. Combine OCR to maximize accuracy and completeness
3. Preserve original formatting (headings, paragraphs, lists, tables)
4. Maintain proper spacing and indentation

**Output Format:**
- Clean, properly formatted json
- Preserve document structure and hierarchy
- Correct obvious OCR errors using context clues
- Maintain readability while staying faithful to the source

**Quality Checks:**
- Ensure text flows logically
- Ensure all information items needed are listed in result
- Confirm figure placeholders are appropriately placed
"""


USER_TEXT = """
### OCR Text Output
{ocr_text}
"""

def create_dynamic_prompt(image_urls: List[str]):
    """Dynamically creates a ChatPromptTemplate with a variable number of image URLs."""

    image_messages = []

    for i,image_url in enumerate(image_urls):

        image_messages.append(
            {
                "type": "image_url",
                "image_url": {"url": image_url},
            }
        )

    prompt_messages = [
        SystemMessagePromptTemplate.from_template(template=SYSTEM_TEXT),
        HumanMessagePromptTemplate.from_template(
            template=[
                {
                    "type": "text",
                    "text": "### Visual Reference",
                },
                *image_messages,
                {"type": "text", "text": USER_TEXT},
            ]
        ),
    ]

    prompt = ChatPromptTemplate.from_messages(messages=prompt_messages)
    return prompt