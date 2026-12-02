"""AutoGen agent wrapper for FAISS-backed document retrieval."""

from autogen import ConversableAgent

from controllers.retriever_api import RetrievalRequest, retrieve_chunks


class UnstructuredAgent(ConversableAgent):
    """Retrieve relevant document chunks for a natural-language query."""

    def __init__(self) -> None:
        super().__init__(
            name="unstructured_agent",
            llm_config=False,
            human_input_mode="NEVER",
            code_execution_config=False,
        )

    async def run(self, query: str, top_n: int = 3) -> dict:
        return await retrieve_chunks(RetrievalRequest(query=query, top_n=top_n))


unstructured_agent = UnstructuredAgent()