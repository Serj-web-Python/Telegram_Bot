import telebot
from telebot import types

bot = telebot.TeleBot('8302313900:AAHs1octo9OB9Xcc6GAjt0j09Rz56S7zkOw')
ADMIN_CHAT_ID = 1280624207  # Куда отправлять заявки на замер

# --- ЦЕНЫ (НАСТРОЙКИ) ---
PRICE_390 = 450
PRICE_500 = 635
PRICE_600 = 750

PRICE_CORNER = 200  # Цена за 1 доп. угол
PRICE_ROD_PK14 = 2700  # Цена за метр ПК-14
PRICE_ROD_PK15 = 1750  # Цена за метр ПК-15

# Освещение (цена за точку или за метр монтажа)
PRICE_LUSTRA = 500  # Монтаж люстры
PRICE_SPOT_GX53 = 500  # Монтаж светильника
PRICE_LIGHT_LINE = 2700  # Световая линия (за метр)
PRICE_TRACK = 1500  # Трек (за метр)

# Ссылки на фото карнизов (замените на свои URL или file_id)
PHOTO_RODS = 'AgACAgIAAxkBAAOwaWYmJm_F-uHGSQlRFIGmX6KrxlwAAnUOaxv-qDBLSnuQQ1enGfYBAAMCAAN5AAM4BA'
# Хранилище данных пользователей
user_data = {}


# --- ГЛАВНОЕ МЕНЮ ---
@bot.message_handler(commands=['start'])
def main(message):
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton('Перейти на сайт', url='https://vk.com/sergei_1980')
    markup.row(btn1)
    btn2 = types.InlineKeyboardButton('Рассчитать стоимость', callback_data='calc_start')
    btn3 = types.InlineKeyboardButton('Пригласить на замер', callback_data='zamer_start')
    markup.row(btn2, btn3)
    bot.send_message(message.chat.id, f'Привет, {message.from_user.first_name}. Чем могу помочь?', reply_markup=markup)


# ==========================================
# БЛОК 1: РАСЧЕТ СТОИМОСТИ
# ==========================================

# 1. Ввод площади
@bot.callback_query_handler(func=lambda call: call.data == 'calc_start')
def step_area(call):
    # Очищаем старые данные и создаем структуру
    user_data[call.message.chat.id] = {
        'lighting': {'lustra': 0, 'spots': 0, 'lines': 0, 'tracks': 0}
    }
    msg = bot.send_message(call.message.chat.id, 'Введите площадь комнаты (м2):')
    bot.register_next_step_handler(msg, get_area)


def get_area(message):
    try:
        area = float(message.text.replace(',', '.'))
        user_data[message.chat.id]['area'] = area
        msg = bot.send_message(message.chat.id, 'Сколько всего углов в комнате? (введите число):')
        bot.register_next_step_handler(msg, get_corners)
    except ValueError:
        msg = bot.send_message(message.chat.id, 'Нужно ввести число. Попробуйте снова (площадь):')
        bot.register_next_step_handler(msg, get_area)


# 2. Ввод углов
def get_corners(message):
    try:
        corners = int(message.text)
        user_data[message.chat.id]['corners'] = corners

        # Кнопки ширины
        markup = types.InlineKeyboardMarkup()
        btn1 = types.InlineKeyboardButton('До 390 см', callback_data='width_390')
        btn2 = types.InlineKeyboardButton('До 500 см', callback_data='width_500')
        btn3 = types.InlineKeyboardButton('До 600 см', callback_data='width_600')
        markup.row(btn1, btn2, btn3)
        bot.send_message(message.chat.id, 'Выберите ширину комнаты:', reply_markup=markup)
    except ValueError:
        msg = bot.send_message(message.chat.id, 'Введите целое число (количество углов):')
        bot.register_next_step_handler(msg, get_corners)


# 3. Выбор ширины -> Переход к карнизу
@bot.callback_query_handler(func=lambda call: call.data.startswith('width_'))
def step_width(call):
    chat_id = call.message.chat.id
    if call.data == 'width_390':
        user_data[chat_id]['price_m2'] = PRICE_390
        user_data[chat_id]['width_name'] = "до 3.9м"
    elif call.data == 'width_500':
        user_data[chat_id]['price_m2'] = PRICE_500
        user_data[chat_id]['width_name'] = "до 5.0м"
    elif call.data == 'width_600':
        user_data[chat_id]['price_m2'] = PRICE_600
        user_data[chat_id]['width_name'] = "до 6.0м"

    ask_rod_type(chat_id)


# 4. Выбор типа карниза
def ask_rod_type(chat_id):
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton('ПК-14', callback_data='rod_pk14')
    btn2 = types.InlineKeyboardButton('ПК-15', callback_data='rod_pk15')
    markup.row(btn1, btn2)
    btn3 = types.InlineKeyboardButton('Не знаю какой', callback_data='rod_unknown')
    btn4 = types.InlineKeyboardButton('Без карниза', callback_data='rod_none')
    markup.row(btn3, btn4)

    bot.send_message(chat_id, 'Нужен ли скрытый карниз? Если да, выберите профиль:', reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith('rod_'))
