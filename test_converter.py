"""Проверка алгоритмов перевода и генерации заданий.  Запуск: python -m unittest -v"""
import unittest

import converter as cv
import tasks


class ConverterTests(unittest.TestCase):
    def check(self, number, src, dst, expected):
        self.assertEqual(cv.solve(number, src, dst).result, expected)

    def test_integers(self):
        self.check("45", 10, 2, "101101")
        self.check("101101", 2, 10, "45")
        self.check("255", 10, 16, "FF")
        self.check("A5", 16, 10, "165")
        self.check("101101", 2, 8, "55")
        self.check("7A", 16, 2, "1111010")
        self.check("25", 7, 3, "201")

    def test_fractions(self):
        self.check("0.625", 10, 2, "0.101")
        self.check("5.25", 10, 2, "101.01")
        self.check("10.11", 2, 10, "2.75")
        self.check("11.011", 2, 16, "3.6")
        self.check("1F.8", 16, 10, "31.5")

    def test_infinite_fraction_is_rounded(self):
        s = cv.solve("0.1", 10, 2)
        self.assertFalse(s.exact)
        self.assertEqual(s.result, "0.00011001")

    def test_comma_and_case(self):
        self.check("0,5", 10, 2, "0.1")
        self.check("ff", 16, 10, "255")

    def test_errors(self):
        for bad, base in [("", 2), ("12", 2), ("1G", 16), ("1.2.3", 10), (".", 10), ("9" * 40, 10)]:
            with self.assertRaises(cv.ConvError):
                cv.parse_number(bad, base)


class TaskTests(unittest.TestCase):
    def test_generated_tasks_are_consistent(self):
        for task_type in ("2>10", "10>2", "16>10", "10>16", "2>8", "16>2", "10>2f", "2>10f", "10>16f"):
            src, dst, _ = tasks.parse_type(task_type)
            for _ in range(50):
                g = tasks.generate(task_type)
                self.assertTrue(tasks.check_answer(g["answer"], g["answer"], dst))
                self.assertEqual(cv.solve(g["number"], src, dst).result, g["answer"])

    def test_check_answer(self):
        self.assertTrue(tasks.check_answer("0101101", "101101", 2))
        self.assertFalse(tasks.check_answer("101100", "101101", 2))

    def test_type_validation(self):
        self.assertTrue(tasks.valid_type("10>2f"))
        self.assertFalse(tasks.valid_type("10>99"))
        self.assertFalse(tasks.valid_type("abc"))
        self.assertFalse(tasks.valid_type("3>5f"))


if __name__ == "__main__":
    unittest.main()
