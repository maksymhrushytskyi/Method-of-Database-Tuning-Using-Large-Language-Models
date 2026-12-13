import re


def parse_tuning_response(text):
    fields = {}
    labels = ("Problem", "Recommendation", "Suggested SQL", "Explanation")
    for index, label in enumerate(labels):
        next_labels = "|".join(re.escape(item) for item in labels[index + 1:])
        pattern = rf"{re.escape(label)}\s*:\s*(.*?)(?=\n(?:{next_labels})\s*:|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        fields[label.lower().replace(" ", "_")] = (
            match.group(1).strip() if match else ""
        )
    fields["sql"] = _extract_sql(fields.get("suggested_sql", "") or text)
    if not fields["problem"] and not fields["recommendation"]:
        raise ValueError("The LLM response has no tuning recommendation.")
    return fields


def _extract_sql(text):
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, re.IGNORECASE | re.DOTALL)
    candidate = fenced.group(1).strip() if fenced else text.strip()
    statement = re.search(
        r"CREATE\s+(?:UNIQUE\s+)?INDEX\b.*?;",
        candidate,
        re.IGNORECASE | re.DOTALL,
    )
    return statement.group(0).strip() if statement else ""
