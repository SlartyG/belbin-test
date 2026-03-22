from bot.data.scoring_map import BLOCK_ROLE_ITEM_INDEXES, ROLE_CODES


def validate_points(raw_value: str) -> int:
    try:
        value = int(raw_value.strip())
    except ValueError as exc:
        raise ValueError("Введите целое число от 0 до 10.") from exc

    if value < 0 or value > 10:
        raise ValueError("Значение должно быть в диапазоне от 0 до 10.")
    return value


def calculate_roles(block_answers: list[list[int]]) -> dict[str, int]:
    scores = {code: 0 for code in ROLE_CODES}
    for block_idx, block in enumerate(block_answers):
        mapping = BLOCK_ROLE_ITEM_INDEXES[block_idx]
        for role_idx, item_idx in enumerate(mapping):
            role_code = ROLE_CODES[role_idx]
            scores[role_code] += block[item_idx]
    return scores

