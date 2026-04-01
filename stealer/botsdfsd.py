import logging
import requests
import json
import re
import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# Конфигурация
TOKEN = "8716760213:AAFtqjwo3CSKtfzdqn9Bd7eHdxXxrm2EvXA"
OWNER_ID = 8248119225

# Настройка логирования
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# Хранилище сессий пользователей
user_sessions = {}

class OSINTTools:
    @staticmethod
    def check_email_breaches(email):
        """Проверка email в утечках через HIBP"""
        try:
            headers = {"hibp-api-key": ""}  # Без ключа работает с ограничениями
            response = requests.get(f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}", 
                                  headers=headers, timeout=10)
            if response.status_code == 200:
                breaches = response.json()
                return [f"📛 {b['Name']} - {b['BreachDate']} (Утекло: {b.get('PwnCount', 'неизвестно')})" 
                       for b in breaches[:10]]
            elif response.status_code == 404:
                return ["✅ Утечек не найдено"]
            else:
                return [f"⚠️ Ошибка API: {response.status_code}"]
        except Exception as e:
            return [f"❌ Ошибка: {str(e)}"]

    @staticmethod
    def search_username_sherlock(username):
        """Поиск username по соцсетям (имитация Sherlock)"""
        platforms = {
            "Twitter": f"https://twitter.com/{username}",
            "Instagram": f"https://instagram.com/{username}",
            "GitHub": f"https://github.com/{username}",
            "Telegram": f"https://t.me/{username}",
            "Reddit": f"https://reddit.com/user/{username}",
            "YouTube": f"https://youtube.com/@{username}",
            "TikTok": f"https://tiktok.com/@{username}",
            "Facebook": f"https://facebook.com/{username}",
            "LinkedIn": f"https://linkedin.com/in/{username}",
            "Pinterest": f"https://pinterest.com/{username}",
            "Twitch": f"https://twitch.tv/{username}",
            "Discord": f"https://discord.com/users/{username}",
            "Medium": f"https://medium.com/@{username}",
            "WordPress": f"https://{username}.wordpress.com",
            "VK": f"https://vk.com/{username}"
        }
        
        found = []
        for platform, url in platforms.items():
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    found.append(f"✅ {platform}: {url}")
                elif response.status_code == 404:
                    continue
                else:
                    found.append(f"❓ {platform}: {url} (код {response.status_code})")
            except:
                continue
        
        return found if found else ["❌ Аккаунтов не найдено"]

    @staticmethod
    def check_phone_number(phone):
        """Проверка номера телефона"""
        info = []
        # Очистка номера
        clean_phone = re.sub(r'[^\d+]', '', phone)
        
        info.append(f"📞 Номер: {clean_phone}")
        
        # Определение страны
        if clean_phone.startswith('+7') or clean_phone.startswith('8'):
            info.append("🇷🇺 Страна: Россия")
            info.append("💡 Рекомендуется проверить через GetContact, Truecaller, Telegram")
        elif clean_phone.startswith('+380'):
            info.append("🇺🇦 Страна: Украина")
        elif clean_phone.startswith('+1'):
            info.append("🇺🇸 Страна: США")
        else:
            info.append("🌍 Страна: не определена")
        
        # Telegram проверка
        try:
            tg_check = f"https://t.me/{clean_phone}"
            info.append(f"📱 Telegram: {tg_check}")
        except:
            pass
        
        return info

    @staticmethod
    def check_domain(domain):
        """WHOIS информация по домену"""
        try:
            # Используем бесплатное API
            response = requests.get(f"https://api.hackertarget.com/whois/?q={domain}", timeout=10)
            if response.status_code == 200:
                whois_data = response.text
                return whois_data.split('\n')[:30]  # Первые 30 строк
            else:
                return [f"⚠️ Ошибка WHOIS: {response.status_code}"]
        except Exception as e:
            return [f"❌ Ошибка: {str(e)}"]

    @staticmethod
    def check_ip(ip):
        """IP геолокация и информация"""
        try:
            # ip-api.com (бесплатно, 45 запросов/мин)
            response = requests.get(f"http://ip-api.com/json/{ip}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data['status'] == 'success':
                    return [
                        f"📍 IP: {ip}",
                        f"🌍 Страна: {data.get('country', 'N/A')}",
                        f"🏙️ Город: {data.get('city', 'N/A')}",
                        f"📮 Регион: {data.get('regionName', 'N/A')}",
                        f"📡 Провайдер: {data.get('isp', 'N/A')}",
                        f"🗺️ Координаты: {data.get('lat', 'N/A')}, {data.get('lon', 'N/A')}",
                        f"🔢 ZIP: {data.get('zip', 'N/A')}",
                        f"🌐 Организация: {data.get('org', 'N/A')}"
                    ]
                else:
                    return [f"❌ IP не найден"]
            else:
                return [f"⚠️ Ошибка API: {response.status_code}"]
        except Exception as e:
            return [f"❌ Ошибка: {str(e)}"]

    @staticmethod
    def search_google_dorks(query):
        """Google Dorks (ссылки для ручного поиска)"""
        dorks = [
            f"https://www.google.com/search?q=site:facebook.com+\"{query}\"",
            f"https://www.google.com/search?q=site:instagram.com+\"{query}\"",
            f"https://www.google.com/search?q=site:twitter.com+\"{query}\"",
            f"https://www.google.com/search?q=site:linkedin.com+\"{query}\"",
            f"https://www.google.com/search?q=site:github.com+\"{query}\"",
            f"https://www.google.com/search?q=intitle:\"{query}\"",
            f"https://www.google.com/search?q=inurl:{query}",
            f"https://www.google.com/search?q=\"{query}\" filetype:pdf"
        ]
        return dorks

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user_id = update.effective_user.id
    
    keyboard = [
        [InlineKeyboardButton("🔍 Поиск по Username", callback_data="search_username")],
        [InlineKeyboardButton("📧 Поиск по Email", callback_data="search_email")],
        [InlineKeyboardButton("📞 Поиск по телефону", callback_data="search_phone")],
        [InlineKeyboardButton("🌐 Поиск по домену", callback_data="search_domain")],
        [InlineKeyboardButton("🖥️ Поиск по IP", callback_data="search_ip")],
        [InlineKeyboardButton("📊 Google Dorks", callback_data="google_dorks")],
        [InlineKeyboardButton("📋 Инструкция", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"🔍 *OSINT BOT v2.0*\n\n"
        f"👤 Привет, {update.effective_user.first_name}!\n\n"
        f"Я собираю информацию из открытых источников.\n"
        f"Выбери тип поиска или просто отправь мне:\n"
        f"• Username\n"
        f"• Email\n"
        f"• Номер телефона\n"
        f"• Домен\n"
        f"• IP-адрес\n\n"
        f"⚡ *Работает только с открытыми данными*",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопок"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    action = query.data
    
    if action == "help":
        help_text = (
            "📖 *Инструкция по использованию:*\n\n"
            "1️⃣ *Username* - никнейм (например: john_doe)\n"
            "2️⃣ *Email* - электронная почта\n"
            "3️⃣ *Телефон* - номер в любом формате\n"
            "4️⃣ *Домен* - сайт (example.com)\n"
            "5️⃣ *IP* - IP-адрес\n\n"
            "⚠️ *Важно:*\n"
            "• Данные берутся только из открытых источников\n"
            "• Для некоторых сервисов нужны API ключи\n"
            "• Используйте бота только в законных целях"
        )
        await query.edit_message_text(help_text, parse_mode="Markdown")
        await asyncio.sleep(5)
        await query.delete_message()
    
    elif action == "google_dorks":
        await query.edit_message_text("📊 Отправьте запрос для Google Dorks:")
        user_sessions[user_id] = {"mode": "google_dorks"}

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстовых сообщений"""
    user_id = update.effective_user.id
    message_text = update.message.text.strip()
    chat_id = update.effective_chat.id
    
    # Проверка на режим
    if user_id in user_sessions:
        mode = user_sessions[user_id].get("mode")
        if mode == "google_dorks":
            dorks = OSINTTools.search_google_dorks(message_text)
            response = "🔍 *Google Dorks:*\n\n"
            for i, dork in enumerate(dorks, 1):
                response += f"{i}. {dork}\n"
            await update.message.reply_text(response, parse_mode="Markdown")
            del user_sessions[user_id]
            return
    
    # Отправка статуса
    status_msg = await update.message.reply_text("🔍 Сбор данных...")
    
    # Определение типа данных
    response_parts = []
    
    # Email
    if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', message_text):
        response_parts.append("📧 *EMAIL АНАЛИЗ*")
        response_parts.append(f"🔍 Адрес: {message_text}")
        response_parts.append("\n🔐 *Утечки данных:*")
        breaches = OSINTTools.check_email_breaches(message_text)
        response_parts.extend(breaches)
    
    # Username (если нет @ и не похож на email/телефон)
    elif not re.match(r'^[\d\s\+\-\(\)]+$', message_text) and not '.' in message_text:
        response_parts.append("👤 *USERNAME АНАЛИЗ*")
        response_parts.append(f"🔍 Поиск: {message_text}")
        response_parts.append("\n📱 *Найденные аккаунты:*")
        accounts = OSINTTools.search_username_sherlock(message_text)
        response_parts.extend(accounts)
    
    # Телефон
    elif re.match(r'^[\d\s\+\-\(\)]{5,}$', message_text):
        response_parts.append("📞 *ТЕЛЕФОН АНАЛИЗ*")
        phone_info = OSINTTools.check_phone_number(message_text)
        response_parts.extend(phone_info)
    
    # IP
    elif re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', message_text):
        response_parts.append("🖥️ *IP АНАЛИЗ*")
        ip_info = OSINTTools.check_ip(message_text)
        response_parts.extend(ip_info)
    
    # Домен
    elif '.' in message_text and not message_text.startswith('http'):
        response_parts.append("🌐 *ДОМЕН АНАЛИЗ*")
        response_parts.append(f"🔍 Домен: {message_text}")
        response_parts.append("\n📋 *WHOIS информация:*")
        whois = OSINTTools.check_domain(message_text)
        response_parts.extend(whois)
    
    else:
        response_parts = ["❌ Не удалось определить тип данных. Попробуйте:\n• Username\n• Email\n• Телефон\n• Домен\n• IP"]
    
    # Формирование ответа
    final_response = "\n".join(response_parts)[:4096]
    
    # Добавляем предупреждение
    if len(response_parts) > 1:
        final_response += "\n\n⚠️ *Данные из открытых источников*"
    
    # Отправка результата
    await status_msg.delete()
    await update.message.reply_text(final_response, parse_mode="Markdown")
    
    # Логирование для владельца
    if update.effective_user.id != OWNER_ID:
        log_text = f"🔍 Запрос от {update.effective_user.first_name} (ID: {update.effective_user.id}): {message_text}"
        await context.bot.send_message(chat_id=OWNER_ID, text=log_text)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    logger.error(f"Ошибка: {context.error}")
    if update and update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="⚠️ Произошла ошибка. Попробуйте позже."
        )

def main():
    """Запуск бота"""
    app = Application.builder().token(TOKEN).build()
    
    # Регистрация обработчиков
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)
    
    print(f"🤖 Бот запущен! Владелец: {OWNER_ID}")
    print("⚡ OSINT Bot готов к работе")
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()