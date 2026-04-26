import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import httpx

API_URL = "http://localhost:8000"

bot = Bot(token="8666195204:AAEA7eFt7D7jdGOxXO-3lbIbJRxKhgYVN9c")
dp = Dispatcher()

user_tokens = {}
user_ingredients = {}


def get_main_keyboard():
    """Главная инлайн клавиатура"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🍸 Меню", callback_data="menu"),
                InlineKeyboardButton(text="💰 Баланс", callback_data="balance"),
            ],
            [
                InlineKeyboardButton(text="📜 История", callback_data="history"),
                InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
            ],
            [
                InlineKeyboardButton(text="🎁 Чаевые", callback_data="tip"),
                InlineKeyboardButton(text="🔄 Сброс", callback_data="reset"),
            ],
            [
                InlineKeyboardButton(
                    text="🎨 Смешать коктейль", callback_data="mix_menu"
                ),
                InlineKeyboardButton(text="🎫 Промокод", callback_data="promo_menu"),
            ],
            [
                InlineKeyboardButton(text="🔮 Секрет", callback_data="secret"),
                InlineKeyboardButton(text="🎉 Party", callback_data="party"),
                InlineKeyboardButton(text="⭐ Happy Hour", callback_data="happy_hour"),
            ],
        ]
    )
    return keyboard


def get_mix_keyboard():
    """Клавиатура для выбора ингредиентов"""
    ingredients = [
        "водка",
        "ром",
        "текила",
        "виски",
        "джин",
        "кола",
        "сок",
        "тоник",
        "лёд",
        "молоко",
        "абсент",
    ]

    keyboard_buttons = []
    for i in range(0, len(ingredients), 3):
        row = []
        for ing in ingredients[i : i + 3]:
            row.append(InlineKeyboardButton(text=ing, callback_data=f"ing_{ing}"))
        keyboard_buttons.append(row)

    keyboard_buttons.append(
        [InlineKeyboardButton(text="✅ Готово", callback_data="mix_done")]
    )
    keyboard_buttons.append(
        [InlineKeyboardButton(text="🗑 Очистить всё", callback_data="mix_clear")]
    )
    keyboard_buttons.append(
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back")]
    )

    return InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Регистрация нового пользователя"""
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{API_URL}/register")
        if response.status_code == 200:
            data = response.json()
            user_tokens[message.from_user.id] = data["token"]
            await message.answer(
                f'✨ Добро пожаловать в бар "Чёрный бармен"! ✨\n\n'
                f"Ваш ID: {data['id']}\n"
                f"Баланс: 100 монет\n\n"
                f"Используйте кнопки для навигации:\n\n"
                f"🎨 *Секретный ингредиент:* АБСЕНТ!\n"
                f"🍸 *Доступные ингредиенты:* водка, ром, текила, виски, джин, кола, сок, тоник, лёд, молоко, абсент\n"
                f"🔮 *Секретные рецепты с абсентом:*\n"
                f"• водка + абсент = Чёрный монах\n"
                f"• ром + абсент + кола = Карибский вампир\n"
                f"• джин + абсент + тоник = Зелёная фея\n"
                f"• молоко + абсент = Белая магия",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        else:
            await message.answer("❌ Ошибка регистрации. Попробуйте позже.")


@dp.message(Command("mix"))
async def mix_command(message: types.Message):
    """Команда для смешивания коктейля"""
    token = user_tokens.get(message.from_user.id)
    if not token:
        await message.answer("❌ Сначала используйте /start")
        return

    user_ingredients[message.from_user.id] = []

    await message.answer(
        "🎨 *Смешивание коктейля*\n\n"
        "📝 *Текущий состав:* пока ничего не выбрано\n\n"
        "Выберите ингредиенты для вашего коктейля.\n"
        "После выбора нажмите «✅ Готово»\n\n"
        "🍸 *Базовые рецепты:*\n"
        "• водка + лёд = Русский\n"
        "• водка + сок = Отвёртка\n"
        "• ром + кола + лёд = Куба Либре\n"
        "• джин + тоник + лёд = Джин-тоник\n"
        "• виски + кола + лёд = Виски-кола\n"
        "• текила + сок + лёд = Маргарита\n"
        "• водка + молоко + лёд = Белый русский\n\n"
        "🔮 *Секретные рецепты с АБСЕНТОМ:*\n"
        "• водка + абсент = Чёрный монах\n"
        "• ром + абсент + кола = Карибский вампир\n"
        "• джин + абсент + тоник = Зелёная фея\n"
        "• молоко + абсент = Белая магия",
        parse_mode="Markdown",
        reply_markup=get_mix_keyboard(),
    )


@dp.callback_query(lambda c: c.data == "mix_menu")
async def mix_menu(callback: types.CallbackQuery):
    """Открыть меню смешивания"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    user_ingredients[callback.from_user.id] = []

    await callback.message.edit_text(
        "🎨 *Смешивание коктейля*\n\n"
        "📝 *Текущий состав:* пока ничего не выбрано\n\n"
        "Выберите ингредиенты для вашего коктейля.\n"
        "После выбора нажмите «✅ Готово»\n\n"
        "🍸 *Базовые рецепты:*\n"
        "• водка + лёд = Русский\n"
        "• водка + сок = Отвёртка\n"
        "• ром + кола + лёд = Куба Либре\n"
        "• джин + тоник + лёд = Джин-тоник\n"
        "• виски + кола + лёд = Виски-кола\n"
        "• текила + сок + лёд = Маргарита\n"
        "• водка + молоко + лёд = Белый русский\n\n"
        "🔮 *Секретные рецепты с АБСЕНТОМ:*\n"
        "• водка + абсент = Чёрный монах\n"
        "• ром + абсент + кола = Карибский вампир\n"
        "• джин + абсент + тоник = Зелёная фея\n"
        "• молоко + абсент = Белая магия",
        parse_mode="Markdown",
        reply_markup=get_mix_keyboard(),
    )
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("ing_"))
async def add_ingredient(callback: types.CallbackQuery):
    """Добавить ингредиент в коктейль"""
    ingredient = callback.data.replace("ing_", "")

    if callback.from_user.id not in user_ingredients:
        user_ingredients[callback.from_user.id] = []

    user_ings = user_ingredients[callback.from_user.id]

    if ingredient in user_ings:
        await callback.answer(f"❌ {ingredient} уже добавлен!", show_alert=True)
        return

    user_ings.append(ingredient)
    user_ingredients[callback.from_user.id] = user_ings

    current = " + ".join(user_ings) if user_ings else "пока ничего не выбрано"
    await callback.answer(f"✅ Добавлен: {ingredient}", show_alert=False)

    try:
        await callback.message.edit_text(
            f"🎨 *Смешивание коктейля*\n\n"
            f"📝 *Текущий состав:* {current}\n\n"
            f"Выберите ингредиенты для вашего коктейля.\n"
            f"После выбора нажмите «✅ Готово»\n\n"
            f"🍸 *Базовые рецепты:*\n"
            f"• водка + лёд = Русский\n"
            f"• водка + сок = Отвёртка\n"
            f"• ром + кола + лёд = Куба Либре\n"
            f"• джин + тоник + лёд = Джин-тоник\n"
            f"• виски + кола + лёд = Виски-кола\n"
            f"• текила + сок + лёд = Маргарита\n"
            f"• водка + молоко + лёд = Белый русский\n\n"
            f"🔮 *Секретные рецепты с АБСЕНТОМ:*\n"
            f"• водка + абсент = Чёрный монах\n"
            f"• ром + абсент + кола = Карибский вампир\n"
            f"• джин + абсент + тоник = Зелёная фея\n"
            f"• молоко + абсент = Белая магия",
            parse_mode="Markdown",
            reply_markup=get_mix_keyboard(),
        )
    except:
        pass


@dp.callback_query(lambda c: c.data == "mix_clear")
async def clear_ingredients(callback: types.CallbackQuery):
    """Очистить все выбранные ингредиенты"""
    user_ingredients[callback.from_user.id] = []

    await callback.message.edit_text(
        "🎨 *Смешивание коктейля*\n\n"
        "📝 *Текущий состав:* пока ничего не выбрано\n\n"
        "Выберите ингредиенты для вашего коктейля.\n"
        "После выбора нажмите «✅ Готово»\n\n"
        "🍸 *Базовые рецепты:*\n"
        "• водка + лёд = Русский\n"
        "• водка + сок = Отвёртка\n"
        "• ром + кола + лёд = Куба Либре\n"
        "• джин + тоник + лёд = Джин-тоник\n"
        "• виски + кола + лёд = Виски-кола\n"
        "• текила + сок + лёд = Маргарита\n"
        "• водка + молоко + лёд = Белый русский\n\n"
        "🔮 *Секретные рецепты с АБСЕНТОМ:*\n"
        "• водка + абсент = Чёрный монах\n"
        "• ром + абсент + кола = Карибский вампир\n"
        "• джин + абсент + тоник = Зелёная фея\n"
        "• молоко + абсент = Белая магия",
        parse_mode="Markdown",
        reply_markup=get_mix_keyboard(),
    )
    await callback.answer("🗑 Все ингредиенты удалены!", show_alert=False)


@dp.callback_query(lambda c: c.data == "mix_done")
async def mix_done(callback: types.CallbackQuery):
    """Завершить смешивание и приготовить коктейль"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    ingredients = user_ingredients.get(callback.from_user.id, [])

    if not ingredients:
        await callback.answer(
            "❌ Вы не выбрали ни одного ингредиента!", show_alert=True
        )
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(
            f"{API_URL}/mix", headers=headers, json={"ingredients": ingredients}
        )

        data = response.json()

        if response.status_code == 200 and data.get("status") == "ok":
            user_ingredients[callback.from_user.id] = []

            await callback.message.edit_text(
                f"🍹 *Коктейль приготовлен!* 🍹\n\n"
                f"📝 *Название:* {data['drink']}\n"
                f"💰 *Цена:* {data['price']} монет\n"
                f"💵 *Остаток:* {data['balance']} монет\n"
                f"😊 *Настроение бармена:* {data['mood_level']}\n\n"
                f"✨ Отличный выбор! ✨",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif data.get("error") == "unknown_recipe":
            await callback.message.edit_text(
                f"❌ *Неизвестный рецепт!* ❌\n\n"
                f"📝 Ваши ингредиенты: {', '.join(ingredients)}\n\n"
                f"💡 *Попробуйте другие комбинации:*\n"
                f"• водка + лёд\n"
                f"• водка + сок\n"
                f"• ром + кола + лёд\n"
                f"• джин + тоник + лёд\n"
                f"• виски + кола + лёд\n"
                f"🔮 *Секретные рецепты с абсентом:*\n"
                f"• водка + абсент\n"
                f"• ром + абсент + кола\n"
                f"• джин + абсент + тоник\n"
                f"• молоко + абсент",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
            user_ingredients[callback.from_user.id] = []
        elif data.get("error") == "insufficient_funds":
            await callback.message.edit_text(
                f"❌ *Недостаточно средств!* ❌\n\n"
                f"💰 Нужно: {data['price']} монет\n"
                f"💵 У вас: {data['balance']} монет\n\n"
                f"💡 *Как заработать:*\n"
                f"• Используйте /start для нового аккаунта\n"
                f"• Заказывайте более дешёвые напитки",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif data.get("error") == "unknown_ingredient":
            await callback.message.edit_text(
                f"❌ *Неизвестный ингредиент!* ❌\n\n"
                f"📝 Доступные ингредиенты:\n"
                f"водка, ром, текила, виски, джин, кола, сок, тоник, лёд, молоко, абсент",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "promo_menu")
async def promo_menu(callback: types.CallbackQuery):
    """Меню промокодов"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🎫 ANTIHACK", callback_data="promo_ANTIHACK"
                ),
                InlineKeyboardButton(text="💰 RICHBOY", callback_data="promo_RICHBOY"),
            ],
            [
                InlineKeyboardButton(
                    text="🍺 FREESHOT", callback_data="promo_FREESHOT"
                ),
                InlineKeyboardButton(
                    text="😊 GOODMOOD", callback_data="promo_GOODMOOD"
                ),
            ],
            [
                InlineKeyboardButton(text="🌙 NIGHT", callback_data="promo_NIGHT"),
                InlineKeyboardButton(text="👑 LEGEND", callback_data="promo_LEGEND"),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back")],
        ]
    )

    await callback.message.edit_text(
        "🎫 *Промокоды*\n\n"
        "Выберите промокод из списка:\n\n"
        "📋 *Доступные промокоды:*\n"
        "• ANTIHACK - +10 монет\n"
        "• RICHBOY - +50 монет\n"
        "• FREESHOT - бесплатный напиток\n"
        "• GOODMOOD - улучшение настроения\n"
        "• NIGHT - открывает ночное меню\n"
        "• LEGEND - повышает ранг до Легенда\n\n"
        "⚠️ Промо-система может быть недоступна (404)",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("promo_"))
async def activate_promo(callback: types.CallbackQuery):
    """Активировать промокод из кнопки"""
    code = callback.data.replace("promo_", "")
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(
            f"{API_URL}/promo", headers=headers, json={"code": code}
        )

        if response.status_code == 404:
            await callback.message.answer(
                f"❌ *Промо-система недоступна!*\n\n"
                f"Промокод {code} не может быть активирован.\n\n"
                f"💡 Администратор может включить промокоды через админку.",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif response.status_code == 200:
            data = response.json()
            if data.get("status") == "ok":
                await callback.message.answer(
                    f"✅ *Промокод активирован!*\n\n"
                    f"🎫 Код: {data['code']}\n"
                    f"💰 Баланс: {data['balance']} монет\n"
                    f"😊 Настроение: {data['mood_level']}",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard(),
                )
            else:
                error = data.get("error")
                if error == "already_used":
                    await callback.message.answer(
                        f"❌ *Промокод уже использован!*",
                        parse_mode="Markdown",
                        reply_markup=get_main_keyboard(),
                    )
                elif error == "invalid_code":
                    await callback.message.answer(
                        f"❌ *Недействительный промокод!*",
                        parse_mode="Markdown",
                        reply_markup=get_main_keyboard(),
                    )
        else:
            await callback.message.answer(
                f"❌ *Ошибка!* Статус: {response.status_code}",
                reply_markup=get_main_keyboard(),
            )

    await callback.answer()


@dp.message(Command("promo"))
async def promo_command(message: types.Message):
    """Команда для активации промокода вручную"""
    args = message.text.split()
    if len(args) < 2:
        await message.answer(
            "🎫 *Как использовать промокод:*\n\n"
            "Отправьте `/promo КОД`\n"
            "Пример: `/promo ANTIHACK`\n\n"
            "📋 *Доступные коды:*\n"
            "ANTIHACK, RICHBOY, FREESHOT, GOODMOOD, NIGHT, LEGEND",
            parse_mode="Markdown",
        )
        return

    code = args[1].upper()
    token = user_tokens.get(message.from_user.id)

    if not token:
        await message.answer("❌ Сначала используйте /start")
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(
            f"{API_URL}/promo", headers=headers, json={"code": code}
        )

        if response.status_code == 404:
            await message.answer(
                f"❌ *Промо-система недоступна!*\n\nПромокод {code} не активирован.",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif response.status_code == 200:
            data = response.json()
            if data.get("status") == "ok":
                await message.answer(
                    f"✅ *Промокод {code} активирован!*\n\n"
                    f"💰 Новый баланс: {data['balance']} монет\n"
                    f"😊 Настроение бармена: {data['mood_level']}",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard(),
                )
            else:
                await message.answer(
                    f"❌ *Ошибка:* {data.get('error')}",
                    parse_mode="Markdown",
                    reply_markup=get_main_keyboard(),
                )
        else:
            await message.answer(
                f"❌ *Ошибка активации*\nСтатус: {response.status_code}",
                reply_markup=get_main_keyboard(),
            )


@dp.callback_query(lambda c: c.data == "secret")
async def get_secret(callback: types.CallbackQuery):
    """Секретный эндпоинт"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/secret", headers=headers)

        if response.status_code == 200:
            data = response.json()
            await callback.message.answer(
                f"🔮 *СЕКРЕТ РАСКРЫТ!* 🔮\n\n"
                f"```\n{data['secret']}\n```\n\n"
                f"✨ *{data['message']}* ✨",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif response.status_code == 429:
            await callback.message.answer(
                f"🔒 *Секрет недоступен*\n\n"
                f"🎯 Нужно выпить 5 уникальных напитков!\n\n"
                f"💡 Пробуйте разные напитки из меню и смешивайте коктейли!\n"
                f"🔮 Особенно интересные комбинации получаются с абсентом...",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "party")
async def party_mode(callback: types.CallbackQuery):
    """Пати режим"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/party", headers=headers)

        data = response.json()

        if data.get("status") == "ok":
            await callback.message.answer(
                f"🎉 *{data['message']}* 🎉\n\n" f"😊 Настроение: {data['mood_level']}",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        else:
            await callback.answer(
                f"Нужно улучшить настроение бармена чаевыми!", show_alert=True
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "happy_hour")
async def happy_hour(callback: types.CallbackQuery):
    """Счастливый час"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/happy_hour", headers=headers)

        data = response.json()

        if data.get("discount", 0) > 0:
            await callback.message.answer(
                f"⭐ *{data['message']}* ⭐\n\n" f"🎁 Скидка: {data['discount']}%!",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        else:
            await callback.message.answer(
                f"{data['message']}\n\n" f"🌙 Приходите в полночь (23:00 - 05:59)!",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "menu")
async def show_menu(callback: types.CallbackQuery):
    """Показать меню"""
    token = user_tokens.get(callback.from_user.id)
    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/menu", headers=headers)

        if response.status_code == 200:
            data = response.json()
            menu_text = f"📋 *Меню*\n\n"
            menu_text += f"💰 Баланс: {data['balance']} монет\n"
            menu_text += f"😊 Настроение: {data['mood_level']}\n\n"
            menu_text += "*Напитки:*\n"

            keyboard_buttons = []
            for drink in data["drinks"]:
                menu_text += f"• {drink['name']} - {drink['price']}💰\n"
                keyboard_buttons.append(
                    [
                        InlineKeyboardButton(
                            text=f"🍹 {drink['name']}",
                            callback_data=f"order_{drink['name']}",
                        )
                    ]
                )

            keyboard_buttons.append(
                [InlineKeyboardButton(text="◀️ Назад", callback_data="back")]
            )

            await callback.message.edit_text(
                menu_text,
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard_buttons),
            )
        else:
            await callback.answer("Ошибка получения меню", show_alert=True)

    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("order_"))
async def order_drink(callback: types.CallbackQuery):
    """Заказать напиток"""
    drink_name = callback.data.replace("order_", "")
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(
            f"{API_URL}/order", headers=headers, json={"name": drink_name}
        )

        data = response.json()

        if data.get("status") == "ok":
            await callback.answer(f"✅ Заказан {drink_name}!", show_alert=False)
            await callback.message.answer(
                f"🍹 *{drink_name}* готов!\n"
                f"💰 Цена: {data['price']}💰\n"
                f"💵 Остаток: {data['balance']}💰\n"
                f"😊 Настроение: {data['mood_level']}",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif data.get("error") == "insufficient_funds":
            await callback.answer(
                f"❌ Недостаточно средств! Нужно {data['price']}💰", show_alert=True
            )
        elif data.get("error") == "unknown_drink":
            await callback.answer("❌ Такого напитка нет в меню", show_alert=True)

    await callback.answer()


@dp.callback_query(lambda c: c.data == "balance")
async def show_balance(callback: types.CallbackQuery):
    """Показать баланс"""
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/balance", headers=headers)

        if response.status_code == 200:
            data = response.json()
            await callback.message.answer(
                f"💰 *Ваш баланс:* {data['balance']}💰\n"
                f"😊 *Настроение:* {data['mood_level']}",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "history")
async def show_history(callback: types.CallbackQuery):
    """Показать историю"""
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/history", headers=headers)

        if response.status_code == 200:
            data = response.json()

            if not data["orders"]:
                history_text = "📜 *История пуста*\n"
            else:
                history_text = "📜 *История:*\n\n"
                for order in data["orders"][-10:]:
                    history_text += (
                        f"• {order['drink']} - {order['price']}💰 ({order['method']})\n"
                    )

            history_text += f"\n💰 Баланс: {data['balance']}💰\n"
            history_text += f"😊 Настроение: {data['mood_level']}"

            await callback.message.answer(
                history_text, parse_mode="Markdown", reply_markup=get_main_keyboard()
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "profile")
async def show_profile(callback: types.CallbackQuery):
    """Показать профиль"""
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала используйте /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.get(f"{API_URL}/profile", headers=headers)

        if response.status_code == 200:
            data = response.json()

            profile_text = f"👤 *Профиль*\n\n"
            profile_text += f"🆔 ID: {data['id']}\n"
            profile_text += f"⭐ Ранг: {data['rank']}\n"
            profile_text += f"📊 Заказов: {data['total_orders']}\n"
            profile_text += f"🍸 Уникальных: {data['unique_drinks']}\n"
            if data["favorite_drink"]:
                profile_text += f"❤️ Любимый: {data['favorite_drink']}\n"

            await callback.message.answer(
                profile_text, parse_mode="Markdown", reply_markup=get_main_keyboard()
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "tip")
async def ask_tip(callback: types.CallbackQuery):
    """Запросить сумму чаевых"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1💰", callback_data="tip_1"),
                InlineKeyboardButton(text="2💰", callback_data="tip_2"),
                InlineKeyboardButton(text="3💰", callback_data="tip_3"),
            ],
            [
                InlineKeyboardButton(text="5💰", callback_data="tip_5"),
                InlineKeyboardButton(text="10💰", callback_data="tip_10"),
                InlineKeyboardButton(text="20💰", callback_data="tip_20"),
            ],
            [
                InlineKeyboardButton(text="50💰", callback_data="tip_50"),
                InlineKeyboardButton(text="100💰", callback_data="tip_100"),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back")],
        ]
    )

    await callback.message.edit_text(
        "💵 *Сколько чаевых оставить?*\n\n"
        "💡 5+💰 - бармен счастлив\n"
        "💡 10+💰 - бармен в восторге!",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("tip_"))
async def give_tip(callback: types.CallbackQuery):
    """Оставить чаевые"""
    amount = int(callback.data.split("_")[1])
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала /start", show_alert=True)
        return

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(
            f"{API_URL}/tip", headers=headers, json={"amount": amount}
        )

        data = response.json()

        if data.get("status") == "ok":
            mood_effect = (
                "🎉 Бармен в восторге!" if amount >= 10 else "🙂 Бармен доволен"
            )
            await callback.answer(f"✅ {amount}💰!", show_alert=False)
            await callback.message.answer(
                f"💝 *Спасибо!*\n\n"
                f"💰 Оставлено: {amount}💰\n"
                f"💵 Остаток: {data['balance']}💰\n"
                f"😊 Настроение: {data['mood_level']}\n"
                f"{mood_effect}",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )
        elif data.get("error") == "insufficient_funds":
            await callback.answer(f"❌ Недостаточно средств!", show_alert=True)
        elif data.get("error") == "invalid_amount":
            await callback.answer(f"❌ Некорректная сумма!", show_alert=True)

    await callback.answer()


@dp.callback_query(lambda c: c.data == "reset")
async def reset_account(callback: types.CallbackQuery):
    """Сбросить аккаунт"""
    token = user_tokens.get(callback.from_user.id)

    if not token:
        await callback.answer("Сначала /start", show_alert=True)
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data="confirm_reset"),
                InlineKeyboardButton(text="❌ Нет", callback_data="back"),
            ]
        ]
    )

    await callback.message.edit_text(
        "⚠️ *Сбросить аккаунт?*\n\nБаланс станет 100💰, прогресс потеряется.",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )
    await callback.answer()


@dp.callback_query(lambda c: c.data == "confirm_reset")
async def confirm_reset(callback: types.CallbackQuery):
    """Подтвердить сброс"""
    token = user_tokens.get(callback.from_user.id)

    async with httpx.AsyncClient() as client:
        headers = {"Authorization": f"Bearer {token}"}
        response = await client.post(f"{API_URL}/reset", headers=headers)

        if response.status_code == 200:
            if callback.from_user.id in user_ingredients:
                del user_ingredients[callback.from_user.id]

            await callback.message.answer(
                "✅ *Аккаунт сброшен!*\n\n💰 Баланс: 100💰",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(),
            )

    await callback.answer()


@dp.callback_query(lambda c: c.data == "back")
async def back_to_main(callback: types.CallbackQuery):
    """Вернуться в главное меню"""
    await callback.message.edit_text(
        "🍸 *Чёрный бармен*\n\n"
        "✨ *Советы:*\n"
        "• Смешивайте ингредиенты\n"
        "• Оставляйте чаевые\n"
        "• Пробуйте разные напитки\n"
        "• АБСЕНТ открывает секреты!\n\n"
        "Выберите действие:",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(),
    )
    await callback.answer()


async def main():
    """Запуск бота"""
    print("🤖 Бот 'Чёрный бармен' запущен...")
    print("📝 Команды: /start, /mix, /promo")
    print("🔮 Секреты с абсентом готовы!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
