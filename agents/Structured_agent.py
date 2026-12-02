"""AutoGen agent wrapper for SQL generation and execution."""

from autogen import ConversableAgent

from controllers.run_SQL_controller import SQLRequest, run_sql
from pipelines.SQL_generation import SQLGenerationPipeline


class StructuredAgent(ConversableAgent):
    """Generate SQL for a question and return its database results."""

    def __init__(self) -> None:
        super().__init__(
            name="structured_agent",
            llm_config=False,
            human_input_mode="NEVER",
            code_execution_config=False,
        )

    async def run(self, question: str) -> dict:
        sql = await SQLGenerationPipeline(question).run()
        result = run_sql(SQLRequest(sql=sql))
        return {"sql": sql, **result}


structured_agent = StructuredAgent()