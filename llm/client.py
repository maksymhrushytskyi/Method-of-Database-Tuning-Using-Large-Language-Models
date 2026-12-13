from g4f.client import Client


class LLMClient:
    def __init__(self):
        self.client = Client()

    def complete(self, prompt):
        response = self.client.chat.completions.create(
            model="auto",
            messages=[{"role": "user", "content": prompt}],
            web_search=False,
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("The LLM returned an empty response.")
        return content.strip()
