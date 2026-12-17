"""
Builds docs/report2/Section_5_3_Formal_evaluation.docx: the formal (held-out) evaluation of the dashboard
module, to be inserted in Section 5.3 of the report, plus the small changes it implies elsewhere.
Numbers come from evaluation/phase7_grades.json / Phase7_dashboard_evaluation.xlsx. Report file not touched.

Run from the project root:  python3proj docs/report2/build_phase7_section.py
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).parent
FONT = "Times New Roman"
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)


def _fonts(st, spacing=True):
    rpr = st.element.get_or_add_rPr()
    f = rpr.find(qn("w:rFonts"))
    if f is None:
        f = OxmlElement("w:rFonts"); rpr.insert(0, f)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        f.set(qn(a), FONT)
    if spacing:
        sp = OxmlElement("w:spacing"); sp.set(qn("w:val"), "10"); rpr.append(sp)


n = doc.styles["Normal"]; n.font.name, n.font.size = FONT, Pt(12); _fonts(n)
n.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
n.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
n.paragraph_format.space_after = Pt(6)
for name, size in (("Heading 2", 13), ("Heading 3", 12)):
    st = doc.styles[name]; st.font.name, st.font.size, st.font.bold, st.font.italic = FONT, Pt(size), True, False
    st.font.color.rgb = RGBColor(0, 0, 0); _fonts(st); st.paragraph_format.keep_with_next = True
    st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(12), Pt(4)
cap = doc.styles["Caption"]; cap.font.name, cap.font.size, cap.font.bold, cap.font.italic = FONT, Pt(10), False, True
cap.font.color.rgb = RGBColor(0x40, 0x40, 0x40); _fonts(cap, False)
cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER; cap.paragraph_format.space_after = Pt(4)
INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")


def runs(p, text, size=None, bold=False, italic=False, color=None):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("*"):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part)
        r.bold = r.bold or bold or None
        if italic:
            r.italic = True
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)


P = lambda t, **k: runs(doc.add_paragraph(), t, **k)
H = lambda t, l: doc.add_paragraph(t, style=f"Heading {l}")


def B(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(3); runs(p, it)


def T(caption, headers, rows, widths):
    c = doc.add_paragraph(style="Caption"); runs(c, caption); c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1 + len(rows), cols=len(headers)); t.style = doc.styles["Table Grid"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cm = [16.0 * w / sum(widths) for w in widths]
    for r, values in enumerate([headers] + rows):
        for i, v in enumerate(values):
            cell = t.cell(r, i); cell.width = Cm(cm[i]); p = cell.paragraphs[0]
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after = Pt(2)
            runs(p, str(v), size=10, bold=(r == 0))
            if r == 0:
                shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "E7E6E6"); cell._tc.get_or_add_tcPr().append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


NOTE = "7F7F7F"
P("Where this goes: (1) the new subsection below goes in Section 5.3, right after the paragraph that ends "
  "\"…so that they are computed rather than reported as unavailable.\" and before Figure 2. Its tables are "
  "numbered 12 and 13, so the time-plan table in Chapter 6 becomes Table 14. (2) The paragraphs at the end of this "
  "file replace the corresponding ones in 5.3 \"Problems that remain\", in 5.4 (RQ3) and in Chapter 6. Delete "
  "these grey notes before pasting.", italic=True, color=NOTE, size=10)

# ================================================================================================
H("Formal evaluation on held-out requests", 3)
P("The figures in Table 11 were obtained on the ten requests used during development, so they show the direction "
  "of the improvements but probably overstate the quality of the final version. To measure it fairly I wrote a new "
  "set of eleven dashboard requests that had not been used at any earlier stage, five on social_db and six on "
  "crm_dw. Together they cover every chart purpose, a request centred on one competitor, a comparison of the own "
  "brand with its competitors, requests with two dimensions, a derived measure (the duration of legal processes) "
  "and one request about data the warehouse does not contain (customer churn and lifetime value), meant to test "
  "whether the system admits what it cannot show. The social_db brands had been anonymised as Company 1 to 5 "
  "before the evaluation. Ten of the requests were run through the user interface; the honesty test is reported "
  "separately in the final report.")
P("Every KPI and chart was checked against SQL that I wrote independently and ran on the database, and scored on "
  "three criteria: whether the numbers answer the question correctly (data), whether the chart type suits the data "
  "and the purpose (chart), and whether the written insight is true and attributes each number to the right entity "
  "(insight). Each criterion received 1, 0.5 or 0. A chart that the plan required but that was not produced counts "
  "as a chart with incorrect data. For every dashboard I also recorded whether it covered all parts of the request "
  "(0 to 2), whether it was honest (nothing invented and nothing wrongly declared unavailable) and how many of its "
  "key findings were true. Two social charts whose SQL could not be retrieved afterwards were excluded.")
T("Table 12. Dashboard quality on the held-out requests (10 dashboards, 31 KPIs, 31 charts).",
  ["Measure", "All", "social_db", "crm_dw"], [
      ["KPIs with correct values", "29 / 31 = 94%", "15 / 15 = 100%", "14 / 16 = 88%"],
      ["Charts with correct data", "25 / 31 = 81%", "11.5 / 13 = 88%", "13.5 / 18 = 75%"],
      ["Charts with an appropriate type", "28 / 30 = 93%", "12 / 13 = 92%", "16 / 17 = 94%"],
      ["Charts both correct and appropriate", "20 / 31 = 65%", "9 / 13 = 69%", "11 / 18 = 61%"],
      ["Insights true and correctly attributed", "27.5 / 29 = 95%", "11 / 12 = 92%", "16.5 / 17 = 97%"],
      ["Key findings true", "28 / 30 = 93%", "14.5 / 15 = 97%", "13.5 / 15 = 90%"],
      ["Coverage of the request", "17 / 20 = 85%", "8 / 10 = 80%", "9 / 10 = 90%"],
      ["Honest dashboards", "9 / 10", "4 / 5", "5 / 5"],
  ], [4.2, 2.6, 2.6, 2.6])
P("KPIs were almost always correct, and the written layer proved reliable: 95% of the insights and 93% of the "
  "key findings were true. Every wrong number could be traced to a specific, repeatable cause. The weakest point is the data behind the charts. Only 65% of the charts were fully correct and "
  "appropriate, against 87% on the development requests, which confirms that the development figure was "
  "optimistic. The errors were not random; they fell into a few clear groups:")
T("Table 13. Errors found in the held-out evaluation and the correction made for each.",
  ["Error", "Where", "Effect", "Correction"], [
      ["Balances summed over time", "Loan payments (3 elements)",
       "Total outstanding balance 4,018M instead of 252M (the latest balance of each loan)",
       "New SQL check: balances may be added across accounts at one point in time, never across time"],
      ["Rate divided by the grand total", "Loan payments (1 chart)",
       "Late-payment rate per product 1.0–1.2% instead of 7.4–8.7%; the chart was correctly marked ⚠",
       "The consistency check now recognises the wrong denominator and asks for each group's own count"],
      ["Summary table joined with its detailed table", "Negative share per month (1 chart)",
       "The requested chart was not produced (no rows), the gap was reported in the notes",
       "The join-trap check now states which table to use alone"],
      ["Identifier columns hidden from the planner", "Authors dashboard",
       "\"Author names are not available\" although the author handle exists",
       "The semantic model now lists identifiers that can be counted or ranked"],
      ["Requested aspect not planned", "Legal processes (duration)",
       "Duration was neither shown nor listed as unavailable", "Open: planner coverage check"],
      ["Layout and labels", "Four charts",
       "Large heatmaps squeezed into half a card, duplicate axis labels, a false ⚠ on a correct rate",
       "Charts that need space get their own panel; axis labels and the share check were corrected"],
  ], [3.3, 2.8, 4.6, 4.6])
P("Two observations matter for the design. First, the two most serious errors (balances added over time and a "
  "rate computed over the wrong denominator) are classic analytical mistakes that a language model makes "
  "confidently and that produce plausible numbers; one of them was caught by the existing consistency check, the "
  "other by nobody. Both are now covered by deterministic checks, which supports the approach of turning each "
  "observed class of error into a rule rather than into another instruction in the prompt. Second, most of the "
  "other problems originated in what the planner was allowed to see, not in the SQL: a hidden identifier column or "
  "an undefined business term leads to a correct-looking dashboard that answers a different question. The "
  "corrections listed in Table 13 were made after the scoring, so the figures in Table 12 describe the system as it "
  "was when tested; their effect will be measured on a new set of requests in the final report.")

# ================================================================================================
P("Replacement for the paragraph in 5.3, \"Problems that remain\":", italic=True, color=NOTE, size=10)
P("The held-out evaluation shows where the module still falls short: about one chart in three is not fully correct "
  "on requests it has never seen, mainly because of analytical errors in the SQL (aggregating balances over time, "
  "wrong denominators) and gaps in what the planner covers (for example, the duration of legal processes). The "
  "check of the written insights verifies that a number exists in the data but not that it is attributed to the "
  "right entity; this risk is reduced by giving the narrator pre-computed facts but not eliminated, and a partial "
  "last period (for example a month that ends on the 21st) can still be described as a decline. The planner does "
  "not yet split trends by attribute reliably, and in the banking data it sometimes chooses the customer’s "
  "preferred channel instead of the channel of the interaction. The evaluation was scored by a single person, on "
  "ten dashboards, so the percentages should be read as indicative.")

P("Replacement for RQ3 in 5.4:", italic=True, color=NOTE, size=10)
P("**RQ3 (verification).** Deterministic checks proved more dependable than instructions in prompts. The "
  "clarify-or-refuse behaviour was correct in every run and every condition, join-trap detection produced no false "
  "alarms on about 300 queries from the evaluation runs while catching real errors, and in the held-out dashboard "
  "evaluation 95% of the insights and 93% of the key findings were true. The same evaluation also showed the limits "
  "of the current checks: two classic analytical errors passed unnoticed or were only flagged, and each was turned "
  "into a new deterministic rule. A systematic measurement of the contribution of each mechanism is part of the "
  "remaining work.")

P("Changes in Chapter 6:", italic=True, color=NOTE, size=10)
B([
    "In the time-plan table, add the row: \"Formal dashboard evaluation (held-out requests) | – | 22 Nov | ≈ 1 week\".",
    "In the list of remaining evaluation work, replace the item about the formal dashboard evaluation with: \"a second "
    "held-out set of dashboard requests to measure the effect of the corrections made after the first one, including "
    "the honesty test on data the warehouse does not contain;\"",
])
# ================================================================================================ PART B (25/11)
from docx.enum.text import WD_BREAK
from docx.enum.text import WD_COLOR_INDEX

doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
doc.add_paragraph("PART B. Changes for the final report", style="Heading 2")
P("Grey notes say where each text goes and whether it replaces or adds. Numbers that will come from runs not yet "
  "made are written as [PLACEHOLDER] in bold and must be filled in later. Chapters not listed here stay as in the "
  "2nd report, apart from the cover (FINAL REPORT, date January 2027).", italic=True, color=NOTE, size=10)


def WHERE(t):
    P(t, italic=True, color=NOTE, size=10)


# ---------------------------------------------------------------- 4.2 data
doc.add_paragraph("B1. Section 4.2 (test environment and data)", style="Heading 3")
WHERE("Replace the second bullet (social_db) with:")
B(["**social_db**, a social-listening database with the structure used in brand monitoring: brands, posts, authors, "
   "topics, aspect-level sentiment and daily summaries. It contains 753 posts about five hair-care brands across eight "
   "topics. The posts are synthetic, generated on purpose so that the dashboards could be developed without exposing "
   "client data, and the brands were anonymised as Company 1 (the own brand) to Company 5 in the names, the handles, "
   "the text of every post and the aspect texts. The original values were kept in separate tables, so the step is "
   "reversible; the ingestion path is ready to receive real posts."])
WHERE("Add at the end of the paragraph on the legal-process extension:")
P("The documentation used by the dashboards (an extension of the evaluated documentation) also contains a few "
  "corrections of the kind a data steward makes in the human review step; for example, the campaign response table "
  "is described as one row per campaign contact, so that the number of responses is computed from the response flag "
  "and not from the number of rows. The documentation used in the evaluation of Project 2 was not changed.")

# ---------------------------------------------------------------- 4.3 P1
doc.add_paragraph("B2. Section 4.3 (Project 1 agents)", style="Heading 3")
WHERE("Add at the end of the paragraph on the Documentation writer:")
P("The three drafts are matched table by table and column by column by name. In the version evaluated in Section 5.1 "
  "they were matched by position, and a draft that listed the tables in another order or skipped one could cause the "
  "whole table to be dropped from the vote; this is how the branch dimension was left undocumented in the anonymised "
  "run. The vote now keeps every table and column that at least one draft documented and decides its meaning by the "
  "drafts that contain it.")

# ---------------------------------------------------------------- 4.4 P2
doc.add_paragraph("B3. Section 4.4 (Project 2 agents)", style="Heading 3")
WHERE("Replace the paragraph of the SQL checker with:")
P("**SQL checker** *(deterministic).* Before any query runs, a rule-based checker reads it together with the "
  "documentation and looks for thirteen kinds of error that produce wrong numbers without any database error: comparing "
  "integer date keys with date strings; summing balances that should not be summed, or summing them over time instead "
  "of at one point in time; using a fiscal year when the question did not ask for one; the chasm trap and the fan trap, "
  "including a summary table joined with the detailed table it summarises; aggregations that contradict the "
  "documentation; monthly trends that ignore the year; joins to dimensions the query does not use, which silently "
  "remove rows; groups that are returned without their label; a requested breakdown (\"per region\") without "
  "grouping; an entity identified by its key instead of its name; and a profile attribute (the customer's preferred "
  "channel) used instead of the attribute of the event itself. The checker reads the cardinality of each relationship "
  "and the meaning of each column from the documentation, so it also works when column names are anonymised. Each "
  "finding is returned as a precise instruction for the refiner. On the 68 reference queries of the three question sets none of "
  "the rules fires.")
WHERE("Add at the end of the paragraph of the SQL generator:")
P("The three candidates are requested in parallel, and identical queries are executed only once, with their outcome "
  "shared, so the vote is unchanged while the waiting time is that of a single model call.")

# ---------------------------------------------------------------- 4.6 P3
doc.add_paragraph("B4. Section 4.6 (Project 3 agents)", style="Heading 3")
WHERE("Add at the end of the Intent planner paragraph:")
P("The conversation history is used only when a message refers to the previous answer (\"the second chart as a line "
  "chart\", \"what about Company 3?\"); a new request starts a new topic, so values from the previous dashboard are "
  "not carried over.")
WHERE("Add at the end of the Dashboard planner paragraph:")
P("Two deterministic steps follow. A coverage check compares the parts listed in the request with the plan; a part "
  "that no item covers (for example \"how long processes take\") triggers one more planning round, and if it is still "
  "missing it is reported among the things the dashboard does not show. When the request asks how something evolved "
  "for each value of an attribute (\"topic sentiment month by month\"), every trend is split by that attribute. The "
  "semantic model gives the planner the identifiers it may count or rank (for example author handles), the business "
  "conditions defined in the documentation (when a process is overdue) and the fact that the days between two dates "
  "are a measurable duration.")
WHERE("Add to the Consistency critic paragraph, before its last sentence:")
P("It also recognises a rate within each group that was divided by the total of the whole table, and it no longer "
  "expects such rates to add up to 100%. A trend that still has no time axis after the retry is not drawn but "
  "explained in the notes, and when the last month of a trend is incomplete (the data end on the 21st) the chart "
  "says so and the narrator does not describe that month as a fall.")
WHERE("Add at the end of the Chart designer paragraph:")
P("At dashboard level, at most two bar charts are kept as bars; further ones become a doughnut or a dot plot, with the "
  "same data. Charts that need room (large heatmaps, many categories) get a panel of their own.")

# ---------------------------------------------------------------- 5.1 P1 consistency
doc.add_paragraph("B5. Section 5.1: consistency of the documentation (new subsection)", style="Heading 3")
WHERE("Add after the Results of 5.1. Run: PYTHONPATH=. python3proj evaluation/p1_consistency.py run --n 3, then "
      "... analyse (writes evaluation/P1_consistency.xlsx).")
P("Because language models are not deterministic, I also ran the documentation workflow three times on the anonymised "
  "warehouse, with the corrected vote described in Section 4.3, and compared the business meaning given to each of the "
  "179 attributes. Two names were considered the same meaning when they were identical or semantically equivalent "
  "(cosine similarity of their embeddings of at least 0.85, the threshold of the vote itself). The same meaning was "
  "given in all three runs to **[P1-ALL]** of the attributes and in at least two of the three to **[P1-MAJ]**; the "
  "runs left **[P1-UNRES]** attributes unresolved, against 8 in the evaluated run, and the relationships were "
  "**[P1-REL]** identical. **[One sentence on which column types vary most, from the Per column sheet.]**")

# ---------------------------------------------------------------- 5.2 held-out
doc.add_paragraph("B6. Section 5.2: held-out results", style="Heading 3")
WHERE("Use the texts of the 'QA report text' sheet of evaluation/Phase7_dashboard_evaluation.xlsx (Table 10 and its "
      "paragraphs). Then add the following paragraph after them; the second held-out set is "
      "evaluation/qa_heldout2_crm_dw.json, run with --label HELDOUT2_A and --label HELDOUT2_B2.")
P("The errors found in the first held-out set were turned into five new rules of the SQL checker (Section 4.4), "
  "designed for the type of error and not for the questions; none of them fires on the 68 reference queries. To "
  "measure their effect without reusing the same questions, I wrote a second held-out set of 18 questions (4 simple, 6 "
  "requiring joins, 5 complex, 1 ambiguous, 2 unanswerable). On it the module reached **[G-A]** execution accuracy "
  "under Condition A and **[G-B2]** under Condition B2, against 57.1% and 42.9% on the first held-out set, with "
  "clarification and refusal **[G-BEH]**.")

# ---------------------------------------------------------------- 5.3 dashboards held-out 2
doc.add_paragraph("B7. Section 5.3: second held-out set of dashboards", style="Heading 3")
WHERE("Add after the formal evaluation subsection (Part A). Requests: set 'heldout2' in evaluation/p4_baseline.py "
      "(8 requests, including the honesty test on churn).")
P("After the corrections listed in Table 13, I evaluated the module on a second set of eight new requests, written "
  "after the corrections and scored with the same rubric. **[G-DASH: charts correct and appropriate X/Y, KPIs, "
  "insights, coverage, honesty.]** The request about customer churn and lifetime value, which the warehouse does not "
  "contain, was **[answered honestly / not]**: **[describe what the dashboard showed and what it listed as not "
  "available]**.")

# ---------------------------------------------------------------- 5.x ABSA
doc.add_paragraph("B8. New subsection in Chapter 5: evaluation of the sentiment module (Project 4)", style="Heading 3")
WHERE("Add as 5.4 and renumber the interim assessment to 5.5. Labelling file: evaluation/ABSA_labelling.xlsx; scoring: "
      "PYTHONPATH=. python3proj evaluation/absa_labelling.py score (writes evaluation/ABSA_evaluation.xlsx).")
P("To evaluate Project 4 I labelled a stratified sample of 60 posts, 12 per brand, and the 69 aspects the system had "
  "extracted from them, without seeing the system's sentiment labels. For each post I recorded the sentiment the "
  "author really meant, whether the post was ironic, and how many aspects the system had missed; for each aspect, "
  "whether it was a real aspect, whether its topic was right and its sentiment.")
P("Overall sentiment was correct for **[ABSA-POST-ACC]** of the posts (macro-F1 **[ABSA-POST-F1]**), and for "
  "**[ABSA-IRONY]** of the **[N]** ironic posts. Aspect extraction reached a precision of **[ABSA-P]** and a recall of "
  "**[ABSA-R]** (F1 **[ABSA-F1]**); topics were correct for **[ABSA-TOPIC]** of the correct aspects and the aspect "
  "sentiment for **[ABSA-SENT]** (macro-F1 **[ABSA-SENT-F1]**). **[Comment on the ironic posts: this is the case the "
  "local Greek model was added for.]**")

# ---------------------------------------------------------------- assessment, plan, limitations
doc.add_paragraph("B9. Interim assessment (5.5), Chapter 6 and limitations", style="Heading 3")
WHERE("In the assessment, add to RQ1:")
P("Repeated runs showed that **[P1-ALL]** of the attributes receive the same meaning every time.")
WHERE("In the assessment, add to RQ3:")
P("Every error type found in the held-out evaluations was turned into a deterministic rule, and on new questions the "
  "accuracy moved from 57.1% to **[G-A]** under Condition A.")
WHERE("Chapter 6 (final report): replace the remaining-work list with the completed items and their dates: P1 "
      "consistency **[date]**, held-out 2 **[date]**, ABSA evaluation **[date]**. Add to the limitations or comments:")
B(["The database of a request is selected through a process-wide setting, which is safe for one user at a time but "
   "would need a per-request connection for several simultaneous users.",
   "The check of the written insights verifies that each number exists in the data but not that it is attributed to "
   "the right entity; pre-computed facts reduce this risk without removing it.",
   "All evaluations were scored by a single person; the scoring files are kept so that a second reviewer can repeat "
   "them."])

# ================================================================================================ PART C (25/11)
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
doc.add_paragraph("PART C. Changes from the feedback of the work supervisor", style="Heading 2")
P("Code changes made after the review of the work supervisor (cryptic condition, persistent steward corrections, "
  "golden examples, best-practice questions, privacy mode, public benchmark). Same conventions as Part B.",
  italic=True, color=NOTE, size=10)

doc.add_paragraph("C1. Section 2.10 and the introduction of Chapter 5: three levels instead of two", style="Heading 3")
WHERE("Replace, in 2.10, the sentence that introduces Conditions A and B2 with:")
P("To make the role of documentation measurable, the same banking warehouse is used at three levels of naming. In "
  "Condition A the original, readable names are kept. In Condition C (cryptic) every table and column has the kind "
  "of name found in legacy systems: abbreviations such as M_CUST, TRX_AMT or WKND_FL, and generic user-defined fields "
  "ATTR1, ATTR2 and so on for about a fifth of the descriptive attributes of the master data. In Condition B2 every "
  "column name is replaced by a meaningless identifier (column_1, column_2). Condition C is the realistic business "
  "case: databases whose names exist but say little, as in ERP and mainframe systems or with Greek abbreviations, "
  "which is exactly the onboarding problem of a new client database. Condition B2 rarely occurs in practice, because "
  "companies anonymise values, not column names; it is used as a worst-case bound, showing how much the system can "
  "infer from the data alone.")
WHERE("In the introduction of Chapter 5, replace \"(Condition A) and ... (Condition B2)\" by the three conditions and add:")
P("Anonymising column names is a method of evaluation, not a privacy measure; privacy is discussed separately in "
  "Section 4.3.")

doc.add_paragraph("C2. Section 4.2: Condition C", style="Heading 3")
WHERE("Add after the description of the anonymised versions:")
P("For Condition C I built a third copy of the 20 tables with legacy-style names, with exactly the same rows and the "
  "same 45 foreign keys, so that the three conditions differ only in their names. The generic ATTRn fields were "
  "placed only in master data, where user-defined fields occur in real systems, and never on the main measures of the "
  "transaction tables.")

doc.add_paragraph("C3. Section 4.3: persistent corrections, best-practice questions, privacy", style="Heading 3")
WHERE("Replace the Human feedback gate paragraph with:")
P("**Human feedback gate** *(human in the loop).* When the verifier is satisfied but some columns are still flagged, "
  "the workflow pauses through a LangGraph interrupt and presents all open questions at once to a data steward; the "
  "state is saved in a checkpoint, so the person can answer later. The answers are passed back to the documentation "
  "writer, which revises the affected columns, and the cycle can repeat up to three times. Every answer, and every "
  "correction the steward makes later, is stored as a persistent override that is applied automatically whenever the "
  "documentation is generated again, so a rerun never erases a person's work. Besides the uncertain columns, the "
  "system asks the steward best-practice questions that decide how the data must be analysed: which date a fact "
  "should be reported by, whether a balance is a snapshot that must not be summed over time, what counts as active, "
  "in which currency amounts are, when the fiscal year starts, and which of two columns is authoritative when they "
  "contradict each other in the data. On the banking warehouse this last check found, without any hint, that the "
  "resolution flag and the outcome of customer interactions disagree in 66% of the rows, the inconsistency behind one "
  "of the errors of Section 5.2. The final documentation is written as a JSON file, which is the semantic layer read "
  "by the other projects, and as a readable Markdown file for people.")
WHERE("Add at the end of the Database profiler paragraph:")
P("Sample values are evidence for the model, but in a client database they may be personal data. In privacy mode the "
  "profiler never sends values that can identify a person (names, e-mail addresses, IBANs, phone or tax numbers, and "
  "any column with many distinct values); the model receives only their shape (for example Aaaaa Aaaaaa or "
  "aaaa@aaaa.aa) and the number of distinct values. Codes with few values, such as ATM or Married, are kept, because "
  "they are business vocabulary rather than personal data and are the main evidence of what an anonymised column "
  "means. The effect of this mode on accuracy is measured in Section 5.1.")

doc.add_paragraph("C4. Section 4.4: learning from the users (golden examples)", style="Heading 3")
WHERE("Add as a new paragraph at the end of 4.4:")
P("**Golden examples** *(deterministic, with the user in the loop).* In the interface every answer and every chart can "
  "be marked as correct or as wrong, with an optional reason. Verified question and SQL pairs are used in three ways. "
  "A question that was already verified is answered again with its verified query on the current data, so the same "
  "question always receives the same query, which removes the run-to-run variation described in Section 5.2. Similar "
  "new questions receive the closest verified pairs as examples in the prompt of the SQL generator, an approach that "
  "the text-to-SQL literature has found effective (Gao et al., 2024). Finally, the verified pairs form a regression "
  "set that is re-run after every change of the documentation or the code. Answers marked as wrong, with their reason "
  "and the columns they used, are listed for the data steward as candidate corrections of the documentation. Verified "
  "examples are switched off during evaluation runs, so they never influence a measurement.")

doc.add_paragraph("C5. Chapter 5: new results", style="Heading 3")
WHERE("5.1, after the B2 results (fill from the cryptic grading and the privacy run):")
P("Under Condition C (cryptic names) the documentation covered **[C-COV]** of the attributes with an overall accuracy "
  "of **[C-ACC]**, between the readable condition and the anonymised worst case (64.2%). **[One sentence on which "
  "attributes the generic ATTRn fields cost.]** In privacy mode, with personal values masked, the accuracy on the "
  "anonymised warehouse was **[PRIV-ACC]** against 64.2% with all sample values, so protecting personal data costs "
  "**[PRIV-DIFF]** points.")
WHERE("5.2, add a row C to Table 6 (and to Table 9 if wanted) and this paragraph:")
P("With cryptic names the module answered **[C-EX]** of the 39 answerable development questions and **[C-H1]** / "
  "**[C-H2]** of the two held-out sets, which places the realistic legacy case between the readable and the anonymised "
  "condition: **[comment on the curve readable -> cryptic -> anonymised]**.")
WHERE("5.2, new paragraph on the public benchmark (BIRD mini-dev, see C6):")
P("To make the results comparable with published work I also ran the module on a stratified sample of **[N]** "
  "questions of BIRD mini-dev (Li et al., 2023), the MySQL version, using the column descriptions that come with the "
  "benchmark as the semantic layer. Execution accuracy was **[BIRD-EX]** without and **[BIRD-EX-EV]** with the "
  "benchmark's external-knowledge evidence (simple / moderate / challenging: **[...]**). **[Compare with the published "
  "figures of the BIRD mini-dev leaderboard for GPT-4o-mini-based systems.]**")

doc.add_paragraph("C6. Chapter 2 (Table 1) and limitations", style="Heading 3")
WHERE("Add a row to Table 1:")
B(["Learning from feedback | Verified Q-SQL pairs reused as cache, few-shot examples and regression tests; wrong "
   "answers turned into documentation corrections | Gao et al. (2024); Objective 3 of the proposal"])
WHERE("Add to the limitations:")
B(["Privacy mode masks personal values, but the names of tables and columns and the values of business codes are still "
   "sent to a cloud model; a fully on-premise deployment would require a local model for every agent.",
   "The public benchmark was run with the human column descriptions of BIRD as semantic layer, not with documentation "
   "generated by Project 1, so it measures the question-answering module and not the documentation."])

doc.save(HERE / "Section_5_3_Formal_evaluation.docx")
print("Written:", HERE / "Section_5_3_Formal_evaluation.docx")
