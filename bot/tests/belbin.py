from bot.data.questions import BLOCKS
from bot.tests.models import TestConfig


BELBIN_TEST = TestConfig(
    test_id="belbin",
    title="Тест Белбина",
    short_description="Определяет ваши ведущие командные роли.",
    instructions=(
        "Тест состоит из 7 блоков по 8 утверждений.\n"
        "В каждом блоке распределите 10 баллов между утверждениями.\n"
        "Выбирайте баллы кнопками от 0 до 10.\n"
        "Сумма баллов в одном блоке не должна превышать 10 и в конце блока должна быть равна 10."
    ),
    blocks=BLOCKS,
    max_points_per_block=10,
    is_popular=True,
    is_favorite=True,
    result_builder=None,
)

