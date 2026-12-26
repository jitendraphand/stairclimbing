# stairclimbing

A battery-powered tracked platform that carries one seated person up and down a stairwell. Concept stage: nothing has been built.

**Main finding:** straight flights look feasible, but the machine needs landings about 1.5 m deep to turn. Measure yours first.

| Saved CAD, 120 kg rider | |
|---|---|
| Weight | 150.6 kg empty, 270.6 kg loaded |
| Size | 1277 x 640 mm over the tracks |
| Four floors up and back | About 37 minutes, 12% of the usable battery |
| Steepest stair | 36° suggested. The CAD says 38°, but the landing arms cannot reach that far if a heavy rider leans downhill |

- [Feasibility study](docs/feasibility.md): verdict, results, failure modes, open questions
- [3D model](https://claude.ai/artifact/WXGxfKKZyaq6Ba4N2LJDN9) (private to its owner until shared)
- [Physics model](physics): all inputs are in `physics/params.toml`

## Run the physics

Needs Python 3.11 or newer.

```bash
python3 -m venv ~/stair-venv && ~/stair-venv/bin/pip install -r physics/requirements.txt
```

Recalculate everything and redraw the figures (about 5 minutes on 4 cores):

```bash
cd physics && ~/stair-venv/bin/python run.py
```

Run the checks:

```bash
cd physics && ~/stair-venv/bin/python -m pytest
```

This is not a safety assessment. Have a qualified engineer review the design before anyone rides it.
