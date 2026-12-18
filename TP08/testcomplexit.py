import unittest
from complexit import ComplexIt


class ComplexTestCase(unittest.TestCase):
    """Tests for `complexit.py`."""

    def test_addition(self):
        """Test complex addition"""
        a = ComplexIt(1, 2)
        b = ComplexIt(2, 2)
        c = ComplexIt(3, 4)
        self.assertEqual(a + b, c)
        self.assertNotEqual(a + b, 0)
        self.assertTrue(a + b == c)

    def test_subtraction(self):
        """Test complex subtraction"""
        a = ComplexIt(3, 4)
        b = ComplexIt(2, 2)
        c = ComplexIt(1, 2)
        self.assertEqual(a - b, c)
        self.assertNotEqual(a - b, 0)

    def test_multiplication(self):
        """Test complex multiplication"""
        a = ComplexIt(1, 2)
        b = ComplexIt(3, 4)
        c = ComplexIt(-5, 10)
        self.assertEqual(a * b, c)

    def test_division(self):
        """Test complex division"""
        a = ComplexIt(-5, 10)
        b = ComplexIt(3, 4)
        c = ComplexIt(1, 2)
        self.assertEqual(a / b, c)

    def test_abs(self):
        """Test modulus"""
        self.assertEqual(abs(ComplexIt(3, 4)), 5.0)

    def test_neg(self):
        """Test negation"""
        self.assertEqual(-ComplexIt(1, -2), ComplexIt(-1, 2))

    def test_equality(self):
        """Test == and !="""
        self.assertTrue(ComplexIt(1, 2) == ComplexIt(1, 2))
        self.assertTrue(ComplexIt(1, 2) != ComplexIt(2, 1))

    def test_add_number(self):
        """Test addition with a real number"""
        self.assertEqual(ComplexIt(1, 2) + 4.5, ComplexIt(5.5, 2))

    def test_pow_not_implemented(self):
        """Test that ** raises NotImplementedError"""
        with self.assertRaises(NotImplementedError):
            ComplexIt(1, 2) ** 2


if __name__ == '__main__':
    unittest.main()