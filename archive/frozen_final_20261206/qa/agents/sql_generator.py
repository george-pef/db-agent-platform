from dataclasses import dataclass
from typing import List, Callable
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from qa.agents.schema_linker import LinkedSchema


# Number of candidates the default (direct) strategy produces via
# temperature-diversity sampling. Same self-consistency principle used in
# the documentation pipeline: multiple independent reasoning paths, so a
# correct query that one sample misses another may find.
DIRECT_STRATEGY_SAMPLES = 3


class GeneratedSQL(BaseModel):
    """Structured output for a single generated SQL candidate."""
    reasoning: str = Field(description="Brief explanation of how the query answers the question")
    sql: str = Field(description="The SQL SELECT query, without markdown fences or trailing semicolon")


@dataclass
class SQLCandidate:
    """One candidate query, tagged with the strategy that produced it."""
    sql: str
    strategy: str
    reasoning: str = ""


def _base_prompt_rules() -> str:
    """Shared rules injected into every generation strategy's system prompt."""
    return """You write MySQL SELECT queries against a business database. You are given a
        FOCUSED schema context: only the relevant tables/columns (with their real business
        meanings), any literal values already matched to specific columns, and the exact
        join paths to connect the tables.

        STRICT RULES:
        - Output a single read-only SELECT query. Never write INSERT/UPDATE/DELETE/DDL.
        - Use ONLY the tables and columns provided in the context. Do not invent columns.
        - MATCHED LITERAL VALUES are provided only as a reference for correct spelling/casing.
          Use one ONLY if the user's question actually asks to filter by it. If the question
          does not ask for that filter, DO NOT add it — never invent WHERE conditions the
          user didn't request. An unrequested filter silently changes the meaning of the answer.
        - Do not JOIN tables that aren't needed to answer the question, even if they appear
          in the context. Use the minimum set of tables required.
        - When the context lists JOIN PATHS, use exactly those join conditions to connect
          tables. Do not guess join keys.
        - For "how many" questions use COUNT. For "average/total/per" use the appropriate
          aggregate with GROUP BY.
        - Prefer explicit column lists over SELECT *.
        - DIMENSION TABLE RULE: If a column ending in _key or _id appears in the
          selected tables (e.g. brand_key, topic_key, segment_key), you MUST JOIN
          the corresponding dimension table and SELECT the human-readable name column
          instead (e.g. brand_name, topic_name, segment_name). Never SELECT _key or
          _id columns as output — they have no analytical value. Use them ONLY in
          JOIN ON conditions. Example:
            WRONG:  SELECT customer_key, SUM(balance)
            CORRECT: SELECT dim_customer.customer_name, SUM(balance)
                     JOIN dim_customer ON fact_balances.customer_key = dim_customer.customer_key
        - Do not add a trailing semicolon. Do not wrap the SQL in markdown code fences.

        SEMANTIC RULES (added after the 18/10 evaluation — each fixes a real error):
        - DIRECT JOIN RULE: when the table holding the measure (the fact table) has its OWN
          foreign key to the dimension you need, join it DIRECTLY to that dimension. Do not
          route through another dimension that also references it (fact -> account -> branch
          gives the account's home branch, not the branch where the event happened).
        - DATE RULE: if the table has a date key referencing a date dimension, filter and
          group by that dimension's calendar attributes (year, quarter, month number). Never
          apply YEAR()/MONTH() to an integer key such as 20250101. Use the calendar year,
          not a fiscal year, unless the user explicitly says "fiscal".
        - MEASURE RULE: "amount / volume / value / revenue / total of X" = SUM of the money
          column that represents X itself (e.g. the transaction amount) — never a balance,
          fee or count column used as a proxy. "How many / number of" = COUNT. When the user
          names a type of event (deposits, withdrawals, payments...), FILTER to that type using
          the CATEGORICAL VALUES, then aggregate. EXCEPTION: if a dedicated money column already
          holds the asked quantity on every row (a fee amount column for "fees", an interest
          amount column for "interest"), SUM that column over ALL rows — do NOT also filter
          the event type (fees are charged on all kinds of transactions, not only on 'FEE' rows).
        - FLAG RULE: if a dedicated boolean/flag column exists for the concept (is_resolved,
          is_late, is_joint_account...), use it instead of matching text values of another column.
        - CURRENT-VERSION RULE: when counting or listing entities of a dimension that keeps
          history (has a current-version flag such as scd_is_current), keep only the current
          version (= 1) unless history is requested. Do NOT add this filter when you only join
          a fact table to the dimension.
        - NO PROXY RULE: if no column represents the concept the user asks about, do NOT
          substitute an unrelated entity (e.g. counting employees and calling them ATMs).
          Instead return exactly: SELECT 'NOT_ANSWERABLE' AS reason"""


