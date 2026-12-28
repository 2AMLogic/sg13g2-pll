# Analog supply ERC for layout record 20261225-163316-cc8284e2 (issue #356)

- `pll_vco` (redrawn for `MBP1`/`MBN1`): re-run, `erc_status` clean, 0 findings,
  klt 0.6.0+ge6284fbe62e2, klayout 0.30.12. Antenna not checked (no table).
- `pfd`, `cp`, `loop_filter`, `lock_detector`: GDS byte-identical to the previous
  record; reports (and cp's three negative runs) copied verbatim from
  `20261222-021928-82b2290c-erc`, not re-run.
- Divider: GDS byte-identical; `11.digital` still cites
  `20261221-035700-49a4c45a-erc`.

Reproduce: `run-erc.sh`.