def step_rod(call):
    chat_id = call.message.chat.id
    code = call.data

    if code == 'rod_none':
        user_data[chat_id]['rod_price'] = 0
        user_data[chat_id]['rod_len'] = 0
        user_data[chat_id]['rod_name'] = 'Нет'
        ask_lighting_menu(chat_id)  # Идем к освещению

    elif code == 'rod_unknown':
        # Скидываем фото и спрашиваем снова
        try:
            bot.send_photo(chat_id, PHOTO_RODS, caption="Вот так выглядят профили.\nПК-15 и ПК-14 оба имеют место для подсветки.")
        except:
            bot.send_message(chat_id, "[Здесь должно быть фото карнизов]")

        ask_rod_type(chat_id)  # Спрашиваем снова

    else:
        # Выбрали ПК-14 или ПК-15
        if code == 'rod_pk14':
            user_data[chat_id]['rod_price'] = PRICE_ROD_PK14
            user_data[chat_id]['rod_name'] = 'ПК-14'
        else:
            user_data[chat_id]['rod_price'] = PRICE_ROD_PK15
            user_data[chat_id]['rod_name'] = 'ПК-15'

        msg = bot.send_message(chat_id, 'Введите длину карниза в метрах (например 3.5):')
        bot.register_next_step_handler(msg, get_rod_len)


def get_rod_len(message):
    try:
        length = float(message.text.replace(',', '.'))
        user_data[message.chat.id]['rod_len'] = length
        ask_lighting_menu(message.chat.id)
    except ValueError:
        msg = bot.send_message(message.chat.id, 'Введите число (длину карниза):')
        bot.register_next_step_handler(msg, get_rod_len)


# 5. Освещение (Меню выбора)
def ask_lighting_menu(chat_id):
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton('Люстра', callback_data='light_lustra')
    btn2 = types.InlineKeyboardButton('Светильники GX-53', callback_data='light_spots')
    markup.row(btn1, btn2)
    btn3 = types.InlineKeyboardButton('Световые линии', callback_data='light_lines')
    btn4 = types.InlineKeyboardButton('Трековое освещение', callback_data='light_tracks')
    markup.row(btn3, btn4)
    btn_done = types.InlineKeyboardButton('✅ Перейти к расчету', callback_data='light_done')
    markup.row(btn_done)

    bot.send_message(chat_id, 'Что будет из освещения? (можно выбрать несколько вариантов по очереди)', reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith('light_'))
def step_lighting(call):
    chat_id = call.message.chat.id
    code = call.data

    if code == 'light_done':
        calculate_final(chat_id)
        return

    # Запрашиваем количество или длину
    if code == 'light_lustra':
        msg = bot.send_message(chat_id, 'Введите количество люстр:')
        bot.register_next_step_handler(msg, lambda m: save_light(m, 'lustra', int, "Введите целое число:"))
    elif code == 'light_spots':
        msg = bot.send_message(chat_id, 'Введите количество светильников:')
        bot.register_next_step_handler(msg, lambda m: save_light(m, 'spots', int, "Введите целое число:"))
    elif code == 'light_lines':
        msg = bot.send_message(chat_id, 'Введите общую длину световых линий (м):')
        bot.register_next_step_handler(msg, lambda m: save_light(m, 'lines', float, "Введите число:"))
    elif code == 'light_tracks':
        msg = bot.send_message(chat_id, 'Введите общую длину треков (м):')
        bot.register_next_step_handler(msg, lambda m: save_light(m, 'tracks', float, "Введите число:"))


def save_light(message, key, type_func, error_text):
    chat_id = message.chat.id
    try:
        val = message.text.replace(',', '.') if type_func == float else message.text
        value = type_func(val)

        # Сохраняем в user_data
        user_data[chat_id]['lighting'][key] = value

        # Спрашиваем, нужно ли еще что-то
        markup = types.InlineKeyboardMarkup()
        btn_yes = types.InlineKeyboardButton('Да', callback_data='more_yes')
        btn_no = types.InlineKeyboardButton('Нет, считать итог', callback_data='more_no')
        markup.row(btn_yes, btn_no)
        bot.send_message(chat_id, f'Записано. Будет ли еще что-нибудь из освещения?', reply_markup=markup)

    except ValueError:
        msg = bot.send_message(chat_id, error_text)
        bot.register_next_step_handler(msg, lambda m: save_light(m, key, type_func, error_text))


@bot.callback_query_handler(func=lambda call: call.data.startswith('more_'))
def step_more_light(call):
    if call.data == 'more_yes':
        ask_lighting_menu(call.message.chat.id)
    else:
        calculate_final(call.message.chat.id)


