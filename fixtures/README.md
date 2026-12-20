# Fixtures (P0)

Fresh-clone smoke fixtures so the gate/publish code paths can run
end to end without the live trees:

- `fixtures/editions/index.json` — shape-only index fixture (first
  two live entries at creation, 2026-12-20; counts are historical,
  not a live claim).
- `fixtures/app/assets/editions/index.json` — identical copy, the
  app-bundle stub the publish path expects.
- `engine-v2/repairs/repair_dec19.py`, `repair_dec20.py` — committed
  hand-repair scripts (invariant: output is repaired only by a
  committed script, then re-gated). Historical, date-specific by
  nature; new repairs get new committed scripts.
