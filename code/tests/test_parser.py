import unittest
from parser import ParseError, parse_command, tokenize


class TestParser(unittest.TestCase):
    def test_simple_command(self):
        parsed = parse_command("say hello")
        self.assertEqual([w.value for w in parsed.commands[0].argv], ["say", "hello"])

    def test_quotes_keep_spaces(self):
        parsed = parse_command('say "hello world"')
        self.assertEqual([w.value for w in parsed.commands[0].argv], ["say", "hello world"])

    def test_single_quotes_disable_expansion(self):
        word = parse_command("say '$HOME'").commands[0].argv[1]
        self.assertEqual(word.parts, (("$HOME", False),))

    def test_pipe(self):
        parsed = parse_command("say hi -> wc -c")
        self.assertEqual(len(parsed.commands), 2)

    def test_redirections(self):
        parsed = parse_command("say hi > out.txt >> log.txt < in.txt")
        self.assertEqual([r.operator for r in parsed.commands[0].redirections], [">", ">>", "<"])

    def test_background(self):
        self.assertTrue(parse_command("sleep 1 &").background)

    def test_pipe_operator_inside_substitution_is_word(self):
        parsed = parse_command("say $(say hi -> wc -c)")
        self.assertEqual(len(parsed.commands), 1)
        self.assertIn("->", parsed.commands[0].argv[1].value)

    def test_bad_background_position(self):
        with self.assertRaises(ParseError):
            parse_command("sleep & 1")

    def test_unclosed_quote(self):
        with self.assertRaises(ParseError):
            tokenize("say 'missing")

    def test_missing_redirection_target(self):
        with self.assertRaises(ParseError):
            parse_command("say hello >")


if __name__ == "__main__":
    unittest.main()
