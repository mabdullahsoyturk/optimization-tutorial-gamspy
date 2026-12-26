# Production planning tutorial in GAMSPy

GAMSPy translation of the production planning model in
[A Simple Framework For Solving Optimization Problems in Python](https://github.com/ekhoda/optimization-tutorial)
by Ehsan Khodabandeh: a twelve month production and inventory plan at minimum
cost, once as a plain script and once in the object-oriented framework of the
tutorial.

Translated from `ekhoda/optimization-tutorial` at commit `8847625aa49813823b47165c5f457294729459b6`.
This is an independent adaptation, not affiliated with the author.

## Usage

```sh
uv sync
uv run python models/production_planning.py      # run one model
uv run python models/production_planning_oo.py   # also writes the plan to output/
uv run pytest                                    # compare with the reference values
```

## How the translations are checked

Each model defines `solve()`, which returns its results. The test suite compares
them with `oracle/expected.json`, which was recorded from the upstream docplex code:

```sh
uv run --group oracle python oracle/run_reference.py <checkout of ekhoda/optimization-tutorial>
```

The same script checks that the plan equals the csv files published in the
upstream output folder. The PuLP and gurobipy variants of upstream do not run
with PuLP 4 and gurobipy 14 (removed API) and Xpress was not available, so these
variants were read but not executed. They state the same model.

## Models

| Model | Description | Translated from | Reference value |
|---|---|---|---|
| [production_planning](models/production_planning.py) | Production planning over twelve months, script version (execute_docplex.py). | `execute_docplex.py` | executed |
| [production_planning_oo](models/production_planning_oo.py) | Production planning over twelve months, object-oriented version (execute_oo.py and optimization_model_*.py). | `execute_oo.py, optimization_model_docplex.py` | executed |

## Upstream files without their own translation

- `execute_pulp.py`, `execute_grb.py`, `execute_xpress.py` and the matching
  `optimization_model_*.py`: the same model in another modelling package.
- `data/excel/input_data.xlsx`: holds the same numbers as the csv files, which are used here.
- DOcplexcloud settings in `parameters.py`: the service no longer exists.

## License

MIT, as the original. The original copyright notice is kept in [LICENSE](LICENSE).
The models were rewritten for GAMSPy; the data are the upstream csv files.
