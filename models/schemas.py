from pydantic import BaseModel, Field
from typing import Optional, List


class ColumnAnalysis(BaseModel):
    column_name: str = Field(description="The technical column name from the DDL")
    inferred_business_name: str = Field(description="Human-readable business name inferred from structure and data samples")
    data_type: str = Field(description="SQL data type of the column")
    sample_values: List[str] = Field(default_factory=list, description="Up to 3 sample values from the live database")
    business_description: str = Field(description="Plain-language description of what this column stores")
    needs_human_feedback: bool = Field(description="Set to True ONLY when sample data is entirely absent or null AND the column name is too ambiguous to interpret confidently")
    feedback_question: Optional[str] = Field(default=None, description="If needs_human_feedback is True, formulate a direct question to the user asking what this column represents")


class TableDocumentation(BaseModel):
    table_name: str = Field(description="The technical table name from the DDL")
    inferred_business_entity: str = Field(description="The real-world business entity this table represents")
    table_description: str = Field(description="2-3 sentence description of the table's business purpose")
    columns: List[ColumnAnalysis] = Field(description="Documentation for each column in the table")


class ForeignKeyRelationship(BaseModel):
    source_table: str = Field(description="The table that contains the foreign key or the source side of the relationship")
    source_column: str = Field(description="The column on the source side of the relationship")
    target_table: str = Field(description="The table being referenced or the target side of the relationship")
    target_column: str = Field(description="The column on the target side of the relationship")
    relationship_label: str = Field(
        description="A short, consistent plain-business-language label for this relationship, "
                     "following the pattern '<Source Entity> <verb phrase> <Target Entity>'. "
                     "Examples: 'Sales Order belongs to Business Account', "
                     "'Transaction references Account', 'Invoice triggers Payment'. "
                     "Always phrase it as Source -> Target, using the inferred business entity "
                     "names (not raw table/column names) where possible."
    )
    relationship_source: str = Field(
        default="database_fk",
        description="Either 'database_fk' if this relationship was discovered via an actual "
                     "database foreign key constraint, or 'human_feedback' if it was identified "
                     "from supplementary documentation or human feedback describing two columns "
                     "(possibly in unconnected tables) that refer to the same real-world entity "
                     "without a formal FK constraint linking them."
    )


class DocumentationOutput(BaseModel):
    tables: List[TableDocumentation] = Field(description="Documentation for each table found in the DDL")
    overall_summary: str = Field(description="Executive summary of the entire schema's business domain")
    requires_human_feedback: bool = Field(description="True if ANY column across ALL tables has needs_human_feedback=True")
    relationships: List[ForeignKeyRelationship] = Field(
        default_factory=list,
        description="List of foreign key relationships between tables with business context"
    )

    def to_markdown(self) -> str:
        lines = ["# Database Documentation\n", f"## Overview\n\n{self.overall_summary}\n"]

        if self.relationships:
            lines.append("## Table Relationships\n")
            lines.append("| Source Table | Source Column | Target Table | Target Column | Relationship | Source |")
            lines.append("|-------------|--------------|-------------|--------------|-------------|--------|")
            for rel in self.relationships:
                source_icon = "🔗 DB Foreign Key" if rel.relationship_source == "database_fk" else "📝 Documentation/Feedback"
                lines.append(
                    f"| `{rel.source_table}` | `{rel.source_column}` | "
                    f"`{rel.target_table}` | `{rel.target_column}` | "
                    f"{rel.relationship_label} | {source_icon} |"
                )
            lines.append("")

        for table in self.tables:
            lines.append(f"## Table: `{table.table_name}`\n")
            lines.append(f"**Business Entity:** {table.inferred_business_entity}\n")
            lines.append(f"{table.table_description}\n")
            lines.append("### Columns\n")
            lines.append("| Column | Business Name | Type | Sample Values | Description |")
            lines.append("|--------|--------------|------|---------------|-------------|")
            for col in table.columns:
                cleaned_samples = [
                    s for s in col.sample_values
                    if not s.startswith("[")
                ]
                samples = ", ".join(cleaned_samples) if cleaned_samples else "—"
                flag = " ⚠️ *needs feedback*" if col.needs_human_feedback else ""
                lines.append(
                    f"| `{col.column_name}` | {col.inferred_business_name} | "
                    f"{col.data_type} | {samples} | {col.business_description}{flag} |"
                )
            lines.append("")
        return "\n".join(lines)