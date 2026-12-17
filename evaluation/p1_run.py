"""
Runs Project 1 (documentation workflow) on any DDL file, without editing main.py. The output is written, as
always, to generated_docs/<ddl name>_documentation.json/.md. The run stops at the first human-feedback pause
(the state evaluated in the experiments).

  PYTHONPATH=. python3proj evaluation/p1_run.py schemas/crm_dw_cryptic.sql
  P1_PRIVACY=mask PYTHONPATH=. python3proj evaluation/p1_run.py schemas/crm_dw_anonymized_2.sql --tag private
      --tag X runs a copy of the DDL named <ddl>_X.sql, so the output is <ddl>_X_documentation.json and the
      documentation used by the evaluations is not overwritten.
"""
import os
import shutil
import sys
import time

from dotenv import load_dotenv

load_dotenv()
from core.database import load_docs_from_env
from graph.workflow import agent_graph

if len(sys.argv) < 2:
    sys.exit(__doc__)
ddl = sys.argv[1]
if "--tag" in sys.argv:
    tag = sys.argv[sys.argv.index("--tag") + 1]
    tagged = ddl.replace(".sql", f"_{tag}.sql")
    shutil.copy(ddl, tagged)
    ddl = tagged
print(f"Project 1 on {ddl}" + (" (privacy mode: personal values masked)" if os.environ.get("P1_PRIVACY") else ""))
t0 = time.time()
agent_graph.invoke({"input_file_path": ddl, "doc_file_paths": load_docs_from_env(), "human_input": "", "feedback_iteration": 0},
                   config={"configurable": {"thread_id": f"p1_{os.path.basename(ddl)}_{int(t0)}"}})
print(f"Done in {time.time() - t0:.0f} s -> generated_docs/{os.path.basename(ddl).split('.')[0]}_documentation.json")
