import unittest
from expansion import expand_text, expand_word
from parser import parse_command
from shell_state import ShellState


class TestExpansion(unittest.TestCase):
    def test_variable_expansion(self):
        state = ShellState(last_status=3, last_background_pid=77)
        state.set_variable("NAME", "Zaki")
        self.assertEqual(expand_text("hello $NAME ${NAME} $? $!", state), "hello Zaki Zaki 3 77")

    def test_single_quotes_are_literal(self):
        state = ShellState()
        state.set_variable("NAME", "Zaki")
        word = parse_command("say '$NAME'").commands[0].argv[1]
        self.assertEqual(expand_word(word, state), "$NAME")

    def test_command_substitution_callback(self):
        state = ShellState()
        self.assertEqual(expand_text("value=$(say hi)", state, lambda cmd: "hi\n"), "value=hi")


if __name__ == "__main__":
    unittest.main()