# 6. Финальный расчет
def calculate_final(chat_id):
    data = user_data.get(chat_id)
    if not data:
        bot.send_message(chat_id, "Ошибка данных. Нажмите /start")
        return

    # --- Считаем ---
    # 1. Потолок
    cost_ceiling = data['area'] * data['price_m2']

    # 2. Углы (первые 4 бесплатно)
    extra_corners = max(0, data['corners'] - 4)
    cost_corners = extra_corners * PRICE_CORNER

    # 3. Карниз
    cost_rod = data['rod_len'] * data['rod_price']

    # 4. Освещение
    light = data['lighting']
    cost_light = (light['lustra'] * PRICE_LUSTRA +
                  light['spots'] * PRICE_SPOT_GX53 +
                  light['lines'] * PRICE_LIGHT_LINE +
                  light['tracks'] * PRICE_TRACK)

    total = cost_ceiling + cost_corners + cost_rod + cost_light

    # --- Формируем чек ---
    text = f"🧾 **Расчет стоимости:**\n\n"
    text += f"📐 Площадь: {data['area']} м2\n"
    text += f"▫️ Ширина полотна: {data['width_name']}\n"
    text += f"▫️ Углы: {data['corners']} шт. " + (
        f"(доплата за {extra_corners} шт.)" if extra_corners > 0 else "(без доплаты)") + "\n"

    if data['rod_len'] > 0:
        text += f"▫️ Карниз {data['rod_name']}: {data['rod_len']} м. ({int(cost_rod)} руб)\n"

    text += "\n💡 **Освещение:**\n"
    if light['lustra']: text += f"- Люстры: {light['lustra']} шт.\n"
    if light['spots']: text += f"- Светильники: {light['spots']} шт.\n"
    if light['lines']: text += f"- Св. линии: {light['lines']} м.\n"
    if light['tracks']: text += f"- Треки: {light['tracks']} м.\n"
    if cost_light == 0: text += "- Нет\n"

    text += "---------------------------\n"
    text += f"💰 **ИТОГО: {int(total)} руб.**"

    markup = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton('Записаться на замер', callback_data='zamer_from_calc')
    markup.row(btn)

    bot.send_message(chat_id, text, parse_mode='Markdown', reply_markup=markup)


# ==========================================
# БЛОК 2: ЗАПИСЬ НА ЗАМЕР
# ==========================================

@bot.callback_query_handler(func=lambda call: call.data in ['zamer_start', 'zamer_from_calc'])
def zamer_step1(call):
    msg = bot.send_message(call.message.chat.id, 'Напишите адрес объекта (Улица, дом, квартира):')
    bot.register_next_step_handler(msg, zamer_step2)


def zamer_step2(message):
    user_data[message.chat.id]['zamer_address'] = message.text
    msg = bot.send_message(message.chat.id, 'Напишите контактный телефон:')
    bot.register_next_step_handler(msg, zamer_step3)


def zamer_step3(message):
    user_data[message.chat.id]['zamer_phone'] = message.text
    msg = bot.send_message(message.chat.id, 'Напишите удобную дату и время для замера:')
    bot.register_next_step_handler(msg, zamer_final)


def zamer_final(message):
    chat_id = message.chat.id
    date = message.text
    data = user_data.get(chat_id, {})

    # Формируем заявку для админа
    admin_text = f"🔔 **НОВАЯ ЗАЯВКА НА ЗАМЕР**\n\n"
    admin_text += f"👤 Пользователь: {message.from_user.first_name} (@{message.from_user.username})\n"
    admin_text += f"📍 Адрес: {data.get('zamer_address')}\n"
    admin_text += f"📞 Телефон: {data.get('zamer_phone')}\n"
    admin_text += f"📅 Дата: {date}\n"

    # Если был расчет, добавляем кратко итог
    if 'area' in data:
        admin_text += f"\n📝 Предварительный расчет клиента: {data['area']} м2, Итого ~ {data.get('total_debug', 'см. выше')} руб."

    # Отправляем админу
    try:
        bot.send_message(ADMIN_CHAT_ID, admin_text)
        bot.send_message(chat_id, "✅ Спасибо! Ваша заявка принята. Мы свяжемся с вами в ближайшее время.")
    except Exception as e:
        bot.send_message(chat_id, "Ошибка отправки заявки. Пожалуйста, напишите нам напрямую.")
        print(f"Ошибка отправки админу: {e}")


           #код для определения 'id'
# @bot.message_handler(commands=['id'])
# def get_my_id(message):
#     bot.send_message(message.chat.id, f"Ваш ID: {message.chat.id}")


         # код для определения кода фото
# @bot.message_handler(content_types=['photo'])
# def get_photo_id(message):
#     # Берем последний элемент списка (самое высокое качество)
#     file_id = message.photo[-1].file_id
#     bot.send_message(message.chat.id, f"Код этого фото:\n`{file_id}`", parse_mode='Markdown')


bot.polling(none_stop=True)