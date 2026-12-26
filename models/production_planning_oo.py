"""Production planning over twelve months, object-oriented version (execute_oo.py and optimization_model_*.py).

The upstream framework separates data loading, model building, solving and output,
and keeps constraints and cost terms as attributes so that they can be inspected
after the solve. Run as a script, this file writes the same two csv files as
upstream to `output/`. Solver, gap and time limit are set in MODEL_PARAMS, as in
the upstream parameters.py.
"""

from pathlib import Path

import gamspy as gp
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODEL_PARAMS = {"solver": "CPLEX", "mip_gap": None, "time_limit": None}


def load_data():
    inputs = pd.read_csv(ROOT / "data" / "input_data.csv", encoding="utf-8-sig")
    scalars = pd.read_csv(ROOT / "data" / "parameters.csv", encoding="utf-8-sig")
    return inputs, scalars.set_index("attribute")["value"].to_dict()


class OptimizationModel:
    def __init__(self, input_data, input_params):
        self.input_data = input_data
        self.input_params = input_params
        self.container = gp.Container()
        self._create_data()
        self._create_decision_variables()
        self._create_main_constraints()
        self._set_objective_function()

    def _create_data(self):
        m, df = self.container, self.input_data
        self.periods = gp.Set(m, "periods", records=df["period"].astype(str))
        self.demand = gp.Parameter(m, "demand", self.periods, records=df[["period", "demand"]])
        self.production_cost = gp.Parameter(
            m, "production_cost", self.periods, records=df[["period", "production_cost"]]
        )
        self.production_capacity = gp.Parameter(
            m, "production_capacity", self.periods, records=df[["period", "production_capacity"]]
        )

    def _create_decision_variables(self):
        self.production_variables = gp.Variable(self.container, "X", "positive", self.periods)
        self.inventory_variables = gp.Variable(self.container, "I", "positive", self.periods)

    def _create_main_constraints(self):
        m, t = self.container, self.periods
        x, inv = self.production_variables, self.inventory_variables
        self.first_period_inv_balance_constraint = gp.Equation(m, "inv_balance0", domain=t)
        self.first_period_inv_balance_constraint[t].where[t.first] = (
            x[t] - inv[t] == self.demand[t] - self.input_params["initial_inventory"]
        )
        self.inv_balance_constraints = gp.Equation(m, "inv_balance", domain=t)
        self.inv_balance_constraints[t].where[~t.first] = inv[t.lag(1)] + x[t] - inv[t] == self.demand[t]
        self.production_capacity_constraints = gp.Equation(m, "prod_cap", domain=t)
        self.production_capacity_constraints[t] = x[t] <= self.production_capacity[t]

    def _set_objective_function(self):
        t = self.periods
        self.total_holding_cost = self.input_params["holding_cost"] * gp.Sum(t, self.inventory_variables[t])
        self.total_production_cost = gp.Sum(t, self.production_cost[t] * self.production_variables[t])
        self.model = gp.Model(
            self.container,
            "prod_planning",
            equations=self.container.getEquations(),
            problem="LP",
            sense="min",
            objective=self.total_holding_cost + self.total_production_cost,
        )

    def optimize(self):
        options = gp.Options(relative_optimality_gap=MODEL_PARAMS["mip_gap"], time_limit=MODEL_PARAMS["time_limit"])
        self.model.solve(solver=MODEL_PARAMS["solver"], options=options)
        assert self.model.status == gp.ModelStatus.OptimalGlobal

    def create_output(self):
        output = {}
        variables = {"production_variables": self.production_variables, "inventory_variables": self.inventory_variables}
        for name, variable in variables.items():
            output[name] = pd.DataFrame(variable.toList(), columns=["period", "value"])
        return output


def solve():
    optimizer = OptimizationModel(*load_data())
    optimizer.optimize()
    output = optimizer.create_output()
    return {
        "objective": optimizer.model.objective_value,
        "total_holding_cost": float(optimizer.total_holding_cost.toValue()),
        "total_production_cost": float(optimizer.total_production_cost.toValue()),
        **{name: df["value"].tolist() for name, df in output.items()},
    }


if __name__ == "__main__":
    results = solve()
    print(results)
    (ROOT / "output").mkdir(exist_ok=True)
    for key in ("production_variables", "inventory_variables"):
        frame = pd.DataFrame({"period": range(1, len(results[key]) + 1), "value": results[key]})
        frame.to_csv(ROOT / "output" / f"optimal_{key}.csv")
