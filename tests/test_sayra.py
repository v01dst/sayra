import unittest

from sayra import run, SayraRuntimeError
from sayra.lexer import SayraSyntaxError


class TestSayra(unittest.TestCase):
    def out(self, src):
        return run(src)

    def test_arithmetic_precedence(self):
        self.assertEqual(self.out("print 1 + 2 * 3"), ["7"])
        self.assertEqual(self.out("print (1 + 2) * 3"), ["9"])
        self.assertEqual(self.out("print 10 % 3"), ["1"])
        self.assertEqual(self.out("print 7 / 2"), ["3.5"])

    def test_variables_and_assignment(self):
        src = "let x = 5\nx = x + 1\nprint x"
        self.assertEqual(self.out(src), ["6"])

    def test_strings_and_concat(self):
        self.assertEqual(self.out('print "a" + 1 + "b"'), ["a1b"])
        self.assertEqual(self.out('let s = "hi"\nprint s[0]'), ["h"])

    def test_if_else(self):
        src = 'let x = 3\nif x > 5 { print "big" } else { print "small" }'
        self.assertEqual(self.out(src), ["small"])

    def test_while_loop(self):
        src = "let i = 0\nlet s = 0\nwhile i < 5 { s = s + i\ni = i + 1 }\nprint s"
        self.assertEqual(self.out(src), ["10"])

    def test_functions_and_recursion(self):
        src = (
            "fn fib(n) { if n < 2 { return n } return fib(n-1) + fib(n-2) }\n"
            "print fib(10)"
        )
        self.assertEqual(self.out(src), ["55"])

    def test_lists_and_builtins(self):
        src = (
            "let xs = [1, 2, 3]\npush(xs, 4)\nprint len(xs)\n"
            "print xs[3]\nprint xs\nprint type(xs)"
        )
        self.assertEqual(self.out(src), ["4", "4", "[1, 2, 3, 4]", "list"])

    def test_range_and_logic(self):
        src = 'let total = 0\nlet i = 0\nwhile i < len(range(4)) { total = total + i\ni = i + 1 }\nprint total && true\nprint total'
        self.assertEqual(self.out(src), ["true", "6"])

    def test_comments(self):
        self.assertEqual(self.out("# comment\nprint 1 # trailing"), ["1"])

    def test_block_scope(self):
        src = "let x = 1\nif true { let x = 2\nprint x }\nprint x"
        self.assertEqual(self.out(src), ["2", "1"])

    def test_undefined_variable(self):
        with self.assertRaises(SayraRuntimeError):
            self.out("print nope")

    def test_division_by_zero(self):
        with self.assertRaises(SayraRuntimeError):
            self.out("print 1 / 0")

    def test_syntax_error(self):
        with self.assertRaises(SayraSyntaxError):
            self.out("let = 3")

    def test_arity_error(self):
        with self.assertRaises(SayraRuntimeError):
            self.out("fn f(a) { return a }\nprint f(1, 2)")

    def test_input_builtin(self):
        result = run('let name = input("who? ")\nprint "hi " + name',
                     input_fn=lambda prompt="": "sam")
        self.assertEqual(result, ["hi sam"])

    def test_for_loop_range(self):
        src = "let s = 0\nfor i in range(5) { s = s + i }\nprint s"
        self.assertEqual(self.out(src), ["10"])

    def test_for_over_list_and_string(self):
        src = 'let out = ""\nfor c in "abc" { out = out + c + "." }\nprint out\nfor x in [1, 2] { print x }'
        self.assertEqual(self.out(src), ["a.b.c.", "1", "2"])

    def test_for_bad_iterable(self):
        with self.assertRaises(SayraRuntimeError):
            self.out("for x in 5 { print x }")


if __name__ == "__main__":
    unittest.main()
