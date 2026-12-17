# Frozen code — final evaluation (06/12/2026)

Code used for every number of the final report produced from this date on (final round A / C / B2 × development,
held-out, held-out 2; BIRD; held-out 2 dashboards; P1 consistency and privacy runs).

- Semantic aliasing ON by default (`QA_ALIAS=0` switches it off).
- Lint rules up to YEAR-MISSING, FLAG-COUNT, FLAG-MISSING; lookup-value filter for the answerability note.
- Project 1: database FKs and profiler samples completed deterministically.
- MANIFEST.md5 = md5 of every .py / .html file at freeze time. A later change to the live code must be listed in
  CLAUDE.md and in the report.
- Tests: 34 files, all passing at freeze time.

**Public copy (17/12/2026).** Before the repository was prepared for publication, the real brand names of the
synthetic social_db data were replaced by Company 1 to Company 5 in this snapshot too, as in the database since 22/11:
in docstrings, prompt examples, the brand lists of the synthetic-post generator and test fixtures
(server.py, dashboard/pipeline.py, social/agents/absa_analyzer.py, social/agents/intent_planner.py,
social/pipeline/mock_generator.py, social/pipeline/sentiment_pipeline.py and seven test files). No logic changed, but
the md5 of these files no longer matches MANIFEST.md5; the files as they were at freeze time are kept locally.
