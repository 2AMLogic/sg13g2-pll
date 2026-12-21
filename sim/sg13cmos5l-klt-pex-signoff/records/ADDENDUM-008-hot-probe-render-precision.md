# ADDENDUM-008: RECORD-008's hot-bracket decks re-render but for the drive line's last digit

Append-only provenance note (issue #660, surfaced in the review of #658). It
does not edit `RECORD-008-divider-640mhz-order-search-forward-weights-hot-bracket.md`.
Contract: `sim/README.md` "Provenance addenda". It records how the twelve
archived N=64, 125 °C hot-bracket probe decks of RECORD-008 §6
(`compare640-r8/diag/waves-<leg>-125c[-f<FFFF>]-r8.sp`, both legs, 480-640
MHz) compare with what the committed renderer writes, and asserts nothing
about the original run's environment.

RECORD-008's "Replay the archived bracket and sizing probes" remains the
procedure for reproducing the **measurements**: it runs the archived decks
against the pinned model cards and compares the summaries. The comparison
below checks deck text only. It answers a different question -- whether the
archived decks themselves can be re-derived from the committed tree -- and
replaces nothing in the replay.

## What differs

`compare640/diag/make_hot_probes.py` renders each deck from its leg's own
`n64_mos_tt_125c_3v3_f0640.sp`; away from 640 MHz, `drive_at` rewrites the
drive line's high time and period with `:.7e` (eight significant digits). The
ten archived decks at 480, 512, 544, 576 and 608 MHz carry those two fields
with six digits after the point (`%.6e`, seven significant digits). At 480
MHz the archive reads `Vck ck 0 pulse(0 3.3 0 80p 80p 9.616667e-10 2.083333e-09)`
and the renderer writes `... 80p 80p 9.6166667e-10 2.0833333e-09)`. The decks
were committed in `c946c121`, before the renderer was committed at all
(`38babf57`, already `:.7e`), so the archive's bytes are the only record of
the six-digit form. Every other card of those ten decks -- the DUT digest,
the model and OSDI paths, the `.ic` map, the `.meas` lines -- re-renders byte
for byte under RECORD-009's normalization. The two 640 MHz decks keep the
drive line of the generator's own deck and re-render byte for byte under that
normalization alone, as do the fourteen archived r9 hot-bracket decks, which
were rendered at `:.7e`.

## Why a note, not a renderer change

Narrowing `drive_at` to `%.6e` would make the r8 decks re-render exactly and
change the bytes of the fourteen archived r9 decks that RECORD-009 compares
under its normalization alone. The archive, the renderer and its output
format are therefore left as they are. The difference is one significant
digit of two text fields of a diagnostic deck; the decks that produced the
§6 table are the archived ones, and the replay procedure runs those.

## How to check

Run from the root of a checkout; the render writes into a scratch directory
and modifies nothing in the tree. The two 640 MHz decks are compared under
RECORD-009's normalization alone. Each 480-608 MHz deck is compared with the
rendered high time and period re-formatted `%.6e`, the field width the
archive carries, on the rendered side only; any remaining difference fails
the `diff`.

```bash
set -euo pipefail
signoff=sim/sg13cmos5l-klt-pex-signoff
diag=$signoff/compare640/diag
archive=$signoff/compare640-r8
probes=$(mktemp -d "$PWD/compare640-r8-render.XXXXXX")

# RECORD-009's normalization: the archived r8 decks carry no probe-dut-sha256
# comment, and every deck names its own checkout and wave file.
blank() { sed -E -e '/^\* probe-dut-sha256: /d' -e "s#/[^ ]*/sim/sg13cmos5l-klt-pex-signoff/#<repo>/sim/sg13cmos5l-klt-pex-signoff/#g" -e "s#^(wrdata ')\S+#\1<out>#" "$1"; }
# The archived drive line's high time and period carry %.6e (seven significant
# digits); the renderer writes %.7e. Narrow only those two rendered fields.
narrow() { python3 -I -c '
import re, sys
drive = re.compile(r"^(Vck ck 0 pulse\(\S+ \S+ \S+ \S+ \S+ )(\S+) (\S+)\)$", re.M)
sys.stdout.write(drive.sub(lambda m: m[1] + "%.6e %.6e)" % (float(m[2]), float(m[3])), sys.stdin.read()))
'; }

python3 -I "$diag/make_hot_probes.py" --compare640 "$archive" --out "$probes" --tag r8 \
  --words 64 --freqs-mhz 480,512,544,576,608,640

# 640 MHz: the drive line is the leg deck's own; normalization alone.
for leg in extracted schematic; do
  diff <(blank "$probes/waves-$leg-125c-r8.sp") <(blank "$archive/diag/waves-$leg-125c-r8.sp")
done
# 480-608 MHz: normalization, then the two rendered fields narrowed.
for leg in extracted schematic; do
  for f in 0480 0512 0544 0576 0608; do
    diff <(blank "$probes/waves-$leg-125c-f$f-r8.sp" | narrow) <(blank "$archive/diag/waves-$leg-125c-f$f-r8.sp")
  done
done
```

Silent output means all twelve decks match. Run from a fresh checkout of
`00454259` (this note changes neither the renderer nor the archive): twelve
of twelve.

ADDENDUM-FOR: sg13cmos5l-klt-pex-signoff/records/RECORD-008-divider-640mhz-order-search-forward-weights-hot-bracket.md
ADDENDUM-KIND: note
ADDENDUM-SHA256: 1b1fc62c4ae7d8d8b5b55699df84b6c5a1f9bc39b2e23eaf5a2022470f411ea7
ADDENDUM-EVIDENCE: the ten archived 480-608 MHz hot-bracket decks of RECORD-008 §6 carry their drive line's high time and period at %.6e where the committed renderer (make_hot_probes.py drive_at) writes %.7e, a one-significant-digit text difference in two fields; every other card re-renders byte for byte under RECORD-009's normalization, the two 640 MHz decks re-render byte for byte under it alone, and a scratch render-and-compare over all twelve decks passes; the archived decks, the renderer and its output format are unchanged, and RECORD-008's archived-deck replay remains the measurement reproduction procedure.
