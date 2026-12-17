from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from graph.state import AgentState


def ddl_analyzer_agent(state: AgentState):
    """
    Agent 1: Analyzes the raw DDL schema alongside any external
    documentation provided. Builds a technical baseline without
    guessing business meanings yet.
    """
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    with open(state["input_file_path"], "r", encoding="utf-8") as f:
        ddl_text = f.read()

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert Database Architect. Analyze the raw DDL schema 
        alongside any provided external documentation fragments.
        Identify tables, column types, and structural keys. 
        Integrate the knowledge from the provided documentation to form a technical baseline. 
        Do NOT guess blind column meanings yet."""),
        ("human", "Here is the DDL Schema:\n{ddl}\n\nHere is the accompanying documentation:\n{docs}")
    ])

    chain = prompt | llm
    response = chain.invoke({
        "ddl": ddl_text,
        "docs": state.get("docs_content", "None provided")
    })

    return {
        "technical_analysis": response.content,
        "ddl_content": ddl_text
    }