"""Reusable unittest assertion for synchronous calls that must preserve their arguments."""
from copy import deepcopy


def assert_preserved_cases(test, callers, cases):
    """Check each callable against every (positional arguments, expected return) pair."""
    callers, cases = tuple(callers), tuple(cases)
    test.assertTrue(callers, "supply at least one public caller")
    test.assertTrue(cases, "supply at least one contract example")
    for caller in callers:
        for index, (arguments, expected) in enumerate(cases):
            with test.subTest(caller=caller.__name__, example=index):
                actual_arguments = deepcopy(arguments)
                before = deepcopy(actual_arguments)
                result = caller(*actual_arguments)
                test.assertEqual(result, expected)
                test.assertEqual(actual_arguments, before, "the caller's arguments changed")
