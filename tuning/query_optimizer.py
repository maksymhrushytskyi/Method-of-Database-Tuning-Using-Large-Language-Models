from llm.client import LLMClient
from llm.parser import parse_tuning_response
from llm.prompts import tuning_prompt


class QueryOptimizer:
    def __init__(self, connection):
        self.connection = connection
        self.client = LLMClient()

    def suggest(self, sql, schema, indexes, plan, execution):
        prompt = tuning_prompt(sql, schema, indexes, plan, execution)
        text = self.client.complete(prompt)
        parsed = parse_tuning_response(text)
        parsed["text"] = text
        parsed["suggested_sql"] = parsed["sql"]
        return parsed