def _generate_with_strategy(
    question: str,
    linked: LinkedSchema,
    strategy_name: str,
    strategy_instructions: str,
    temperature: float,
    examples: str = "",
) -> SQLCandidate:
    """Runs a single LLM generation for a given strategy, returns one candidate."""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=temperature)
    structured_llm = llm.with_structured_output(GeneratedSQL)

    system = _base_prompt_rules() + "\n\n" + strategy_instructions
    prompt = ChatPromptTemplate.from_messages([
        ("system", system),
        ("human", "Question: {question}\n\nFocused schema context:\n{context}{examples}")
    ])

    chain = prompt | structured_llm
    result: GeneratedSQL = chain.invoke({
        "question": question,
        "context": linked.to_prompt_context(),
        "examples": f"\n\n{examples}" if examples else "",
    })

    return SQLCandidate(
        sql=result.sql.strip(),
        strategy=strategy_name,
        reasoning=result.reasoning,
    )


# ---------- Strategy 1: Direct generation (with temperature diversity) ----------

def _strategy_direct(question: str, linked: LinkedSchema, examples: str = "") -> List[SQLCandidate]:
    """
    Direct generation: ask the model to write the query straightforwardly.
    Run several times with temperature>0 to get diverse candidates (the
    self-consistency idea). Good for simple and moderate questions.
    """
    instructions = """STRATEGY: Write the query directly and concisely. Think about which
        columns answer the question, apply the filters and grouping needed, and produce clean
        SQL."""
    # the samples are independent, so they are requested in parallel (same prompts, same temperature;
    # only the waiting time changes: one model round-trip instead of three)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=DIRECT_STRATEGY_SAMPLES) as pool:
        futures = [pool.submit(_generate_with_strategy, question, linked, "direct", instructions, 0.7,
                               *([examples] if examples else []))
                   for _ in range(DIRECT_STRATEGY_SAMPLES)]
        return [f.result() for f in futures]


# ---------- Strategy registry (extensible — add divide_and_conquer / query_plan later) ----------

# Each entry is a callable(question, linked) -> List[SQLCandidate]. To add the
# full CHASE-SQL strategy set later, we just register more functions here; the
# rest of the pipeline (execution, selection) already handles a list of
# candidates regardless of how many strategies produced them.
STRATEGIES: List[Callable[[str, LinkedSchema], List[SQLCandidate]]] = [
    _strategy_direct,
]


def generate_sql_candidates(question: str, linked: LinkedSchema, examples: str = "") -> List[SQLCandidate]:
    """
    Runs all registered generation strategies and returns the combined pool
    of SQL candidates. Currently: the direct strategy with temperature
    diversity. Designed so additional CHASE-SQL strategies (divide-and-conquer,
    query-plan chain-of-thought) plug in via the STRATEGIES registry without
    changing any downstream code.
    """
    all_candidates: List[SQLCandidate] = []
    for strategy_fn in STRATEGIES:
        all_candidates.extend(strategy_fn(question, linked, examples) if examples else strategy_fn(question, linked))

    print(f"  [sql_generator] Generated {len(all_candidates)} candidate(s) "
          f"from {len(STRATEGIES)} strategy/strategies.")
    for i, c in enumerate(all_candidates, 1):
        print(f"    Candidate {i} [{c.strategy}]: {c.sql[:80]}{'...' if len(c.sql) > 80 else ''}")

    return all_candidates