from bot.tests.belbin import BELBIN_TEST
from bot.tests.models import TestConfig

TESTS: dict[str, TestConfig] = {
    BELBIN_TEST.test_id: BELBIN_TEST,
}


def get_test(test_id: str) -> TestConfig | None:
    return TESTS.get(test_id)


def get_popular_tests() -> list[TestConfig]:
    return [test for test in TESTS.values() if test.is_popular]


def get_favorite_tests() -> list[TestConfig]:
    return [test for test in TESTS.values() if test.is_favorite]


def get_all_tests() -> list[TestConfig]:
    return list(TESTS.values())

