import asyncio
import sqlite3
import replicate
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import LabeledPrice, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from google import genai

TOKEN = "8797535672:AAGr4ZFY8V9ZlSZze-EdBRrAdM8UhWc1CsI"
ADMIN_ID = 6506348973
os.environ["REPLICATE_API_TOKEN"] = "r8_GuVJSA0TLfKchS8nupKLSCgqpXXjybY4BWh7c"
ai_client = genai.Client(api_key="AQ.Ab8RN6I2gkl-m7WSAwkp1FzTmwwdejBF_s8Pr57GqfvRycvzBg")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

class BotStates(StatesGroup):
    ai_chat = State()
    image_studio = State()
    dev_section = State()
    security_section = State()
    students_section = State()
    broadcast_state = State()

def init_db():
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, join_date TEXT)")
    cursor.execute("CREATE TABLE IF NOT EXISTS subscriptions (user_id INTEGER PRIMARY KEY, end_date TEXT)")
    conn.commit()
    conn.close()

init_db()

def add_user(user_id, username):
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, username, join_date) VALUES (?, ?, ?)", 
                   (user_id, username, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]

def is_subscribed(user_id):
    if user_id == ADMIN_ID: return True
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT end_date FROM subscriptions WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return datetime.now() < datetime.strptime(row[0], "%Y-%m-%d")
    return False

def subscribe_user(user_id, days):
    end_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute("REPLACE INTO subscriptions (user_id, end_date) VALUES (?, ?)", (user_id, end_date))
    conn.commit()
    conn.close()

