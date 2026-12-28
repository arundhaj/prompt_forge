from api.llm.prompt_refiner import PromptRefiner


class RefinePromptService:
    def __init__(self, refiner: PromptRefiner) -> None:
        self._refiner = refiner

    async def refine(self, text: str) -> str:
        return await self._refiner.refine(text)
