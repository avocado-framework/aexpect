# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
# See LICENSE for more details.
#
# Copyright: Red Hat Inc. 2024
# Author: Lukas Doktor <ldoktor@redhat.com>

# selftests pylint: disable=C0111,C0111

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aexpect.utils import astring, path


class FindCommand(unittest.TestCase):

    def test_home_directory(self):
        """Expand the home directory before searching later PATH entries."""
        with tempfile.TemporaryDirectory() as home:
            local = Path(home) / ".local" / "bin"
            local.mkdir(parents=True)
            command = local / "example-command"
            fallback = Path(home) / command.name
            for executable in (command, fallback):
                executable.touch(mode=0o755)
            search = os.pathsep.join(["~/.local/bin", home])
            with patch.dict(os.environ, HOME=home, PATH=search):
                self.assertEqual(path.find_command(command.name), str(command))
                self.assertEqual(
                    path.find_command("~/.local/bin/example-command"),
                    str(command),
                )
                self.assertEqual(os.environ["PATH"], search)

    def test_missing_command(self):
        """Preserve the supplied fallback and the original command name."""
        missing = "~/missing-aexpect-command"
        with tempfile.TemporaryDirectory() as home:
            with patch.dict(os.environ, HOME=home, PATH="~/bin"):
                self.assertEqual(
                    path.find_command(missing, "fallback"), "fallback"
                )
                with self.assertRaises(path.CmdNotFoundError) as error:
                    path.find_command(missing)
                self.assertEqual(error.exception.cmd, missing)


class Astring(unittest.TestCase):

    def test_strip_console_codes(self):
        """
        Try various strip_console_codes
        """
        strip = astring.strip_console_codes
        self.assertEqual(
            "simple color test", strip("simple\x1b[33;1m color \x1b[0mtest")
        )
        self.assertEqual("", strip("\x1bskip-full-text"))
        self.assertEqual("ignores last", strip("ignores last\x1bbad"))
        self.assertEqual(
            "skips c [!p and ]104",
            strip("\x1b[?7hskips\x1bc c \x1b[!p[!p and ]104\x1b]104"),
        )
        self.assertRaisesRegex(
            ValueError,
            "only is not included",
            strip,
            "ignores\x1bonly\x1blast\x1bbad",
        )
        self.assertRaisesRegex(
            ValueError,
            "invalid-prefix.*included",
            strip,
            "\x1binvalid-prefix[33;1mconsole code must fail\x1b",
        )


if __name__ == "__main__":
    unittest.main()