def main_menu(user_id):
    kb = [
        [KeyboardButton(text="🤖 الذكاء الاصطناعي العام"), KeyboardButton(text="🖼️ استوديو صناع المحتوى")],
        [KeyboardButton(text="💻 قسم المطورين (Dev)"), KeyboardButton(text="🛡️ الأمن والحماية")],
        [KeyboardButton(text="🛠️ أدوات عامة"), KeyboardButton(text="📚 الطلاب والباحثين")],
        [KeyboardButton(text="🌟 خدمات يومية"), KeyboardButton(text="📢 الدعم الفني")],
        [KeyboardButton(text="💎 الباقات والاشتراكات")]
    ]
    if user_id == ADMIN_ID:
        kb.append([KeyboardButton(text="👑 لوحة تحكم الأدمن")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    add_user(message.from_user.id, message.from_user.username or "NoUsername")
    await message.answer("🌟 **أهلاً بك في منصتك الذكية المتكاملة!**", reply_markup=main_menu(message.from_user.id))

@dp.message(F.text.in_({"🤖 الذكاء الاصطناعي العام", "🖼️ استوديو صناع المحتوى", "💻 قسم المطورين (Dev)", "🛡️ الأمن والحماية", "🛠️ أدوات عامة", "📚 الطلاب والباحثين", "🌟 خدمات يومية", "📢 الدعم الفني", "💎 الباقات والاشتراكات", "👑 لوحة تحكم الأدمن"}))
async def handle_menu_switches(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    
    if message.text == "👑 لوحة تحكم الأدمن":
        if user_id != ADMIN_ID: return
        users = get_all_users()
        admin_kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="📢 نشر إعلان لجميع المستخدمين")],
                [KeyboardButton(text="👥 إحصائيات المستخدمين")],
                [KeyboardButton(text="🔙 العودة للقائمة الرئيسية")]
            ],
            resize_keyboard=True
        )
        await message.answer(f"👑 **لوحة تحكم المشرف**\n\n📊 إجمالي المستخدمين المسجلين: `{len(users)}`", reply_markup=admin_kb)
        return

    elif message.text == "🤖 الذكاء الاصطناعي العام":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**\nالرجاء اختيار '💎 الباقات والاشتراكات' لتفعيل اشتراكك.")
            return
        await state.set_state(BotStates.ai_chat)
        await message.answer("🤖 **مرحباً بك في المحادثة المفتوحة.** اسألني عن أي شيء:")
        return

    elif message.text == "💻 قسم المطورين (Dev)":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**")
            return
        await state.set_state(BotStates.dev_section)
        await message.answer("💻 **قسم المطورين:** أرسل الكود البرمجي لفحصه:")
        return

    elif message.text == "🛡️ الأمن والحماية":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**")
            return
        await state.set_state(BotStates.security_section)
        await message.answer("🛡️ **الأمن السيبراني:** أرسل الرابط أو النص لفحصه:")
        return

    elif message.text == "📚 الطلاب والباحثين":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**")
            return
        await state.set_state(BotStates.students_section)
        await message.answer("📚 **قسم الطلاب والباحثين:** أرسل النص لتلخيصه:")
        return

    elif message.text == "🖼️ استوديو صناع المحتوى":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**")
            return
        await state.set_state(BotStates.image_studio)
        await message.answer("🖼️ أرسل صورتك الآن لتتم معالجتها:")
        return

    elif message.text == "🛠️ أدوات عامة":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**")
            return
        tools_kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="🔤 اختصار النصوص"), KeyboardButton(text="🌐 توليد اسم مستخدم عشوائي")],
                [KeyboardButton(text="🔙 العودة للقائمة الرئيسية")]
            ],
            resize_keyboard=True
        )
        await message.answer("🛠️ **قسم الأدوات العامة:** اختر الأداة المطلوبة:", reply_markup=tools_kb)
        return

    elif message.text == "🌟 خدمات يومية":
        if not is_subscribed(user_id):
            await message.answer("🔒 **عذراً، هذا القسم للمشتركين فقط.**")
            return
        daily_kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="💡 نصيحة اليوم"), KeyboardButton(text="✨ حكمة اليوم")],
                [KeyboardButton(text="🔙 العودة للقائمة الرئيسية")]
            ],
            resize_keyboard=True
        )
        await message.answer("🌟 **قسم الخدمات اليومية:** اختر الخدمة:", reply_markup=daily_kb)
        return

    elif message.text == "💎 الباقات والاشتراكات":
        kb = [
            [KeyboardButton(text="💳 اشتراك أسبوعي (50 ⭐️)")],
            [KeyboardButton(text="💳 اشتراك شهري (150 ⭐️)")],
            [KeyboardButton(text="💎 الباقة السنوية الخارقة (500 ⭐️)")],
            [KeyboardButton(text="🔙 العودة للقائمة الرئيسية")]
        ]
        status = "✅ مشترك" if is_subscribed(user_id) else "❌ غير مشترك"
        await message.answer(f"💎 **حالة اشتراكك:** {status}\n\n**اختر الباقة المناسبة للاشتراك عبر نجوم تيليجرام:**", reply_markup=ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True))
        return

    elif message.text == "📢 الدعم الفني":
        await message.answer("📢 للتواصل مع الإدارة: @YourUsername")
        return

    elif message.text == "🔙 العودة للقائمة الرئيسية":
        await message.answer("القائمة الرئيسية:", reply_markup=main_menu(user_id))
        return

    # استجابة الأقسام الفرعية المضافة حديثاً
    elif message.text == "🔤 اختصار النصوص":
        await message.answer("أرسل النص الذي تريد اختصاره:")
    elif message.text == "🌐 توليد اسم مستخدم عشوائي":
        import random
        names = ["NovaUser_99", "CyberKing_X", "SmartBot_2026", "PixelCode", "DevMaster_7"]
        await message.answer(f"💡 اقتراح اسم مستخدم: `{random.choice(names)}`")
    elif message.text == "💡 نصيحة اليوم":
        await message.answer("💡 **نصيحة:** الاستمرارية في تعلم البرمجة وتطوير مشاريعك الخاصة هي السر الحقيقي للنجاح التقني!")
    elif message.text == "✨ حكمة اليوم":
        await message.answer("✨ **حكمة:** «العلم في الصغر كالنقش على الحجر، وفي الكبر كالرسم على الماء.»")

# باقي معالجات الأحاديث والذكاء الاصطناعي...
@dp.message(BotStates.ai_chat)
async def handle_ai_chat(message: types.Message):
    if not is_subscribed(message.from_user.id): return
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    try:
        response = ai_client.models.generate_content(model="gemini-3.6-flash", contents=message.text)
        await message.answer(response.text)
    except Exception as e:
        await message.answer(f"❌ خطأ من الذكاء الاصطناعي: {e}")

