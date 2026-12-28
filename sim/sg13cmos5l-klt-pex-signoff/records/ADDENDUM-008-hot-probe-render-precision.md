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
the six-digit form. RECORD-009's normalization removes the generated
`probe-dut-sha256` comment, which all twelve archived r8 decks lack, and
normalizes the checkout and wave-file paths. After that step, the high time
and period are the only differences in those ten decks. The two 640 MHz decks
keep their original drive lines and match under that normalization alone.

## Why a note, not a renderer change

All fourteen r9 hot-bracket decks currently match their archives under
RECORD-009's normalization. Narrowing `drive_at` to `%.6e` would make the r8
comparison pass with that normalization alone, but ten r9 outputs would
then differ from their archives. The four 640 MHz outputs (both words on both
legs) bypass `drive_at` and keep their original drive lines. The comparison
below accounts for the r8 precision when checking deck text. The §6
measurement replay uses the archived decks that produced the table.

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

for leg in extracted schematic; do
  for suffix in '' -f0480 -f0512 -f0544 -f0576 -f0608; do
    deck="waves-$leg-125c${suffix}-r8.sp"
    blank "$archive/diag/$deck" > "$probes/archived.norm"
    if [[ -z "$suffix" ]]; then  # 640 MHz keeps the leg's original drive line.
      blank "$probes/$deck" > "$probes/rendered.norm"
    else
      blank "$probes/$deck" | narrow > "$probes/rendered.norm"
    fi
    diff "$probes/rendered.norm" "$probes/archived.norm"
  done
done
```

On a successful run the renderer prints twelve `wrote` lines, `diff` prints
nothing, and the block exits zero. All twelve decks matched in a fresh
checkout.

ADDENDUM-FOR: sg13cmos5l-klt-pex-signoff/records/RECORD-008-divider-640mhz-order-search-forward-weights-hot-bracket.md
ADDENDUM-KIND: note
ADDENDUM-SHA256: 1b1fc62c4ae7d8d8b5b55699df84b6c5a1f9bc39b2e23eaf5a2022470f411ea7
ADDENDUM-EVIDENCE: the ten archived 480-608 MHz hot-bracket decks of RECORD-008 §6 carry their drive line's high time and period at %.6e where the committed renderer (make_hot_probes.py drive_at) writes %.7e, a one-significant-digit text difference in two fields; every other card re-renders byte for byte under RECORD-009's normalization, the two 640 MHz decks re-render byte for byte under it alone, and a scratch render-and-compare over all twelve decks passes; the archived decks, the renderer and its output format are unchanged, and RECORD-008's archived-deck replay remains the measurement reproduction procedure.
