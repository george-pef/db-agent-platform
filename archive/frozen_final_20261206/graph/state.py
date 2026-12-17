from typing import Optional, TypedDict, Dict, List, Any


class AgentState(TypedDict):
    input_file_path: Optional[str]
    doc_file_paths: Optional[List[str]]
    ddl_content: Optional[str]
    docs_content: Optional[str]
    doc_vector_store: Optional[List[Any]]
    technical_analysis: Optional[str]
    profiled_data: Optional[Dict]
    foreign_keys: Optional[Dict]
    structured_output: Optional[Dict]
    final_documentation: Optional[str]
    output_file_path: Optional[str]
    requires_human_feedback: Optional[bool]
    human_questions: Optional[List[str]]
    human_input: Optional[str]
    feedback_iteration: Optional[int]
    table_clusters: Optional[List[List[str]]]
    inferred_relationships: Optional[List[Dict]]
    verifier_issues: Optional[List[str]]       # NEW: issues found by the verifier
    verifier_iteration: Optional[int]          # NEW: TTL counter for verifier↔doc_merger loop