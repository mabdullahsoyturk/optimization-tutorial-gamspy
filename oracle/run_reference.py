"""Run the upstream docplex variants and record their results in oracle/expected.json.

    python oracle/run_reference.py <checkout of ekhoda/optimization-tutorial>

The checkout is copied to a scratch directory because the scripts write files.
execute_docplex.py runs unmodified. For the object-oriented version the class of
optimization_model_docplex.py is used unmodified, but its model is solved directly:
its optimize() method configures DOcplexcloud, which docplex no longer supports.
The recorded plan is also compared with the csv files published in the upstream
output folder.
"""

import json
import os
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
upstream = Path(sys.argv[1]).resolve()
scratch = Path(tempfile.mkdtemp()) / "upstream"
shutil.copytree(upstream, scratch, ignore=shutil.ignore_patterns(".git", "output"))
os.chdir(scratch)
sys.path.insert(0, str(scratch))


def plan(folder):
    return {
        name: pd.read_csv(folder / "output" / f"optimal_{name}.csv")["value"].tolist()
        for name in ("production_variables", "inventory_variables")
    }


def close(a, b):
    return all(abs(x - y) < 1e-6 for name in a for x, y in zip(a[name], b[name], strict=True))


import optimization_model_docplex  # noqa: E402
import process_data  # noqa: E402

script = runpy.run_path("execute_docplex.py")
script_plan = plan(scratch)
assert close(script_plan, plan(upstream))

data, params = process_data.load_data()
oo = optimization_model_docplex.OptimizationModel(data["input_data"], params)
assert oo.model.solve()
oo.create_output()
oo_plan = plan(scratch)
assert close(oo_plan, plan(upstream))

months = [str(p) for p in range(1, 13)]
note = "The production plan equals the csv files published in the upstream output folder."
cases = {
    "models/production_planning.py": {
        "source": "execute_docplex.py",
        "kind": "executed",
        "note": note,
        "expected": {
            "objective": script["model"].objective_value,
            "production": dict(zip(months, script_plan["production_variables"])),
            "inventory": dict(zip(months, script_plan["inventory_variables"])),
        },
    },
    "models/production_planning_oo.py": {
        "source": "execute_oo.py, optimization_model_docplex.py",
        "kind": "executed",
        "note": note,
        "expected": {
            "objective": oo.model.objective_value,
            "total_holding_cost": oo.total_holding_cost.solution_value,
            "total_production_cost": oo.total_production_cost.solution_value,
            **oo_plan,
        },
    },
}
(ROOT / "oracle" / "expected.json").write_text(json.dumps(cases, indent=2) + "\n")
print(json.dumps(cases, indent=2))
