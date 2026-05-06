import asyncio
import logging
import sys
import os
from datetime import datetime
from aiohttp import web

# Спроба імпорту aiogram та aiohttp
try:
    from aiogram import Bot, Dispatcher, types, F
    from aiogram.filters import Command
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.state import StatesGroup, State
    from aiogram.types import (
        ReplyKeyboardMarkup, KeyboardButton, 
        ReplyKeyboardRemove, InlineKeyboardButton
    )
    from aiogram.utils.keyboard import InlineKeyboardBuilder
except ImportError:
    print("❌ ОШИБКА: Библиотека aiogram не установлена!")
    print("Зайдите в Pip -> Install -> введите 'aiogram'")
    sys.exit()

# =================================================================
# ⚙️ CORE CONFIGURATION (NEXUS ENGINE v2.0)
# =================================================================
TOKEN = "8755076819:AAGD3xWBfn56oUH5a4KPKMCpnt6UYR-mMWA"
ADMIN_CHANNEL = -1003844150670
VERSION = "2.0.4-STABLE"

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("NexusBot")

# =================================================================
# 🌐 WEB SERVER FOR KEEP-ALIVE (RENDER HACK)
# =================================================================
async def handle(request):
    return web.Response(text=f"Nexus Engine v{VERSION} is running...")

async def run_web_server():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    # Render передає порт через змінну оточення PORT
    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"🌐 Web-server started on port {port}")

# =================================================================
# 🧠 LOGIC & STATES
# =================================================================
class ReviewProcess(StatesGroup):
    waiting_for_content = State()
    waiting_for_rating = State()

def get_main_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="✅ Завершить и оценить")]],
        resize_keyboard=True
    )

def get_star_kb():
    builder = InlineKeyboardBuilder()
    for i in range(5, 0, -1):
        builder.button(text="⭐" * i, callback_data=f"rate_{i}")
    builder.adjust(1)
    return builder.as_markup()

# =================================================================
# 🛠️ HANDLERS DEFINITION
# =================================================================
dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"🚀 **NEXUS ENGINE | Бот для отзывов v{VERSION}**\n\n"
        "Присылайте текст, фото или видео. Когда закончите, нажмите кнопку ниже.",
        reply_markup=get_main_kb(),
        parse_mode="Markdown"
    )
    await state.set_state(ReviewProcess.waiting_for_content)

@dp.message(ReviewProcess.waiting_for_content, F.text.in_(["/end", "✅ Завершить и оценить"]))
async def finish_collection(message: types.Message, state: FSMContext):
    await message.answer("📊 Оцените работу от 1 до 5 звезд:", reply_markup=get_star_kb())
    await state.set_state(ReviewProcess.waiting_for_rating)

@dp.message(ReviewProcess.waiting_for_content)
async def handle_media(message: types.Message, state: FSMContext):
    try:
        data = await state.get_data()
        if not data.get("started"):
            await message.bot.send_message(
                ADMIN_CHANNEL, 
                f"📥 **НОВЫЙ ОТЗЫВ**\nОт: @{message.from_user.username or 'ID:'+str(message.from_user.id)}"
            )
            await state.update_data(started=True)
        
        await message.forward(chat_id=ADMIN_CHANNEL)
        await message.answer("➕ Добавлено. Еще что-то? Или нажмите 'Завершить'.")
    except Exception as e:
        logger.error(f"Forward error: {e}")

@dp.callback_query(ReviewProcess.waiting_for_rating, F.data.startswith("rate_"))
async def finalize_review(callback: types.CallbackQuery, state: FSMContext):
    stars = "⭐" * int(callback.data.split("_")[1])
    await callback.bot.send_message(
        ADMIN_CHANNEL, 
        f"✅ **ОТЗЫВ ЗАВЕРШЕН**\nРейтинг: {stars}\nАвтор: @{callback.from_user.username}"
    )
    await callback.message.edit_text(f"✨ Спасибо за оценку {stars}! Обращайтесь еще.")
    await callback.message.answer("Связь: @pingvin4ikpororo ", reply_markup=ReplyKeyboardRemove())
    await state.clear()

# =================================================================
# 🔄 MAIN ENGINE (ЗАПУСК ВСЕХ СИСТЕМ)
# =================================================================
async def main():
    bot = Bot(token=TOKEN)
    
    # 1. Запускаємо веб-сервер (щоб Render не вимикав бота)
    await run_web_server()
    
    # 2. Запускаємо бота
    print(f"[{datetime.now().strftime('%H:%M:%S')}] >>> NEXUS ENGINE СИСТЕМА ЗАПУЩЕНА")
    
    while True:
        try:
            await dp.start_polling(bot, skip_updates=True)
        except Exception as error:
            logger.error(f"Критическая ошибка: {error}")
            print("🔄 Перезапуск системы через 5 секунд...")
            await asyncio.sleep(5)
        finally:
            await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Система остановлена пользователем.")
    except Exception as e:
        print(f"🆘 Фатальный сбой: {e}")