@dp.message(BotStates.dev_section)
async def handle_dev(message: types.Message):
    if not is_subscribed(message.from_user.id): return
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    try:
        response = ai_client.models.generate_content(model="gemini-3.6-flash", contents=f"راجع هذا الكود:\n\n{message.text}")
        await message.answer(response.text)
    except Exception as e:
        await message.answer(f"❌ خطأ: {e}")

@dp.message(BotStates.security_section)
async def handle_security(message: types.Message):
    if not is_subscribed(message.from_user.id): return
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    try:
        response = ai_client.models.generate_content(model="gemini-3.6-flash", contents=f"حلل أمنياً:\n\n{message.text}")
        await message.answer(response.text)
    except Exception as e:
        await message.answer(f"❌ خطأ: {e}")

@dp.message(BotStates.students_section)
async def handle_students(message: types.Message):
    if not is_subscribed(message.from_user.id): return
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    try:
        response = ai_client.models.generate_content(model="gemini-3.6-flash", contents=f"لخص النص:\n\n{message.text}")
        await message.answer(response.text)
    except Exception as e:
        await message.answer(f"❌ خطأ: {e}")

@dp.message(BotStates.image_studio, F.photo)
async def handle_image_editing(message: types.Message, state: FSMContext):
    if not is_subscribed(message.from_user.id): return
    await message.answer("🎨 جاري معالجة الصورة...")
    file_path = f"temp_{message.from_user.id}.jpg"
    try:
        file = await bot.get_file(message.photo[-1].file_id)
        await bot.download_file(file.file_path, file_path)
        with open(file_path, "rb") as image_file:
            output = replicate.run("tencentarc/gfpgan:9283608cc6b7be6b65a8e44983db012355fde4132009bf99d976b2f0896856a3", input={"img": image_file})
        image_url = str(output[0]) if isinstance(output, list) else str(output)
        await message.answer_photo(photo=image_url, caption="✅ تم تعديل الصورة!")
    except Exception as e:
        await message.answer(f"❌ خطأ: {e}")
    finally:
        if os.path.exists(file_path): os.remove(file_path)
        await state.clear()

@dp.message(F.text.contains("💳") | F.text.contains("💎 الباقة السنوية"))
async def process_sub_choice(message: types.Message):
    price = 50 if "أسبوعي" in message.text else (150 if "شهري" in message.text else 500)
    days = 7 if price == 50 else (30 if price == 150 else 365)
    await bot.send_invoice(
        chat_id=message.chat.id, 
        title="اشتراك المنصة الذكية", 
        description=f"اشتراك مدة {days} يوم", 
        payload=str(days), 
        currency="XTR", 
        prices=[LabeledPrice(label="اشتراك", amount=price)]
    )

@dp.pre_checkout_query()
async def pre_checkout(query: types.PreCheckoutQuery): 
    await query.answer(ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: types.Message):
    days = int(message.successful_payment.invoice_payload)
    subscribe_user(message.from_user.id, days)
    await message.answer("✅ تم تفعيل اشتراكك بنجاح!", reply_markup=main_menu(message.from_user.id))

@dp.message(F.text == "👥 إحصائيات المستخدمين")
async def admin_stats(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    users = get_all_users()
    await message.answer(f"📊 إجمالي عدد المستخدمين: `{len(users)}` مستخدم.")

@dp.message(F.text == "📢 نشر إعلان لجميع المستخدمين")
async def start_broadcast(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID: return
    await state.set_state(BotStates.broadcast_state)
    await message.answer("📢 أرسل نص أو صورة الإعلان:")

@dp.message(BotStates.broadcast_state)
async def send_broadcast(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID: return
    users = get_all_users()
    sent, failed = 0, 0
    for uid in users:
        try:
            if message.photo: await bot.send_photo(chat_id=uid, photo=message.photo[-1].file_id, caption=message.caption or "")
            elif message.text: await bot.send_message(chat_id=uid, text=message.text)
            sent += 1
        except: failed += 1
    await state.clear()
    await message.answer(f"✅ تم النشر! نجح: {sent}، فشل: {failed}", reply_markup=main_menu(ADMIN_ID))

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())