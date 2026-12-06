import pathlib
import unittest

from logparser import classify, parse, parse_file

SAMPLES = pathlib.Path(__file__).parent.parent / "samples"


class ParserTest(unittest.TestCase):
    def test_zero_counts_are_not_errors(self):
        for line in ["0 errors, 0 warnings", "Errors: 0", "completed with no errors"]:
            self.assertIsNone(classify(line), line)

    def test_nonzero_counts_and_java_exceptions_are_errors(self):
        self.assertEqual(classify("finished with errors: 10"), "ERROR")
        self.assertEqual(classify("java.lang.OutOfMemoryError: Java heap space"), "ERROR")

    def test_repeated_messages_are_merged_with_line_numbers(self):
        issues = parse_file(SAMPLES / "drc_run.log")
        self.assertEqual([i.level for i in issues], ["FATAL", "ERROR"])
        disk = issues[1]
        self.assertEqual((disk.count, disk.first_line, disk.last_line), (3, 6, 8))

    def test_warning_level_is_opt_in(self):
        lines = ["WARNING layer empty"]
        self.assertEqual(parse(lines), [])
        self.assertEqual(len(parse(lines, min_level="WARNING")), 1)

    def test_lines_taken_from_real_tool_output(self):
        for line in ["Result: Netlists do not match.",
                     "Circuit 1 contains 4 nets,    Circuit 2 contains 5 nets. *** MISMATCH ***",
                     "File no_such_cell.mag couldn't be read",
                     "No such file or directory"]:
            self.assertEqual(classify(line), "ERROR", line)
        self.assertIsNone(classify("Netlists match uniquely."))


if __name__ == "__main__":
    unittest.main()
