import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
import yt_dlp
import asyncio

API_TOKEN = "8449319689:AAF_2TTSoL8QNAqmQqKtmeeWKepoH3z04sI"

downloads_folder = "downloads"
os.makedirs(downloads_folder, exist_ok=True)

ffmpeg_path = r"C:\ffmpeg\bin\ffmpeg.exe"

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

user_requests = {}
user_quality = {}

keyboard_main = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📹 Скачать видео", callback_data="download_video")],
    [InlineKeyboardButton(text="🎵 Скачать музыку", callback_data="download_audio")]
])

keyboard_quality = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="360p", callback_data="quality_360")],
    [InlineKeyboardButton(text="480p", callback_data="quality_480")],
    [InlineKeyboardButton(text="720p", callback_data="quality_720")],
    [InlineKeyboardButton(text="1080p", callback_data="quality_1080")],
])


@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer("Привет! Отправь мне ссылку на YouTube 🎬")


@dp.message()
async def url_handler(message: types.Message):
    url = message.text.strip()
    if not url.startswith(("http://", "https://")):
        await message.answer("⛔ Это не ссылка. Отправь корректную ссылку на YouTube.")
        return

    user_requests[message.from_user.id] = url
    await message.answer("Что ты хочешь скачать?", reply_markup=keyboard_main)


@dp.callback_query()
async def callback_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    data = callback.data

    if data == "download_video":
        await callback.message.answer("🔧 Выбери качество видео:", reply_markup=keyboard_quality)
    elif data and data.startswith("quality_"):
        quality = data.split("_")[1]
        user_quality[user_id] = quality
        url = user_requests.get(user_id)
        if not url:
            await callback.message.answer("Сначала отправь ссылку на YouTube.")
            return

        status_msg = await callback.message.answer("⏳ Подготовка...")

        try:
            await status_msg.edit_text(f"⬇️ Скачиваю видео в {quality}p...")
            file_path, title = await download_video(url, quality)

            # Проверка размера файла - не больше 5 ГБ
            if os.path.getsize(file_path) > 5 * 1024 * 1024 * 1024:
                await status_msg.edit_text("❌ Файл слишком большой (больше 5 ГБ).")
                os.remove(file_path)
                return

            await status_msg.edit_text("📤 Отправляю видео...")
            try:
                await callback.message.answer_video(FSInputFile(file_path), caption=f"📹 {title}")
            except Exception:
                await callback.message.answer_document(FSInputFile(file_path), caption=f"📹 {title} (отправлено как файл)")

            await status_msg.delete()
            os.remove(file_path)

            user_requests.pop(user_id, None)
            user_quality.pop(user_id, None)

        except Exception as e:
            await status_msg.edit_text(f"❌ Ошибка:\n{str(e)}")

    elif data == "download_audio":
        url = user_requests.get(user_id)
        if not url:
            await callback.message.answer("Сначала отправь ссылку на YouTube.")
            return

        status_msg = await callback.message.answer("⏳ Подготовка...")

        try:
            await status_msg.edit_text("⬇️ Скачиваю музыку...")
            file_path, title = await download_audio(url)

            if os.path.getsize(file_path) > 5 * 1024 * 1024 * 1024:
                await status_msg.edit_text("❌ Файл слишком большой (больше 5 ГБ).")
                os.remove(file_path)
                return

            await status_msg.edit_text("📤 Отправляю аудио...")
            try:
                await callback.message.answer_audio(FSInputFile(file_path), caption=f"🎵 {title}")
            except Exception:
                await callback.message.answer_document(FSInputFile(file_path), caption=f"🎵 {title} (отправлено как файл)")

            await status_msg.delete()
            os.remove(file_path)

            user_requests.pop(user_id, None)

        except Exception as e:
            await status_msg.edit_text(f"❌ Ошибка:\n{str(e)}")


async def download_video(url, quality):
    ydl_opts = {
        'format': f'bestvideo[height<={quality}]+bestaudio/best[height<={quality}]',
        'outtmpl': f'{downloads_folder}/%(title)s.%(ext)s',
        'merge_output_format': 'mp4',
        'quiet': True,
        'no_warnings': True,
        'ffmpeg_location': ffmpeg_path,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        return filename, info.get('title', 'Видео')


async def download_audio(url):
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{downloads_folder}/%(title)s.%(ext)s',
        'quiet': True,
        'no_warnings': True,
        'ffmpeg_location': ffmpeg_path,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = os.path.splitext(ydl.prepare_filename(info))[0] + '.mp3'
        return filename, info.get('title', 'Аудио')


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(dp.start_polling(bot))
