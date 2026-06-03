import uuid
from abc import ABC, abstractmethod
from uuid import UUID

from core.errors import NoResultFoundError
from core.schema import ParseMode
from graph.prompt import NO_CUSTOM_PROMPT, kvalue_extractor
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import text


class BaseParseModePostProcessor(BaseModel):
    result: dict = {}
    early_stop: bool = False

    def process(self, page_results):
        for kvalue_page_number, results in page_results.items():
            exist_page_results = self.result.get(kvalue_page_number, [])
            exist_page_results.extend(results)
            self.result[kvalue_page_number] = exist_page_results


class CustomModePostProcessor(BaseParseModePostProcessor):
    pass


class WholeFileModePostProcessor(BaseParseModePostProcessor):
    def __init__(self, **model_kwargs):
        super().__init__(**model_kwargs)
        self.result = {0: [{"K2090": "OK"}]}
        self.early_stop = False

    def process(self, page_results: dict) -> None:
        for _, results in page_results.items():
            for measurement in results:
                status = measurement.get("K2090", "OK")
                if status.upper() == "NG":
                    self.result = {0: [{"K2090": "NG"}]}
                    self.early_stop = True
                    return


class MultiPagesPositionModePostProcessor(BaseParseModePostProcessor):
    pass


class MultiPagesContentModePostProcessor(BaseParseModePostProcessor):
    pass


_POSTPROCESSOR_MAPPINGS = {
    ParseMode.CUSTOM: CustomModePostProcessor,
    ParseMode.WHOLE_FILE: WholeFileModePostProcessor,
    ParseMode.MULTI_PAGES_POSITION: MultiPagesPositionModePostProcessor,
    ParseMode.MULTI_PAGES_CONTENT: MultiPagesContentModePostProcessor,
}


class BaseParseModeParseStrategy(ABC):
    base_prompt: str = ""
    # model_kwargs: dict[str, Any] = {}  # not use now
    # retry_attempts: int = 3  # not use now

    @abstractmethod
    def get_custom_prompt(self, prompt: str | None) -> str:
        pass


class CustomModeParseStrategy(BaseParseModeParseStrategy):
    def __init__(self):
        super().__init__()
        self.base_prompt = kvalue_extractor.CUSTOM_MODE_CUSTOM_PROMPT_TEXT

    def get_custom_prompt(self, prompt: str | None) -> str:
        if prompt:
            return prompt
        return NO_CUSTOM_PROMPT


class WholeFileModeParseStrategy(BaseParseModeParseStrategy):
    def __init__(self):
        super().__init__()
        self.base_prompt = kvalue_extractor.WHOLE_FILE_MODE_CUSTOM_PROMPT_TEXT

    def get_custom_prompt(self, prompt) -> str:
        if prompt:
            return f"{self.base_prompt}\n{prompt}"
        return self.base_prompt


class MultiPagesPositionModeParseStrategy(BaseParseModeParseStrategy):
    def __init__(self):
        super().__init__()
        self.base_prompt = kvalue_extractor.MULTI_PAGES_POSITION_MODE_CUSTOM_PROMPT_TEXT

    def get_custom_prompt(self, prompt) -> str:
        if prompt:
            return f"{self.base_prompt}\n{prompt}"
        return self.base_prompt


class MultiPagesContentModeParseStrategy(BaseParseModeParseStrategy):
    def __init__(self):
        super().__init__()
        self.base_prompt = kvalue_extractor.MULTI_PAGES_CONTENT_MODE_CUSTOM_PROMPT_TEXT

    def get_custom_prompt(self, prompt) -> str:
        if prompt:
            return f"{self.base_prompt}\n{prompt}"
        return self.base_prompt


_PARSE_STRATEGY_MAPPINGS = {
    ParseMode.CUSTOM: CustomModeParseStrategy,
    ParseMode.WHOLE_FILE: WholeFileModeParseStrategy,
    ParseMode.MULTI_PAGES_POSITION: MultiPagesPositionModeParseStrategy,
    ParseMode.MULTI_PAGES_CONTENT: MultiPagesContentModeParseStrategy,
}


class TemplateConfig(BaseModel):
    model_config = {"arbitrary_types_allowed": True}

    id: UUID
    template_name: str
    parse_mode: ParseMode
    post_processor: BaseParseModePostProcessor
    parse_strategy: BaseParseModeParseStrategy

    def __init__(self, id, template_name, parse_mode, **kwargs):
        normalized_id = uuid.UUID(id) if isinstance(id, str) else id
        normalized_parse_mode = ParseMode(parse_mode)

        # Create the post processor and parse strategy instances
        post_processor = _POSTPROCESSOR_MAPPINGS[normalized_parse_mode]()
        parse_strategy = _PARSE_STRATEGY_MAPPINGS[normalized_parse_mode]()

        super().__init__(
            id=normalized_id,
            template_name=template_name,
            parse_mode=normalized_parse_mode,
            post_processor=post_processor,
            parse_strategy=parse_strategy,
            **kwargs,
        )

    @classmethod
    async def get_by_id(cls, session: AsyncSession, config_id: UUID) -> "TemplateConfig":
        rows = await session.execute(
            text(
                """
                SELECT
                    id,
                    template_name,
                    extract_mode_id as 'parse_mode'
                FROM
                    qudata.template_config tc
                WHERE
                    tc.id = :config_id
            """
            ),
            params={"config_id": str(config_id)},
        )

        first_row = rows.mappings().first()
        if not first_row:
            raise NoResultFoundError(f"Can not found template config: {config_id}")
        return cls(**first_row)
