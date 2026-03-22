from bot.data.role_paraphrases import ROLE_PARAPHRASE
from bot.data.scoring_map import ROLE_CODES, ROLE_NAMES


def build_result_text(role_scores: dict[str, int]) -> str:
    """Текст итога: доминирующая роль + список баллов (без суммы баллов и без описаний ролей)."""
    sorted_scores = sorted(role_scores.items(), key=lambda x: x[1], reverse=True)
    if not sorted_scores:
        return "Нет данных для расчёта."

    top_score = sorted_scores[0][1]
    top_roles = [code for code, score in sorted_scores if score == top_score]

    # Одна «картинка результата» — по первой доминирующей роли в порядке ROLE_CODES
    dominant_for_title = top_roles[0]
    for code in ROLE_CODES:
        if code in top_roles:
            dominant_for_title = code
            break

    if len(top_roles) == 1:
        dominant_line = f"Доминирующая роль: {ROLE_NAMES[dominant_for_title]}"
    else:
        names = [ROLE_NAMES[c] for c in ROLE_CODES if c in top_roles]
        dominant_line = f"Доминирующие роли: {', '.join(names)}"

    lines = [
        dominant_line,
        "",
        "Ваши результаты теста Белбина:",
        "",
    ]
    for code, score in sorted_scores:
        lines.append(f"- {ROLE_NAMES[code]}: {score}")

    return "\n".join(lines)


def pick_result_image_role_code(role_scores: dict[str, int]) -> str:
    """Код роли для выбора файла картинки при ничьей — первый в порядке ROLE_CODES среди топ."""
    sorted_scores = sorted(role_scores.items(), key=lambda x: x[1], reverse=True)
    if not sorted_scores:
        return ROLE_CODES[0]
    top_score = sorted_scores[0][1]
    top_roles = {code for code, score in sorted_scores if score == top_score}
    for code in ROLE_CODES:
        if code in top_roles:
            return code
    return next(iter(top_roles))


def build_dominant_role_followup(role_scores: dict[str, int]) -> str:
    """
    Второе сообщение после результата: «Название роли» — вам свойственно …
    В кавычках — фактическое название доминирующей роли (из «Описание ролей.txt»).
    """
    sorted_scores = sorted(role_scores.items(), key=lambda x: x[1], reverse=True)
    if not sorted_scores:
        return ""

    top_score = sorted_scores[0][1]
    dominants = [code for code, score in sorted_scores if score == top_score]

    def _quoted_names(codes: list[str]) -> str:
        code_set = set(codes)
        return ", ".join(f"«{ROLE_NAMES[c]}»" for c in ROLE_CODES if c in code_set)

    if len(dominants) == 1:
        code = dominants[0]
        return f"«{ROLE_NAMES[code]}» — вам свойственно {ROLE_PARAPHRASE[code]}"

    primary = pick_result_image_role_code(role_scores)
    others = [c for c in ROLE_CODES if c in dominants and c != primary]
    names_other = ", ".join(ROLE_NAMES[c] for c in others)
    text = f"{_quoted_names(dominants)} — вам свойственно {ROLE_PARAPHRASE[primary]}"
    if names_other:
        text += f" На том же уровне баллов также сильно выражены роли: {names_other}."
    return text
