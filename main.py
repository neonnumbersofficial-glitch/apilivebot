from flask import Flask, request, jsonify
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    WebAppInfo
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes
)
import threading
import json
import sqlite3
import logging
from datetime import datetime
import asyncio
import os

# ------------------------ LOGGING ------------------------
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ------------------------ CONFIG ------------------------
BOT_TOKEN = "8661131630:AAGQz3XpOjpk-ZYh-4_SEvgwAxznr31jWE0"
REQUIRED_CHANNELS = ["@exucoder1", "@funcodex", "@exubackup"]
ADMINS = [8469461108]

# 🔥 TELEGRAM MINI APP DEEP LINK
MINI_APP_DEEP_LINK = "http://t.me/EXRAPILIVEBOT/APILIVEETEXR"

PORT = 6060

# ------------------------ DATABASE SETUP ------------------------
def init_database():
    conn = sqlite3.connect('exu_bot.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        last_name TEXT,
        join_date TEXT,
        last_active TEXT,
        is_banned INTEGER DEFAULT 0,
        is_admin INTEGER DEFAULT 0
    )''')
    
    # Broadcasts table
    c.execute('''CREATE TABLE IF NOT EXISTS broadcasts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message TEXT,
        sent_by INTEGER,
        sent_date TEXT,
        total_sent INTEGER,
        successful INTEGER,
        failed INTEGER
    )''')
    
    # Banned users table
    c.execute('''CREATE TABLE IF NOT EXISTS banned_users (
        user_id INTEGER PRIMARY KEY,
        banned_date TEXT,
        banned_by INTEGER,
        reason TEXT
    )''')
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

init_database()

# ------------------------ DATABASE FUNCTIONS ------------------------
def add_user(user_id, username, first_name, last_name):
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("""INSERT OR REPLACE INTO users 
                    (user_id, username, first_name, last_name, join_date, last_active, is_admin) 
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                  (user_id, username or "", first_name or "", last_name or "", 
                   datetime.now().isoformat(), datetime.now().isoformat(), 
                   1 if user_id in ADMINS else 0))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Database error adding user: {e}")
        return False

def update_user_activity(user_id):
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("UPDATE users SET last_active = ? WHERE user_id = ?", 
                  (datetime.now().isoformat(), user_id))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Database error updating activity: {e}")

def is_user_banned(user_id):
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("SELECT is_banned FROM users WHERE user_id = ?", (user_id,))
        result = c.fetchone()
        conn.close()
        return result[0] == 1 if result else False
    except Exception as e:
        logger.error(f"Database error checking ban: {e}")
        return False

def ban_user(user_id, banned_by, reason="No reason"):
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
        c.execute("""INSERT OR REPLACE INTO banned_users 
                    (user_id, banned_date, banned_by, reason) 
                    VALUES (?, ?, ?, ?)""",
                  (user_id, datetime.now().isoformat(), banned_by, reason))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Database error banning user: {e}")
        return False

def unban_user(user_id):
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM banned_users WHERE user_id = ?", (user_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Database error unbanning user: {e}")
        return False

def get_all_users():
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("SELECT user_id FROM users WHERE is_banned = 0")
        users = c.fetchall()
        conn.close()
        return [user[0] for user in users]
    except Exception as e:
        logger.error(f"Database error getting users: {e}")
        return []

def save_broadcast(message, sent_by, total, successful, failed):
    try:
        conn = sqlite3.connect('exu_bot.db')
        c = conn.cursor()
        c.execute("""INSERT INTO broadcasts 
                    (message, sent_by, sent_date, total_sent, successful, failed) 
                    VALUES (?, ?, ?, ?, ?, ?)""",
                  (message, sent_by, datetime.now().isoformat(), total, successful, failed))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Database error saving broadcast: {e}")

# ------------------------ FONT STYLE ------------------------
def bold_text(text):
    bold_map = {
        "A":"𝐀","B":"𝐁","C":"𝐂","D":"𝐃","E":"𝐄","F":"𝐅","G":"𝐆","H":"𝐇","I":"𝐈","J":"𝐉",
        "K":"𝐊","L":"𝐋","M":"𝐌","N":"𝐍","O":"𝐎","P":"𝐏","Q":"𝐐","R":"𝐑","S":"𝐒","T":"𝐓",
        "U":"𝐔","V":"𝐕","W":"𝐖","X":"𝐗","Y":"𝐘","Z":"𝐙",
        "a":"𝐚","b":"𝐛","c":"𝐜","d":"𝐝","e":"𝐞","f":"𝐟","g":"𝐠","h":"𝐡","i":"𝐢","j":"𝐣",
        "k":"𝐤","l":"𝐥","m":"𝐦","n":"𝐧","o":"𝐨","p":"𝐩","q":"𝐪","r":"𝐫","s":"𝐬","t":"𝐭",
        "u":"𝐮","v":"𝐯","w":"𝐰","x":"𝐱","y":"𝐲","z":"𝐳",
        "0":"𝟎","1":"𝟏","2":"𝟐","3":"𝟑","4":"𝟒","5":"𝟓","6":"𝟔","7":"𝟕","8":"𝟖","9":"𝟗"
    }
    return "".join(bold_map.get(c, c) for c in text)

# ------------------------ KEYBOARDS ------------------------
# Regular user keyboard (NO ADMIN BUTTON)
USER_KEYBOARD = [
    [bold_text("🚀 𝐎𝐩𝐞𝐧 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩"), bold_text("ℹ️ 𝐈𝐧𝐟𝐨")],
    [bold_text("👨‍💻 𝐃𝐞𝐯 𝐈𝐧𝐟𝐨")]
]

# Admin keyboard (WITH ADMIN BUTTON)
ADMIN_KEYBOARD_MAIN = [
    [bold_text("🚀 𝐎𝐩𝐞𝐧 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩"), bold_text("ℹ️ 𝐈𝐧𝐟𝐨")],
    [bold_text("👨‍💻 𝐃𝐞𝐯 𝐈𝐧𝐟𝐨"), bold_text("🔒 𝐀𝐝𝐦𝐢𝐧")]
]

ADMIN_PANEL_KEYBOARD = [
    [bold_text("📢 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭"), bold_text("👥 𝐔𝐬𝐞𝐫𝐬")],
    [bold_text("⛔ 𝐁𝐚𝐧 𝐔𝐬𝐞𝐫"), bold_text("✅ 𝐔𝐧𝐛𝐚𝐧 𝐔𝐬𝐞𝐫")],
    [bold_text("📊 𝐒𝐭𝐚𝐭𝐬"), bold_text("⬅️ 𝐁𝐚𝐜𝐤")]
]

# ------------------------ MESSAGES ------------------------
WELCOME_MESSAGE = """╔═══《 🎉 𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐄𝐗𝐔 𝐇𝐨𝐬𝐭𝐢𝐧𝐠 》═══╗

👤 𝐔𝐬𝐞𝐫: {username}
🆔 𝐔𝐬𝐞𝐫 𝐈𝐃: {user_id}
🌟 𝐒𝐭𝐚𝐭𝐮𝐬: {status}

╰════════════════════════════════╝

✅ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐆𝐫𝐚𝐧𝐭𝐞𝐝!
🎯 𝐔𝐬𝐞 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧𝐬 𝐛𝐞𝐥𝐨𝐰
"""

# ------------------------ FORCE JOIN ------------------------
async def check_membership(user_id, context):
    """Check if user has joined all required channels"""
    not_joined = []
    
    for channel in REQUIRED_CHANNELS:
        try:
            chat_member = await context.bot.get_chat_member(chat_id=channel, user_id=user_id)
            if chat_member.status not in ['member', 'administrator', 'creator']:
                not_joined.append(channel)
        except Exception as e:
            not_joined.append(channel)
            logger.error(f"Error checking channel {channel}: {e}")
    
    return not_joined

async def force_join_message(update: Update, context: ContextTypes.DEFAULT_TYPE, not_joined_channels):
    """Send force join message with channel buttons"""
    
    channel_buttons = []
    for channel in not_joined_channels:
        channel_url = f"https://t.me/{channel.replace('@', '')}"
        channel_buttons.append([InlineKeyboardButton(
            bold_text(f"📢 𝐉𝐨𝐢𝐧 {channel}"),
            url=channel_url
        )])
    
    channel_buttons.append([InlineKeyboardButton(
        bold_text("✅ 𝐂𝐡𝐞𝐜𝐤 𝐌𝐞𝐦𝐛𝐞𝐫𝐬𝐡𝐢𝐩"),
        callback_data="check_membership"
    )])
    
    channel_buttons.append([InlineKeyboardButton(
        bold_text("🔄 𝐑𝐞𝐟𝐫𝐞𝐬𝐡"),
        callback_data="refresh"
    )])
    
    reply_markup = InlineKeyboardMarkup(channel_buttons)
    
    message_text = f"""╔═══《 🔒 𝐅𝐎𝐑𝐂𝐄 𝐉𝐎𝐈𝐍 》═══╗

{bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!")}

{bold_text("𝐘𝐨𝐮 𝐦𝐮𝐬𝐭 𝐣𝐨𝐢𝐧 𝐭𝐡𝐞𝐬𝐞 𝐜𝐡𝐚𝐧𝐧𝐞𝐥𝐬:")}

"""
    
    for channel in not_joined_channels:
        message_text += f"\n{bold_text('📢')} {channel}"
    
    message_text += f"""

{bold_text("👇 𝐂𝐥𝐢𝐜𝐤 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧𝐬 𝐭𝐨 𝐣𝐨𝐢𝐧:")}

╰════════════════════════════╝
"""
    
    await update.message.reply_text(
        message_text,
        reply_markup=reply_markup,
        disable_web_page_preview=True
    )

async def check_and_respond(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check membership and respond accordingly"""
    user_id = update.effective_user.id
    username = update.effective_user.first_name
    
    # Check if banned
    if is_user_banned(user_id):
        await update.message.reply_text(
            bold_text("❌ 𝐘𝐨𝐮 𝐚𝐫𝐞 𝐛𝐚𝐧𝐧𝐞𝐝 𝐟𝐫𝐨𝐦 𝐮𝐬𝐢𝐧𝐠 𝐭𝐡𝐢𝐬 𝐛𝐨𝐭!")
        )
        return False
    
    # Add user to database
    user = update.effective_user
    add_user(user_id, user.username, user.first_name, user.last_name)
    
    # Check membership
    not_joined = await check_membership(user_id, context)
    
    if not_joined:
        await force_join_message(update, context, not_joined)
        return False
    else:
        status = "𝐀𝐝𝐦𝐢𝐧" if user_id in ADMINS else "𝐔𝐬𝐞𝐫"
        
        # Show different keyboard based on user type
        if user_id in ADMINS:
            keyboard = ADMIN_KEYBOARD_MAIN
        else:
            keyboard = USER_KEYBOARD
        
        await update.message.reply_text(
            WELCOME_MESSAGE.format(username=username, user_id=user_id, status=status),
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )
        return True

# ------------------------ CALLBACK HANDLER ------------------------
async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback queries from inline buttons"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    username = update.effective_user.first_name
    
    # Check if banned
    if is_user_banned(user_id):
        await query.edit_message_text(
            bold_text("❌ 𝐘𝐨𝐮 𝐚𝐫𝐞 𝐛𝐚𝐧𝐧𝐞𝐝 𝐟𝐫𝐨𝐦 𝐮𝐬𝐢𝐧𝐠 𝐭𝐡𝐢𝐬 𝐛𝐨𝐭!")
        )
        return
    
    if query.data == "check_membership" or query.data == "refresh":
        not_joined = await check_membership(user_id, context)
        
        if not_joined:
            channel_buttons = []
            for channel in not_joined:
                channel_url = f"https://t.me/{channel.replace('@', '')}"
                channel_buttons.append([InlineKeyboardButton(
                    bold_text(f"📢 𝐉𝐨𝐢𝐧 {channel}"),
                    url=channel_url
                )])
            
            channel_buttons.append([InlineKeyboardButton(
                bold_text("✅ 𝐂𝐡𝐞𝐜𝐤 𝐌𝐞𝐦𝐛𝐞𝐫𝐬𝐡𝐢𝐩"),
                callback_data="check_membership"
            )])
            
            channel_buttons.append([InlineKeyboardButton(
                bold_text("🔄 𝐑𝐞𝐟𝐫𝐞𝐬𝐡"),
                callback_data="refresh"
            )])
            
            reply_markup = InlineKeyboardMarkup(channel_buttons)
            
            message_text = f"""╔═══《 🔒 𝐅𝐎𝐑𝐂𝐄 𝐉𝐎𝐈𝐍 》═══╗

{bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!")}

{bold_text("𝐘𝐨𝐮 𝐦𝐮𝐬𝐭 𝐣𝐨𝐢𝐧 𝐭𝐡𝐞𝐬𝐞 𝐜𝐡𝐚𝐧𝐧𝐞𝐥𝐬:")}

"""
            
            for channel in not_joined:
                message_text += f"\n{bold_text('📢')} {channel}"
            
            message_text += f"""

{bold_text("👇 𝐂𝐥𝐢𝐜𝐤 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧𝐬 𝐭𝐨 𝐣𝐨𝐢𝐧:")}

╰════════════════════════════╝
"""
            
            await query.edit_message_text(
                message_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True
            )
        else:
            status = "𝐀𝐝𝐦𝐢𝐧" if user_id in ADMINS else "𝐔𝐬𝐞𝐫"
            
            await query.edit_message_text(
                WELCOME_MESSAGE.format(username=username, user_id=user_id, status=status)
            )
            
            # Show different keyboard based on user type
            if user_id in ADMINS:
                keyboard = ADMIN_KEYBOARD_MAIN
            else:
                keyboard = USER_KEYBOARD
            
            await query.message.reply_text(
                bold_text("✅ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐆𝐫𝐚𝐧𝐭𝐞𝐝! 𝐔𝐬𝐞 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧𝐬 𝐛𝐞𝐥𝐨𝐰:"),
                reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
            )

# ------------------------ BROADCAST FUNCTIONS ------------------------
async def broadcast_message(context, message_text, sent_by):
    users = get_all_users()
    successful = 0
    failed = 0
    
    for user_id in users:
        try:
            await context.bot.send_message(chat_id=user_id, text=message_text)
            successful += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            failed += 1
            logger.error(f"Failed to send to {user_id}: {e}")
    
    save_broadcast(message_text, sent_by, len(users), successful, failed)
    return successful, failed, len(users)

# ------------------------ START COMMAND ------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    user_id = user.id
    
    logger.info(f"Start command received from user {user_id}")
    
    # Deep link handler for Mini App
    args = context.args
    if args and args[0] == "exuhosting":
        logger.info(f"Deep link exuhosting triggered for user {user_id}")
        
        # Check if banned
        if is_user_banned(user_id):
            await update.message.reply_text(
                bold_text("❌ 𝐘𝐨𝐮 𝐚𝐫𝐞 𝐛𝐚𝐧𝐧𝐞𝐝 𝐟𝐫𝐨𝐦 𝐮𝐬𝐢𝐧𝐠 𝐭𝐡𝐢𝐬 𝐛𝐨𝐭!")
            )
            return
        
        # Add user to database
        add_user(user_id, user.username, user.first_name, user.last_name)
        
        # Check membership
        not_joined = await check_membership(user_id, context)
        
        if not_joined:
            await force_join_message(update, context, not_joined)
            return
        
        # Create Mini App button
        mini_app_btn = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                bold_text("🚀 𝐋𝐚𝐮𝐧𝐜𝐡 𝐄𝐗𝐔 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩"),
                url=MINI_APP_DEEP_LINK
            )]
        ])
        
        await update.message.reply_text(
            bold_text("🔥 𝐄𝐗𝐔 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩\n\n"
                     "⚡ 𝟐𝟒/𝟕 𝐁𝐨𝐭 𝐇𝐨𝐬𝐭𝐢𝐧𝐠\n"
                     "💎 𝐏𝐫𝐞𝐦𝐢𝐮𝐦 𝐒𝐞𝐫𝐯𝐢𝐜𝐞\n"
                     "🚀 𝐈𝐧𝐬𝐭𝐚𝐧𝐭 𝐃𝐞𝐩𝐥𝐨𝐲\n"
                     "📱 𝐓𝐞𝐥𝐞𝐠𝐫𝐚𝐦 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩\n\n"
                     "👇 𝐂𝐥𝐢𝐜𝐤 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧 𝐭𝐨 𝐬𝐭𝐚𝐫𝐭:"),
            reply_markup=mini_app_btn
        )
        return
    
    # Normal start
    await check_and_respond(update, context)

# ------------------------ BUTTONS ------------------------
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button presses"""
    text = update.message.text
    user_id = update.effective_user.id
    
    logger.info(f"Button pressed: {text} by user {user_id}")
    
    # Check if banned
    if is_user_banned(user_id):
        await update.message.reply_text(
            bold_text("❌ 𝐘𝐨𝐮 𝐚𝐫𝐞 𝐛𝐚𝐧𝐧𝐞𝐝 𝐟𝐫𝐨𝐦 𝐮𝐬𝐢𝐧𝐠 𝐭𝐡𝐢𝐬 𝐛𝐨𝐭!")
        )
        return
    
    # Check membership for all actions
    not_joined = await check_membership(user_id, context)
    if not_joined:
        await force_join_message(update, context, not_joined)
        return
    
    # Update user activity
    update_user_activity(user_id)
    
    if text == bold_text("🚀 𝐎𝐩𝐞𝐧 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩"):
        mini_app_btn = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                bold_text("🚀 𝐋𝐚𝐮𝐧𝐜𝐡 𝐄𝐗𝐔 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩"),
                url=MINI_APP_DEEP_LINK
            )]
        ])
        await update.message.reply_text(
            bold_text("✨ 𝐂𝐥𝐢𝐜𝐤 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧 𝐭𝐨 𝐨𝐩𝐞𝐧 𝐄𝐗𝐔 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩:"),
            reply_markup=mini_app_btn
        )
    
    elif text == bold_text("ℹ️ 𝐈𝐧𝐟𝐨"):
        info_text = bold_text("""📌 𝐀𝐛𝐨𝐮𝐭 𝐄𝐗𝐔 𝐇𝐨𝐬𝐭𝐢𝐧𝐠

⚡ 𝟐𝟒/𝟕 𝐁𝐨𝐭 𝐇𝐨𝐬𝐭𝐢𝐧𝐠
💎 𝐏𝐫𝐞𝐦𝐢𝐮𝐦 𝐐𝐮𝐚𝐥𝐢𝐭𝐲
🚀 𝐈𝐧𝐬𝐭𝐚𝐧𝐭 𝐃𝐞𝐩𝐥𝐨𝐲
🔒 𝐒𝐞𝐜𝐮𝐫𝐞 & 𝐑𝐞𝐥𝐢𝐚𝐛𝐥𝐞
📱 𝐓𝐞𝐥𝐞𝐠𝐫𝐚𝐦 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩

👨‍💻 𝐃𝐞𝐯𝐞𝐥𝐨𝐩𝐞𝐫: @EXUCODER""")
        await update.message.reply_text(info_text)
    
    elif text == bold_text("👨‍💻 𝐃𝐞𝐯 𝐈𝐧𝐟𝐨"):
        dev_text = bold_text("""👨‍💻 𝐃𝐞𝐯𝐞𝐥𝐨𝐩𝐞𝐫 𝐈𝐧𝐟𝐨

𝐍𝐚𝐦𝐞: 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑
𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞: @EXUCODER
𝐒𝐞𝐫𝐯𝐢𝐜𝐞: 𝐄𝐗𝐔 𝐇𝐨𝐬𝐭𝐢𝐧𝐠
𝐌𝐢𝐧𝐢 𝐀𝐩𝐩: 𝐄𝐗𝐔 𝐇𝐨𝐬𝐭𝐢𝐧𝐠

🚀 𝟐𝟒/𝟕 𝐁𝐨𝐭 𝐇𝐨𝐬𝐭𝐢𝐧𝐠
💎 𝐏𝐫𝐞𝐦𝐢𝐮𝐦 𝐒𝐞𝐫𝐯𝐢𝐜𝐞""")
        await update.message.reply_text(dev_text)
    
    # 🔒 ADMIN BUTTON - ONLY VISIBLE TO ADMINS
    elif text == bold_text("🔒 𝐀𝐝𝐦𝐢𝐧"):
        if user_id in ADMINS:
            await update.message.reply_text(
                bold_text("🔐 𝐀𝐝𝐦𝐢𝐧 𝐂𝐨𝐧𝐭𝐫𝐨𝐥 𝐏𝐚𝐧𝐞𝐥\n\n𝐒𝐞𝐥𝐞𝐜𝐭 𝐚𝐧 𝐨𝐩𝐭𝐢𝐨𝐧:"),
                reply_markup=ReplyKeyboardMarkup(ADMIN_PANEL_KEYBOARD, resize_keyboard=True)
            )
        else:
            # This should never happen since button is hidden, but just in case
            await update.message.reply_text(bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!"))
    
    # ADMIN PANEL BUTTONS (Only accessible if user is admin)
    elif text == bold_text("📢 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭"):
        if user_id in ADMINS:
            await update.message.reply_text(
                bold_text("📢 𝐒𝐞𝐧𝐝 𝐦𝐞 𝐭𝐡𝐞 𝐦𝐞𝐬𝐬𝐚𝐠𝐞 𝐭𝐨 𝐛𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭 𝐭𝐨 𝐚𝐥𝐥 𝐮𝐬𝐞𝐫𝐬:")
            )
            context.user_data['broadcast_mode'] = True
        else:
            await update.message.reply_text(bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!"))
    
    elif text == bold_text("👥 𝐔𝐬𝐞𝐫𝐬"):
        if user_id in ADMINS:
            conn = sqlite3.connect('exu_bot.db')
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM users")
            total_users = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM users WHERE is_banned = 1")
            banned_users = c.fetchone()[0]
            conn.close()
            
            stats = bold_text(f"""📊 𝐔𝐬𝐞𝐫 𝐒𝐭𝐚𝐭𝐢𝐬𝐭𝐢𝐜𝐬

👥 𝐓𝐨𝐭𝐚𝐥 𝐔𝐬𝐞𝐫𝐬: {total_users}
⛔ 𝐁𝐚𝐧𝐧𝐞𝐝 𝐔𝐬𝐞𝐫𝐬: {banned_users}
✅ 𝐀𝐜𝐭𝐢𝐯𝐞 𝐔𝐬𝐞𝐫𝐬: {total_users - banned_users}""")
            await update.message.reply_text(stats)
        else:
            await update.message.reply_text(bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!"))
    
    elif text == bold_text("⛔ 𝐁𝐚𝐧 𝐔𝐬𝐞𝐫"):
        if user_id in ADMINS:
            await update.message.reply_text(
                bold_text("⛔ 𝐒𝐞𝐧𝐝 𝐦𝐞 𝐭𝐡𝐞 𝐮𝐬𝐞𝐫 𝐈𝐃 𝐭𝐨 𝐛𝐚𝐧:\n\n𝐅𝐨𝐫𝐦𝐚𝐭: user_id reason")
            )
            context.user_data['ban_mode'] = True
        else:
            await update.message.reply_text(bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!"))
    
    elif text == bold_text("✅ 𝐔𝐧𝐛𝐚𝐧 𝐔𝐬𝐞𝐫"):
        if user_id in ADMINS:
            await update.message.reply_text(
                bold_text("✅ 𝐒𝐞𝐧𝐝 𝐦𝐞 𝐭𝐡𝐞 𝐮𝐬𝐞𝐫 𝐈𝐃 𝐭𝐨 𝐮𝐧𝐛𝐚𝐧:\n\n𝐅𝐨𝐫𝐦𝐚𝐭: user_id")
            )
            context.user_data['unban_mode'] = True
        else:
            await update.message.reply_text(bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!"))
    
    elif text == bold_text("📊 𝐒𝐭𝐚𝐭𝐬"):
        if user_id in ADMINS:
            conn = sqlite3.connect('exu_bot.db')
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM users")
            total = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM broadcasts")
            total_broadcasts = c.fetchone()[0]
            conn.close()
            
            stats = bold_text(f"""📈 𝐁𝐨𝐭 𝐒𝐭𝐚𝐭𝐢𝐬𝐭𝐢𝐜𝐬

👥 𝐓𝐨𝐭𝐚𝐥 𝐔𝐬𝐞𝐫𝐬: {total}
📢 𝐓𝐨𝐭𝐚𝐥 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭𝐬: {total_broadcasts}
🤖 𝐁𝐨𝐭 𝐒𝐭𝐚𝐭𝐮𝐬: 𝐀𝐜𝐭𝐢𝐯𝐞
📱 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩: 𝐀𝐜𝐭𝐢𝐯𝐞""")
            await update.message.reply_text(stats)
        else:
            await update.message.reply_text(bold_text("❌ 𝐀𝐜𝐜𝐞𝐬𝐬 𝐃𝐞𝐧𝐢𝐞𝐝!"))
    
    elif text == bold_text("⬅️ 𝐁𝐚𝐜𝐤"):
        # Return to main menu based on user type
        if user_id in ADMINS:
            keyboard = ADMIN_KEYBOARD_MAIN
        else:
            keyboard = USER_KEYBOARD
        
        await update.message.reply_text(
            bold_text("🔙 𝐌𝐚𝐢𝐧 𝐌𝐞𝐧𝐮"),
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )

# ------------------------ MESSAGE HANDLER FOR ADMIN ACTIONS ------------------------
async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all text messages"""
    user_id = update.effective_user.id
    message_text = update.message.text
    
    # List of all button texts (both user and admin)
    all_buttons = [
        bold_text("🚀 𝐎𝐩𝐞𝐧 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩"), bold_text("ℹ️ 𝐈𝐧𝐟𝐨"), bold_text("👨‍💻 𝐃𝐞𝐯 𝐈𝐧𝐟𝐨"),
        bold_text("🔒 𝐀𝐝𝐦𝐢𝐧"), bold_text("📢 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭"), bold_text("👥 𝐔𝐬𝐞𝐫𝐬"),
        bold_text("⛔ 𝐁𝐚𝐧 𝐔𝐬𝐞𝐫"), bold_text("✅ 𝐔𝐧𝐛𝐚𝐧 𝐔𝐬𝐞𝐫"), bold_text("📊 𝐒𝐭𝐚𝐭𝐬"), 
        bold_text("⬅️ 𝐁𝐚𝐜𝐤")
    ]
    
    # If it's a button, handle it
    if message_text in all_buttons:
        await buttons(update, context)
        return
    
    # Handle broadcast mode
    if context.user_data.get('broadcast_mode'):
        if user_id in ADMINS:
            await update.message.reply_text(bold_text("📢 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭𝐢𝐧𝐠... 𝐏𝐥𝐞𝐚𝐬𝐞 𝐰𝐚𝐢𝐭"))
            successful, failed, total = await broadcast_message(context, message_text, user_id)
            await update.message.reply_text(
                bold_text(f"✅ 𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭 𝐂𝐨𝐦𝐩𝐥𝐞𝐭𝐞𝐝!\n\n"
                         f"📊 𝐓𝐨𝐭𝐚𝐥: {total}\n"
                         f"✅ 𝐒𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥: {successful}\n"
                         f"❌ 𝐅𝐚𝐢𝐥𝐞𝐝: {failed}")
            )
            context.user_data['broadcast_mode'] = False
        return
    
    # Handle ban mode
    if context.user_data.get('ban_mode'):
        if user_id in ADMINS:
            try:
                parts = message_text.split()
                if len(parts) >= 1:
                    ban_user_id = int(parts[0])
                    reason = " ".join(parts[1:]) if len(parts) > 1 else "No reason"
                    if ban_user(ban_user_id, user_id, reason):
                        await update.message.reply_text(
                            bold_text(f"✅ 𝐔𝐬𝐞𝐫 {ban_user_id} 𝐡𝐚𝐬 𝐛𝐞𝐞𝐧 𝐛𝐚𝐧𝐧𝐞𝐝!\n𝐑𝐞𝐚𝐬𝐨𝐧: {reason}")
                        )
                    else:
                        await update.message.reply_text(bold_text("❌ 𝐅𝐚𝐢𝐥𝐞𝐝 𝐭𝐨 𝐛𝐚𝐧 𝐮𝐬𝐞𝐫"))
                else:
                    await update.message.reply_text(
                        bold_text("❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐟𝐨𝐫𝐦𝐚𝐭!\n\n𝐔𝐬𝐞: user_id reason")
                    )
            except:
                await update.message.reply_text(bold_text("❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐮𝐬𝐞𝐫 𝐈𝐃!"))
            context.user_data['ban_mode'] = False
        return
    
    # Handle unban mode
    if context.user_data.get('unban_mode'):
        if user_id in ADMINS:
            try:
                unban_user_id = int(message_text)
                if unban_user(unban_user_id):
                    await update.message.reply_text(
                        bold_text(f"✅ 𝐔𝐬𝐞𝐫 {unban_user_id} 𝐡𝐚𝐬 𝐛𝐞𝐞𝐧 𝐮𝐧𝐛𝐚𝐧𝐧𝐞𝐝!")
                    )
                else:
                    await update.message.reply_text(bold_text("❌ 𝐅𝐚𝐢𝐥𝐞𝐝 𝐭𝐨 𝐮𝐧𝐛𝐚𝐧 𝐮𝐬𝐞𝐫"))
            except:
                await update.message.reply_text(bold_text("❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐮𝐬𝐞𝐫 𝐈𝐃!"))
            context.user_data['unban_mode'] = False
        return

# ------------------------ FLASK ------------------------
app = Flask(__name__)

@app.route('/')
def home():
    conn = sqlite3.connect('exu_bot.db')
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    conn.close()
    
    return jsonify({
        "status": "active",
        "bot": "EXUCODER5_BOT",
        "mini_app": MINI_APP_DEEP_LINK,
        "required_channels": REQUIRED_CHANNELS,
        "total_users": total_users,
        "admins": ADMINS,
        "message": "🚀 EXU Hosting Bot is Running!"
    })

@app.route('/health')
def health():
    return jsonify({"status": "healthy", "bot": "running", "timestamp": datetime.now().isoformat()})

def run_flask():
    app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False)

# ------------------------ RUN ------------------------
def run_bot():
    """Main function to run the bot"""
    try:
        app_bot = ApplicationBuilder().token(BOT_TOKEN).build()
        app_bot.add_handler(CommandHandler("start", start))
        app_bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_messages))
        app_bot.add_handler(CallbackQueryHandler(callback_handler))
        
        print("=" * 60)
        print("🤖 𝐄𝐗𝐔 𝐇𝐨𝐬𝐭𝐢𝐧𝐠 𝐁𝐨𝐭 𝐢𝐬 𝐑𝐮𝐧𝐧𝐢𝐧𝐠...")
        print(f"🔗 𝐌𝐢𝐧𝐢 𝐀𝐩𝐩 𝐃𝐞𝐞𝐩 𝐋𝐢𝐧𝐤: {MINI_APP_DEEP_LINK}")
        print(f"📢 𝐑𝐞𝐪𝐮𝐢𝐫𝐞𝐝 𝐂𝐡𝐚𝐧𝐧𝐞𝐥𝐬: {', '.join(REQUIRED_CHANNELS)}")
        print(f"👑 𝐀𝐝𝐦𝐢𝐧𝐬: {ADMINS}")
        print(f"🌐 𝐅𝐥𝐚𝐬𝐤 𝐒𝐞𝐫𝐯𝐞𝐫: http://localhost:{PORT}")
        print("=" * 60)
        
        # Start polling
        app_bot.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except Exception as e:
        logger.error(f"Error running bot: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    # Start Flask in background thread
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()
    
    # Run bot in main thread
    run_bot()
