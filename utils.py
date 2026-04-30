def build_prompt(context, query):
    return f"""
You are an expert AI assistant.

Answer clearly using the document.

Give output:

Answer:
...

Key Insights:
- ...

Conclusion:
...

Documents:
{context}

Question:
{query}
"""