from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from knowledgehub.config.settings import settings
from knowledgehub.memory.conversation import format_history


def contextualize_question(question: str, session_id=None):

    if not session_id:
        return question

    history = format_history(session_id)

    if not history:
        return question

    prompt = ChatPromptTemplate.from_template("""
Rewrite the follow-up question into a standalone question.

Use conversation history only to understand references.

Do not answer the question.
Do not invent information.
Do not add policy facts.

Conversation history:
{history}

Follow-up question:
{question}

Standalone question:
""")

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        temperature=0,
        google_api_key=settings.GOOGLE_API_KEY
    )

    chain = prompt | llm | StrOutputParser()

    return chain.invoke({
        "history": history,
        "question": question
    }).strip()