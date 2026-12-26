"""Production planning over twelve months, script version (execute_docplex.py).

Produce and store a single product to meet monthly demand at minimum cost. The
upstream scripts execute_pulp.py, execute_grb.py, execute_docplex.py and
execute_xpress.py state the same LP with four modelling packages.
"""

from pathlib import Path

import gamspy as gp
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"


def solve():
    inputs = pd.read_csv(DATA / "input_data.csv", encoding="utf-8-sig")
    scalars = pd.read_csv(DATA / "parameters.csv", encoding="utf-8-sig").set_index("attribute")["value"]

    m = gp.Container()
    t = gp.Set(m, "t", records=inputs["period"].astype(str), description="months")
    demand = gp.Parameter(m, "demand", t, records=inputs[["period", "demand"]])
    cost = gp.Parameter(m, "cost", t, records=inputs[["period", "production_cost"]])
    capacity = gp.Parameter(m, "capacity", t, records=inputs[["period", "production_capacity"]])
    holding_cost = gp.Parameter(m, "holding_cost", records=float(scalars["holding_cost"]))
    initial_inventory = gp.Parameter(m, "initial_inventory", records=float(scalars["initial_inventory"]))

    produce = gp.Variable(m, "produce", "positive", t)
    inventory = gp.Variable(m, "inventory", "positive", t, description="stock at the end of the month")

    balance = gp.Equation(m, "balance", domain=t)
    balance[t] = inventory[t.lag(1)] + initial_inventory.where[t.first] + produce[t] - inventory[t] == demand[t]
    production_capacity = gp.Equation(m, "production_capacity", domain=t)
    production_capacity[t] = produce[t] <= capacity[t]

    model = gp.Model(
        m,
        "prod_planning",
        equations=m.getEquations(),
        problem="LP",
        sense="min",
        objective=gp.Sum(t, holding_cost * inventory[t] + cost[t] * produce[t]),
    )
    model.solve()
    assert model.status == gp.ModelStatus.OptimalGlobal
    return {
        "objective": model.objective_value,
        "production": dict(produce.toList()),
        "inventory": dict(inventory.toList()),
    }


if __name__ == "__main__":
    print(solve())
