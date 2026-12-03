import contextlib
import io
import unittest

from mars_brain.cli import main


class CliTests(unittest.TestCase):
    def test_invalid_dimensions_return_configuration_error(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = main(["--width", "1", "--no-dashboard"])
        self.assertEqual(result, 2)
        self.assertIn("configuration error", output.getvalue().lower())

    def test_help_exits_cleanly(self):
        with self.assertRaises(SystemExit) as raised:
            main(["--help"])
        self.assertEqual(raised.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
