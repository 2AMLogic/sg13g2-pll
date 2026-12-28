"""Regression tests for the shared probe-dump reader and short vector order."""
import contextlib
import gzip
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_stats
import summarize
import wave_dump

R9 = Path(__file__).resolve().parents[2] / "compare640-r9" / "diag"


def archived(directory):
    """The archived dumps of `directory`, decompressed into a scratch directory."""
    scratch = tempfile.TemporaryDirectory()
    paths = []
    for dump in sorted(directory.glob("waves-*.txt.gz")):
        path = Path(scratch.name) / dump.name.removesuffix(".gz")
        path.write_bytes(gzip.decompress(dump.read_bytes()))
        paths.append(path)
    return scratch, paths


def run(analyzer, paths):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        analyzer.main([str(path) for path in paths])
    return output.getvalue().splitlines()


class ReadDump(unittest.TestCase):
    def test_each_complete_row_is_read_by_position_and_other_rows_skipped(self):
        with tempfile.TemporaryDirectory() as scratch:
            dump = Path(scratch) / "waves.txt"
            dump.write_text(
                "time v(ck) v(xdiv.ck1)\n"
                "\n"
                "0.00000000e+00  0.00000000e+00  0.00000000e+00  1.96384401e-07\n"
                "2.00000000e-11  8.25000000e-01\n"
                " 4.00000000e-11  1.65000000e+00   4.00000000e-11  7.46486817e-03  0 0\n"
                "6.00000000e-11  2.47500000e+00  6.00000000e-11  1.48973741e-02\n"
            )
            self.assertEqual(wave_dump.read_dump(dump, ["ck", "xdiv.ck1"]),
                             ([0.0, 6e-11], [[0.0, 2.475], [1.96384401e-07, 1.48973741e-02]]))


class ShortTables(unittest.TestCase):
    def test_archived_dumps_of_both_legs_reproduce_the_published_tables(self):
        scratch, paths = archived(R9)
        self.addCleanup(scratch.cleanup)
        self.assertEqual({Path(path).name.split("-")[1] for path in paths}, {"schematic", "extracted"})
        self.assertEqual(run(summarize, paths), (R9 / "summary.txt").read_text().splitlines())
        self.assertEqual(run(edge_stats, paths), (R9 / "edge_stats.txt").read_text().splitlines())

    def test_edge_stats_resolves_clocks_by_name_in_each_vector_order(self):
        samples = (
            (0.0, {"ck": 0.0, "ck1": 0.0}),
            (1e-9, {"ck": 3.3, "ck1": 0.0}),
            (2e-9, {"ck": 3.3, "ck1": 0.0}),
            (3e-9, {"ck": 3.3, "ck1": 3.3}),
        )
        nodes = wave_dump.DISPLAY_NODES
        with tempfile.TemporaryDirectory() as scratch:
            dump = Path(scratch) / "waves.txt"
            for order in (nodes, nodes[::-1]):
                with self.subTest(order=order), patch.object(edge_stats, "DISPLAY_NODES", order):
                    rows = [
                        " ".join(f"{time} {voltages.get(node, 0.0)}" for node in order)
                        for time, voltages in samples
                    ]
                    dump.write_text("\n".join(rows) + "\n")
                    self.assertEqual(run(edge_stats, [dump])[1],
                                     "waves.txt | 0.500 | 2.100 | 1 | 0.800 | 0.800")

    def test_summary_names_a_dump_without_a_complete_row(self):
        with tempfile.TemporaryDirectory() as scratch:
            dump = Path(scratch) / "waves.txt"
            dump.write_text("time v(ck)\n\n1e-11 2 1e-11 3\n")
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stopped:
                summarize.main([str(dump)])
            self.assertEqual(str(stopped.exception), f"{dump}: no complete data row")


if __name__ == "__main__":
    unittest.main()
