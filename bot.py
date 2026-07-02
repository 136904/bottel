import telebot
from telebot import types
import threading
import random

bot = telebot.TeleBot("8873911998:AAHJXmGV79Lk7FibjkBd6YFIfCvwu1RIgsA")  # ← توکن خودت را اینجا بگذار

lottery = None


@bot.message_handler(commands=['startlottery', 'قرعه'])
def start_lottery(message):
    global lottery

    if lottery is not None:
        bot.reply_to(message, "یک قرعه‌کشی در حال اجراست!")
        return

    if message.chat.type != "private":
        member = bot.get_chat_member(message.chat.id, message.from_user.id)
        if member.status not in ["administrator", "creator"]:
            bot.reply_to(message, "فقط ادمین می‌تواند قرعه‌کشی شروع کند.")
            return

    msg = bot.reply_to(message, "تعداد برندگان چند نفر باشه؟")
    bot.register_next_step_handler(msg, get_winners_count, message.chat.id)


def get_winners_count(message, chat_id):
    global lottery

    try:
        count = int(message.text.strip())
        if count < 1:
            raise ValueError
    except:
        msg = bot.reply_to(message, "لطفاً یک عدد صحیح وارد کنید.")
        bot.register_next_step_handler(msg, get_winners_count, chat_id)
        return

    msg = bot.reply_to(message, "زمان قرعه‌کشی چند دقیقه باشه؟")
    bot.register_next_step_handler(msg, get_duration, chat_id, count)


def get_duration(message, chat_id, winners_count):
    global lottery

    try:
        minutes = int(message.text.strip())
        if minutes < 1:
            raise ValueError
    except:
        msg = bot.reply_to(message, "لطفاً زمان را به دقیقه وارد کنید.")
        bot.register_next_step_handler(msg, get_duration, chat_id, winners_count)
        return

    lottery = {
        "chat_id": chat_id,
        "winners_count": winners_count,
        "participants": [],
        "timer": None
    }

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("حاضرم ✅", callback_data="join"))

    text = f"""
🎉 قرعه‌کشی شروع شد!

تعداد برندگان: {winners_count}
زمان: {minutes} دقیقه

برای شرکت دکمه زیر را بزن 👇
"""

    sent = bot.send_message(chat_id, text, reply_markup=markup)
    lottery["message_id"] = sent.message_id

    lottery["timer"] = threading.Timer(minutes * 60, finish_lottery)
    lottery["timer"].start()

    bot.reply_to(message, "قرعه‌کشی شروع شد!")


@bot.callback_query_handler(func=lambda call: call.data == "join")
def join(call):
    global lottery

    if lottery is None:
        bot.answer_callback_query(call.id, "قرعه‌کشی تمام شده است")
        return

    for user in lottery["participants"]:
        if user["id"] == call.from_user.id:
            bot.answer_callback_query(call.id, "شما قبلاً شرکت کرده‌اید")
            return

    lottery["participants"].append({
        "id": call.from_user.id,
        "name": call.from_user.first_name
    })

    bot.answer_callback_query(call.id, "✅ شما شرکت کردید!")


def finish_lottery():
    global lottery

    if lottery is None:
        return

    chat_id = lottery["chat_id"]
    participants = lottery["participants"]
    winners_count = lottery["winners_count"]

    if len(participants) == 0:
        bot.send_message(chat_id, "❌ هیچکس شرکت نکرد!")
    elif len(participants) < winners_count:
        bot.send_message(chat_id, "❌ تعداد شرکت‌کننده‌ها کافی نبود!")
    else:
        winners = random.sample(participants, winners_count)

        result = "🎊 نتایج قرعه‌کشی 🎊\n\n"
        for w in winners:
            result += f"🥇 {w['name']}\n"

        bot.send_message(chat_id, result)

    if lottery.get("timer"):
        lottery["timer"].cancel()

    lottery = None


@bot.message_handler(commands=['cancel', 'لغو'])
def cancel(message):
    global lottery

    if lottery and lottery["chat_id"] == message.chat.id:
        if lottery.get("timer"):
            lottery["timer"].cancel()

        lottery = None
        bot.reply_to(message, "قرعه‌کشی لغو شد.")


print("ربات فعال است...")
bot.infinity_polling()