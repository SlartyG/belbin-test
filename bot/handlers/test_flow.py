from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

from bot.data.picture_paths import find_cover_image, find_role_image
from bot.tests.models import TestConfig
from bot.tests.registry import get_all_tests, get_favorite_tests, get_popular_tests, get_test

router = Router()

CAPTION_MAX = 1024


def _truncate_caption(text: str, max_len: int = CAPTION_MAX) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


class TestStates(StatesGroup):
    in_menu = State()
    answering = State()


def _start_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Каталог тестов")]],
        resize_keyboard=True,
    )


def _catalog_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Популярные", callback_data="catalog:popular")],
            [InlineKeyboardButton(text="Избранные", callback_data="catalog:favorite")],
            [InlineKeyboardButton(text="Посмотреть все тесты", callback_data="catalog:all")],
        ]
    )


def _tests_keyboard(tests: list[TestConfig]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=test.title, callback_data=f"test:start:{test.test_id}")] for test in tests]
    rows.append([InlineKeyboardButton(text="Назад в каталог", callback_data="catalog:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _score_keyboard(test: TestConfig, remaining: int, is_last_item: bool) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for value in range(0, test.max_points_per_block + 1):
        if is_last_item:
            is_active = value == remaining
        else:
            is_active = value <= remaining

        if is_active:
            button = InlineKeyboardButton(text=str(value), callback_data=f"score:{value}")
        else:
            # Telegram does not support truly disabled buttons, so we emulate it.
            button = InlineKeyboardButton(text="·", callback_data=f"score:locked:{value}")
        row.append(button)
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="Назад", callback_data="score:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _block_prompt(test: TestConfig, block_idx: int, item_idx: int, remaining: int) -> str:
    block = test.blocks[block_idx]
    item = block["items"][item_idx]
    return (
        f"{block['title']}\n\n"
        f"Утверждение {item_idx + 1} из {len(block['items'])}:\n{item}\n\n"
        f"Выберите балл кнопкой. Осталось баллов в блоке: {remaining}.\n"
        "Кнопки с точкой (·) недоступны."
    )


async def _ask_next_item(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    test = get_test(data["active_test_id"])
    if test is None:
        await message.answer("Не удалось загрузить тест. Вернитесь в каталог и попробуйте снова.")
        return
    block_idx = data["block_idx"]
    item_idx = data["item_idx"]
    current_block_scores = data["current_block_scores"]
    remaining = test.max_points_per_block - sum(current_block_scores)
    block_items_count = len(test.blocks[block_idx]["items"])
    is_last_item = item_idx == (block_items_count - 1)
    question_message_id = data.get("question_message_id")
    text = _block_prompt(test, block_idx, item_idx, remaining)
    markup = _score_keyboard(test, remaining, is_last_item)

    if question_message_id is None:
        sent = await message.answer(text, reply_markup=markup)
        await state.update_data(question_message_id=sent.message_id)
    else:
        await message.bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=question_message_id,
            text=text,
            reply_markup=markup,
        )


async def _apply_answer_value(message: Message, state: FSMContext, value: int) -> None:
    data = await state.get_data()
    test = get_test(data["active_test_id"])
    if test is None:
        await message.answer("Не удалось продолжить тест. Вернитесь в каталог.")
        await state.set_state(TestStates.in_menu)
        return

    block_idx = data["block_idx"]
    item_idx = data["item_idx"]
    current_block_scores = data["current_block_scores"]

    if sum(current_block_scores) + value > test.max_points_per_block:
        await message.answer(
            f"Сумма баллов в блоке не может превышать {test.max_points_per_block}. Выберите другое значение."
        )
        await _ask_next_item(message, state)
        return

    current_block_scores.append(value)
    item_idx += 1

    block_items_count = len(test.blocks[block_idx]["items"])
    if item_idx < block_items_count:
        await state.update_data(item_idx=item_idx, current_block_scores=current_block_scores)
        await _ask_next_item(message, state)
        return

    block_sum = sum(current_block_scores)
    if block_sum != test.max_points_per_block:
        await message.answer(
            f"Блок заполнен, но сумма равна {block_sum}. Нужно ровно {test.max_points_per_block}. "
            "Давайте заполним блок заново."
        )
        await state.update_data(item_idx=0, current_block_scores=[])
        await _ask_next_item(message, state)
        return

    all_blocks_scores = data["all_blocks_scores"]
    all_blocks_scores.append(current_block_scores)
    block_idx += 1

    if block_idx < len(test.blocks):
        await state.update_data(
            block_idx=block_idx, item_idx=0, current_block_scores=[], all_blocks_scores=all_blocks_scores
        )
        await _ask_next_item(message, state)
        return

    question_message_id = data.get("question_message_id")
    if question_message_id is not None:
        try:
            await message.bot.delete_message(chat_id=message.chat.id, message_id=question_message_id)
        except TelegramBadRequest:
            pass

    caption: str
    result_photo: FSInputFile | None = None
    belbin_scores: dict[str, int] | None = None

    if test.test_id == "belbin":
        from bot.services.calculator import calculate_roles
        from bot.services.report import build_result_text as belbin_build_text
        from bot.services.report import pick_result_image_role_code

        belbin_scores = calculate_roles(all_blocks_scores)
        caption = _truncate_caption(belbin_build_text(belbin_scores))
        role_code = pick_result_image_role_code(belbin_scores)
        path = find_role_image(role_code)
        if path is not None:
            result_photo = FSInputFile(path)
    else:
        raw = test.result_builder(all_blocks_scores) if test.result_builder is not None else "Результаты рассчитаны."
        caption = _truncate_caption(raw)

    if result_photo is not None:
        await message.answer_photo(result_photo, caption=caption)
    else:
        await message.answer(caption)

    if belbin_scores is not None:
        from bot.services.report import build_dominant_role_followup

        followup = build_dominant_role_followup(belbin_scores)
        if followup:
            await message.answer(followup)

    await state.clear()
    await state.set_state(TestStates.in_menu)
    await message.answer("Можете выбрать следующий тест в каталоге.", reply_markup=_start_keyboard())


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    intro = (
        "Добро пожаловать в бот с психологическими и командными тестами.\n\n"
        "Вы можете открыть каталог тестов, выбрать нужную категорию и запустить тест."
    )
    await state.set_state(TestStates.in_menu)
    await state.clear()
    await state.set_state(TestStates.in_menu)
    await message.answer(intro, reply_markup=_start_keyboard())


@router.message(TestStates.in_menu, F.text == "Каталог тестов")
async def open_catalog(message: Message) -> None:
    await message.answer("Каталог тестов:", reply_markup=_catalog_keyboard())


@router.callback_query(F.data == "catalog:back")
async def catalog_back(callback: CallbackQuery) -> None:
    await callback.message.answer("Каталог тестов:", reply_markup=_catalog_keyboard())
    await callback.answer()


@router.callback_query(F.data.in_({"catalog:popular", "catalog:favorite", "catalog:all"}))
async def show_test_list(callback: CallbackQuery) -> None:
    if callback.data == "catalog:popular":
        tests = get_popular_tests()
        title = "Популярные тесты:"
    elif callback.data == "catalog:favorite":
        tests = get_favorite_tests()
        title = "Избранные тесты:"
    else:
        tests = get_all_tests()
        title = "Все тесты:"

    if not tests:
        await callback.message.answer(f"{title}\nПока пусто.")
    else:
        await callback.message.answer(title, reply_markup=_tests_keyboard(tests))
    await callback.answer()


@router.callback_query(F.data.startswith("test:start:"))
async def start_selected_test(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, test_id = callback.data.split(":")
    test = get_test(test_id)
    if test is None:
        await callback.message.answer("Тест не найден.")
        await callback.answer()
        return

    await state.set_state(TestStates.answering)
    await state.set_data(
        {
            "active_test_id": test.test_id,
            "block_idx": 0,
            "item_idx": 0,
            "all_blocks_scores": [],
            "current_block_scores": [],
        }
    )
    intro_caption = _truncate_caption(
        f"{test.title}\n\n{test.short_description}\n\nИнструкция:\n{test.instructions}"
    )
    cover_path = find_cover_image() if test.test_id == "belbin" else None
    if cover_path is not None:
        await callback.message.answer_photo(FSInputFile(cover_path), caption=intro_caption)
    else:
        await callback.message.answer(intro_caption)
    await _ask_next_item(callback.message, state)
    await callback.answer()


@router.callback_query(TestStates.answering, F.data.startswith("score:locked:"))
async def score_locked(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    test = get_test(data.get("active_test_id", ""))
    if test is None:
        await callback.answer("Тест не активен.", show_alert=True)
        return
    current_block_scores = data.get("current_block_scores", [])
    remaining = test.max_points_per_block - sum(current_block_scores)
    await callback.answer(f"Недоступно. Осталось баллов: {remaining}.", show_alert=False)


@router.callback_query(TestStates.answering, F.data == "score:back")
async def score_back(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    test = get_test(data.get("active_test_id", ""))
    if test is None:
        await callback.answer("Тест не активен.", show_alert=True)
        return

    current_block_scores = data.get("current_block_scores", [])
    item_idx = data.get("item_idx", 0)
    if not current_block_scores or item_idx == 0:
        question_message_id = data.get("question_message_id")
        if question_message_id is not None:
            await callback.message.bot.edit_message_text(
                chat_id=callback.message.chat.id,
                message_id=question_message_id,
                text="Тест отменен.",
                reply_markup=None,
            )
        await state.clear()
        await state.set_state(TestStates.in_menu)
        await callback.message.answer("Тест отменен. Вы можете выбрать другой тест в каталоге.", reply_markup=_start_keyboard())
        await callback.answer("Тест отменен.")
        return

    current_block_scores.pop()
    await state.update_data(item_idx=item_idx - 1, current_block_scores=current_block_scores)
    await _ask_next_item(callback.message, state)
    await callback.answer("Последний ответ удален.")


@router.callback_query(TestStates.answering, F.data.startswith("score:"))
async def process_score_click(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.data is None:
        await callback.answer()
        return
    try:
        _, raw_value = callback.data.split(":")
        value = int(raw_value)
    except (ValueError, TypeError):
        await callback.answer("Некорректный выбор.", show_alert=True)
        return
    await _apply_answer_value(callback.message, state, value)
    await callback.answer()

@router.message(TestStates.answering)
async def process_answer_text_fallback(message: Message) -> None:
    await message.answer("Во время теста используйте кнопки с баллами под вопросом.")

