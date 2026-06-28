import telebot
import time
import random
import sqlite3
from threading import Thread

# --- CONFIGURATION ---
BOT_TOKEN = "7844116944:AAFrSvo7uHIFX6CsILjp_aBZMbnVo0Um9Rw"  # Put token here from @BotFather
ADMIN_ID = 6859793726             # Put your numerical Telegram Account ID here
MAIN_CHANNEL_ID = "-1003994642949" # Main channel username for verification

bot = telebot.TeleBot(BOT_TOKEN)

# --- STICKERS ---
STICKERS = {
    "WELCOME": "CAACAgQAAxkBAAICJWo3oinGSVIhvkxW3w7DvmgS2Wj_AAK6FQACI6RAU27idBKPTx4HHgQ",
    "GRANTED": "CAACAgIAAxkBAAICKWo3okIxitwr2jRra9WHznLwNzlWAAKjEAAChQOpSLvmFxUhFJSDHgQ",
    "SUCCESS": "CAACAgQAAxkBAAICLWo3olGp4eugowO8yecC8R3qrCsdAAIwDAACwhUgUvFecrKaOT2PHgQ",
    "LOADING": "CAACAgUAAxkBAAICMWo3ooSsPbx67tWrSP2E5IFAfeGIAAIZCAACTyTJVg0m-XQjRkvJHgQ",
    "SPIN_A": "CAACAgEAAxkBAAICNWo3osNEuN5uiUz71qmYlEclG9-ZAAKtAQACF9XBRpckUOQeBSipHgQ",
    "SPIN_B": "CAACAgIAAxkBAAICOWo3ovJoMZ9B4TgbmHRxWgpG8JucAAJZTgAC4s_BSAXuwXBKFfoSHgQ"
}

# --- DATABASE SETUP ---
def get_db():
    return sqlite3.connect("earning_bot.db", check_same_thread=False)

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY, balance REAL DEFAULT 0.0,
                        upi_id TEXT DEFAULT 'NONE', upi_changes INTEGER DEFAULT 0,
                        upi_lock_time INTEGER DEFAULT 0, last_spin_reset INTEGER DEFAULT 0,
                        spin_count INTEGER DEFAULT 0, refer_count INTEGER DEFAULT 0, 
                        spins_available INTEGER DEFAULT 0, active_ref_token TEXT DEFAULT 'NONE')''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS promo_codes (
                        code TEXT PRIMARY KEY, reward_value REAL, expire_time INTEGER)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS channels (link TEXT PRIMARY KEY)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS joined_tasks (
                        user_id INTEGER, link TEXT, PRIMARY KEY(user_id, link))''')
    
    cursor.execute("SELECT COUNT(*) FROM channels")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT OR IGNORE INTO channels VALUES (?)", 
                           [("https://t.me/ethtical_zone",), ("https://t.me/EliteHubZone",), ("https://t.me/+pTXLcyL0wQtmNjU1",)])
    conn.commit()
    conn.close()

init_db()

# --- HELPER FUNCTIONS ---
def fire_sticker(chat_id, key):
    try:
        msg = bot.send_sticker(chat_id, STICKERS[key])
        def auto_purge():
            time.sleep(2)
            try: bot.delete_message(chat_id, msg.message_id)
            except: pass
        Thread(target=auto_purge).start()
    except: pass

def is_user_joined(user_id):
    try:
        member = bot.get_chat_member(MAIN_CHANNEL_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except: return False

# --- KEYBOARDS (ROWS & COLUMNS) ---
def main_menu_keyboard():
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("🔗 Refer & Earn"), telebot.types.KeyboardButton("📢 Channel Tasks"))
    markup.row(telebot.types.KeyboardButton("🎡 Spin & Earn"), telebot.types.KeyboardButton("💰 Withdraw Money"))
    markup.row(telebot.types.KeyboardButton("📊 Check My Balance"), telebot.types.KeyboardButton("🎟️ Bonus Code"))
    return markup

def back_keyboard():
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("🔙 Back to Main Menu"))
    return markup

# --- MAIN MENU ENGINE ---
@bot.message_handler(commands=['start'])
def handle_start(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    text_args = message.text.split()
    referred_by = None
    if len(text_args) > 1 and text_args[1].startswith("REF_"):
        try:
            parts = text_args[1].split("_")
            token_owner = int(parts[1])
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("SELECT active_ref_token FROM users WHERE user_id = ?", (token_owner,))
            row = cursor.fetchone()
            if row and row[0] == text_args[1] and token_owner != user_id:
                referred_by = token_owner
            conn.close()
        except: pass

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()

    if not is_user_joined(user_id):
        decline_text = (
            "╔══════════════════════════════════╗\n"
            "   ⚠️ ACCESS DENIED • JOIN CHANNEL ⚠️\n"
            "╚══════════════════════════════════╝\n"
            " Please join our channel first to get access.\n"
            " Without joining you cannot earn money.\n\n"
            " 📢 Channel: https://t.me/ethtical_zone\n"
            " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            " Join channel and click Verify button below."
        )
        markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.row(telebot.types.KeyboardButton("🔄 Verify Join Status"))
        bot.send_message(user_id, decline_text, reply_markup=markup)
        return

    if referred_by:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET balance = balance + 4, refer_count = refer_count + 1, spins_available = spins_available + (case when (refer_count + 1) % 3 == 0 then 1 else 0 end), active_ref_token = 'NONE' WHERE user_id = ?", (referred_by,))
        conn.commit()
        conn.close()
        try: bot.send_message(referred_by, "🎉 *New Referral Success!* You earned ₹4. Your link expired successfully.", parse_mode="Markdown")
        except: pass

    fire_sticker(user_id, "GRANTED")
    welcome_text = (
        "╔══════════════════════════════════╗\n"
        "   🌟 WELCOME TO THE EARNING BOT 🌟\n"
        "╚══════════════════════════════════╝\n"
        " This is a simple and genuine earning bot.\n"
        " You can earn money by inviting your friends,\n"
        " completing join tasks, and spinning the wheel.\n"
        " All payments are clear, safe, and honest.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " 👉 Click any button below from menu to start."
    )
    bot.send_message(user_id, welcome_text, reply_markup=main_menu_keyboard())

@bot.message_handler(func=lambda m: m.text in ["🔄 Verify Join Status", "🔙 Back to Main Menu"])
def route_back_main(message):
    handle_start(message)

# --- REFER & EARN ---
@bot.message_handler(func=lambda msg: msg.text == "🔗 Refer & Earn")
def show_refer_panel(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    current_stamp = int(time.time())
    new_token = f"REF_{user_id}_{current_stamp}"
    shareable_link = f"https://t.me/{bot.get_me().username}?start={new_token}"
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET active_ref_token = ? WHERE user_id = ?", (new_token, user_id))
    conn.commit()
    conn.close()

    refer_msg = (
        "╔══════════════════════════════════╗\n"
        "   🔗 REFER AND EARN SYSTEM 🔗\n"
        "╚══════════════════════════════════╝\n"
        " Share your special link to invite friends.\n"
        " You will earn ₹4 Rupees for each valid join.\n"
        " Note: Your link will expire after one use.\n"
        " Create a naya link every time from here.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f" 🔗 *Your One-Time Link Below:* \n `{shareable_link}`"
    )
    bot.send_message(user_id, refer_msg, parse_mode="Markdown", reply_markup=back_keyboard())

# --- CHANNEL/GROUP TASKS (DYNAMIC LINK TRACKING) ---
@bot.message_handler(func=lambda msg: msg.text == "📢 Channel Tasks")
def show_tasks_panel(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT link FROM channels")
    all_channels = [r[0] for r_rows in cursor.fetchall() for r in [r_rows]]
    
    cursor.execute("SELECT link FROM joined_tasks WHERE user_id = ?", (user_id,))
    joined_channels = [r[0] for r_rows in cursor.fetchall() for r in [r_rows]]
    conn.close()

    # Find channels that the user hasn't joined/claimed rewards for yet
    pending_channels = [c for c in all_channels if c not in joined_channels]

    if not pending_channels:
        bot.send_message(user_id, "╔══════════════════════════════════╗\n   📢 ALL TASKS COMPLETED 📢\n╚══════════════════════════════════╝\n You have already joined all active groups.\n Check back later when admin adds new links!", reply_markup=main_menu_keyboard())
        return

    task_msg = (
        "╔══════════════════════════════════╗\n"
        "   📢 NEW CHANNELS AVAILABLE 📢\n"
        "╚══════════════════════════════════╝\n"
        " Join these new groups below to earn cash:\n"
        " You get ₹5 for every single group join.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Click buttons below to join directly:"
    )
    
    markup = telebot.types.InlineKeyboardMarkup()
    for i, link in enumerate(pending_channels, 1):
        markup.add(telebot.types.InlineKeyboardButton(text=f"🔊 Join Group {i}", url=link))
        
    bot.send_message(user_id, task_msg, reply_markup=markup)
    
    claim_markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    claim_markup.row(telebot.types.KeyboardButton("✅ Claim Pending Rewards"), telebot.types.KeyboardButton("🔙 Back to Main Menu"))
    bot.send_message(user_id, "👇 After joining the new links, click below:", reply_markup=claim_markup)

@bot.message_handler(func=lambda msg: msg.text == "✅ Claim Pending Rewards")
def process_task_rewards(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT link FROM channels")
    all_channels = [r[0] for r_rows in cursor.fetchall() for r in [r_rows]]
    
    cursor.execute("SELECT link FROM joined_tasks WHERE user_id = ?", (user_id,))
    joined_channels = [r[0] for r_rows in cursor.fetchall() for r in [r_rows]]
    
    pending_channels = [c for c in all_channels if c not in joined_channels]

    if not pending_channels:
        bot.send_message(user_id, "❌ No pending rewards to claim.")
        conn.close()
        return

    total_gained = 0
    for link in pending_channels:
        cursor.execute("INSERT OR IGNORE INTO joined_tasks (user_id, link) VALUES (?, ?)", (user_id, link))
        total_gained += 5

    # Give extra bonus reward if they just cleared all tasks
    cursor.execute("SELECT COUNT(*) FROM joined_tasks WHERE user_id = ?", (user_id,))
    user_total_joined = cursor.fetchone()[0]
    if user_total_joined == len(all_channels):
        total_gained += 5

    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (total_gained, user_id))
    conn.commit()
    conn.close()
    
    fire_sticker(user_id, "SUCCESS")
    bot.send_message(user_id, f"🎉 *Task Reward Claimed!* ₹{total_gained}.00 added to your account balance.", parse_mode="Markdown", reply_markup=main_menu_keyboard())

# --- SPIN AND EARN ENGINE (STRICT 2 SPINS / 24H) ---
@bot.message_handler(func=lambda msg: msg.text == "🎡 Spin & Earn")
def show_spin_panel(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT last_spin_reset, spin_count, spins_available FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    now = int(time.time())
    diff = now - row[0]
    spin_count = row[1]
    extra_spins = row[2]
    cooldown = 24 * 3600

    # Reset daily limit after 24 hours pass
    if diff >= cooldown:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET spin_count = 0, last_spin_reset = ? WHERE user_id = ?", (now, user_id))
        conn.commit()
        conn.close()
        spin_count = 0

    if spin_count >= 2 and extra_spins <= 0:
        timeLeft = cooldown - diff
        h = timeLeft // 3600
        m = (timeLeft % 3600) // 60
        bot.send_message(user_id, f"⏳ *LIVE TIMER COOLDOWN SYSTEM:*\n You have reached your max limit of 2 spins per day.\n Please wait `{h} hours and {m} minutes` for reset.\n\n 💡 Refer 3 new users to instantly bypass this and get 1 Free Bonus Spin!", parse_mode="Markdown")
        return

    spin_desc = (
        "╔══════════════════════════════════╗\n"
        "   🎡 LIVE ADVANCED SPIN WHEEL 🎡\n"
        "╚══════════════════════════════════╝\n"
        " Try your luck below to win free cash prizes:\n"
        " ⭐ Max Limit: 2 Spins every 24 Hours.\n"
        " ⭐ Minimum Floor Reward: ₹10 Cash\n"
        " 🚀 Multiplier Note: Higher refers increase luck!\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Press the button below to turn the live wheel."
    )
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("🎰 ACTIVATE LUCKY SPIN"), telebot.types.KeyboardButton("🔙 Back to Main Menu"))
    bot.send_message(user_id, spin_desc, reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "🎰 ACTIVATE LUCKY SPIN")
def execute_spin_wheel(message):
    user_id = message.chat.id
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT last_spin_reset, spin_count, spins_available, balance, refer_count FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    now = int(time.time())
    diff = now - row[0]
    spin_count = row[1]
    extra_spins = row[2]
    balance = row[3]
    ref_count = row[4]

    if diff >= cooldown:
        spin_count = 0
        cursor.execute("UPDATE users SET spin_count = 0, last_spin_reset = ? WHERE user_id = ?", (now, user_id))
        conn.commit()

    if spin_count >= 2 and extra_spins <= 0:
        bot.send_message(user_id, "❌ Cooldown active. Cannot spin right now.")
        conn.close()
        return

    fire_sticker(user_id, random.choice(["SPIN_A", "SPIN_B"]))
    
    roll = random.randint(1, 100)
    bonus_luck = min(15, ref_count // 2) 
    roll_check = roll - bonus_luck

    if roll_check <= 5:
        win = 50.0  
    elif roll_check <= 15:
        win = random.choice([25.0, 30.0, 35.0, 40.0]) 
    elif roll_check <= 45:
        win = random.choice([15.0, 18.0, 20.0, 22.0, 24.0]) 
    else:
        win = random.choice([10.0, 11.0, 12.0, 13.0, 14.0, 15.0]) 
        
    new_bal = balance + win
    
    if spin_count < 2:
        cursor.execute("UPDATE users SET balance = ?, spin_count = spin_count + 1 WHERE user_id = ?", (new_bal, user_id))
    else:
        cursor.execute("UPDATE users SET balance = ?, spins_available = spins_available - 1 WHERE user_id = ?", (new_bal, user_id))
        
    conn.commit()
    conn.close()

    anim = bot.send_message(user_id, "🎰 [■□□□□□□□□□] Spinning wheel hub...")
    time.sleep(0.6)
    bot.edit_message_text("🎰 [■■■■■□□□□□] Shuffling data numbers...", user_id, anim.message_id)
    time.sleep(0.6)
    bot.edit_message_text("🎰 [■■■■■■■■■□] Confirming with database ledger...", user_id, anim.message_id)
    time.sleep(0.5)
    
    final_txt = (
        "╔══════════════════════════════════╗\n"
        "   🎉 SPIN WHEEL SUCCESS RESULTS 🎉\n"
        "╚══════════════════════════════════╝\n"
        f" 💰 Amount Won: ₹{win:.2f} credited to wallet.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Check your balance tab to see updated points."
    )
    bot.edit_message_text(final_txt, user_id, anim.message_id)

# --- WITHDRAW CORE HUB ---
@bot.message_handler(func=lambda msg: msg.text == "💰 Withdraw Money")
def view_withdrawal_hub(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    hub_text = (
        "╔══════════════════════════════════╗\n"
        "   💰 MONEY CASHOUT CENTRE HUB 💰\n"
        "╚══════════════════════════════════╝\n"
        " Choose your favorite payout method option below.\n"
        " Make sure to double check details before sending.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Choose either UPI route or Google Play Card keys."
    )
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("💸 Withdraw with UPI"), telebot.types.KeyboardButton("🎁 Google Play Redeem Code"))
    markup.row(telebot.types.KeyboardButton("🔙 Back to Main Menu"))
    bot.send_message(user_id, hub_text, reply_markup=markup)

# --- UPI WITHDRAW CHAIN ---
@bot.message_handler(func=lambda msg: msg.text == "💸 Withdraw with UPI")
def process_upi_withdrawal_step1(message):
    user_id = message.chat.id
    info = (
        "╔══════════════════════════════════╗\n"
        "   💸 UPI CASHOUT INSTRUCTIONS 💸\n"
        "╚══════════════════════════════════╝\n"
        " Minimum threshold amount needed is ₹120.\n"
        " Please collect enough money balance first.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Click continue setup button below to type details."
    )
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("🚀 Continue with UPI"), telebot.types.KeyboardButton("🔙 Back to Main Menu"))
    bot.send_message(user_id, info, reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "🚀 Continue with UPI")
def init_upi_input_validation(message):
    user_id = message.chat.id
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT upi_changes, upi_lock_time FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    now = int(time.time())
    if row[0] >= 2 and (now - row[1]) < (60 * 24 * 3600):
        bot.send_message(user_id, "❌ *UPI UPDATE LOCK ACTIVE:*\n You can change your UPI address only 2 times in 2 months window setup.", parse_mode="Markdown")
        return

    prompt = (
        "╔══════════════════════════════════╗\n"
        "   ✍️ TYPE YOUR WORKING UPI ID NOW \n"
        "╚══════════════════════════════════╝\n"
        " Note: Payment process with manual method so\n"
        " please enter a valid UPI ID, otherwise money\n"
        " loss is your own risk. Only 2 chances to\n"
        " change your UPI ID in 2 months total.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    msg = bot.send_message(user_id, prompt)
    bot.register_next_step_handler(msg, commit_upi_address)

def commit_upi_address(message):
    user_id = message.chat.id
    upi_string = message.text.strip()
    
    if "🔙" in upi_string or "/" in upi_string:
        bot.send_message(user_id, "Cancelled.", reply_markup=main_menu_keyboard())
        return

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT upi_changes FROM users WHERE user_id = ?", (user_id,))
    count = cursor.fetchone()[0]
    
    cursor.execute("UPDATE users SET upi_id = ?, upi_changes = ?, upi_lock_time = ? WHERE user_id = ?", (upi_string, count + 1, int(time.time()), user_id))
    conn.commit()
    conn.close()

    bot.send_message(user_id, "╔══════════════════════════════════╗\n   ✅ UPI SET SUCCESSFUL \n╚══════════════════════════════════╝")
    
    amt_msg = bot.send_message(user_id, "╔══════════════════════════════════╗\n   ✍️ ENTER AMOUNT TO WITHDRAW \n╚══════════════════════════════════╝")
    bot.register_next_step_handler(amt_msg, finalize_upi_withdrawal_payout)

def finalize_upi_withdrawal_payout(message):
    user_id = message.chat.id
    try: amount = float(message.text.strip())
    except:
        bot.send_message(user_id, "❌ Error! Send valid numeric numbers digits only.", reply_markup=main_menu_keyboard())
        return

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT balance, upi_id FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if amount < 120.0 or row[0] < amount:
        bot.send_message(user_id, "╔══════════════════════════════════╗\n   ❌ TRANSACTION REFUSED INVALID \n╚══════════════════════════════════╝\n Minimum balance 120 to withdraw with UPI.\n Get balance by refer, join, and spin wheel\n and then withdraw your money safely.\n ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", reply_markup=main_menu_keyboard())
        conn.close()
        return

    new_balance = row[0] - amount
    cursor.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, user_id))
    conn.commit()
    conn.close()

    prog = bot.send_message(user_id, "⏳ Payment process beginning...")
    time.sleep(0.5)
    
    success_text = (
        "╔══════════════════════════════════╗\n"
        "   ✅ PAYMENT PROCESSING NOW \n"
        "╚══════════════════════════════════╝\n"
        " Payment begin process. Wait 24 hr for\n"
        " withdraw. After admin sees withdraw request\n"
        " admin will transfer your money within an hour.\n"
        " 📊 [■■■■■■■■■■] 100% Request Sent Safely."
    )
    bot.edit_message_text(success_text, user_id, prog.message_id)

    admin_alert = (
        f"🚨 **NEW UPI WITHDRAW REQUEST** 🚨\n\n"
        f" 👤 User ID: `{user_id}`\n"
        f" 💰 Amount: ₹{amount:.2f} INR\n"
        f" 💳 UPI Address: `{row[1]}`\n"
        f" ━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f" Run command after payout:\n `/vf {user_id} {amount}`"
    )
    
    # Direct DM URL button integration
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(telebot.types.InlineKeyboardButton(text="💬 Message User Directly", url=f"tg://user?id={user_id}"))
    bot.send_message(ADMIN_ID, admin_alert, parse_mode="Markdown", reply_markup=markup)

# --- GOOGLE PLAY WITHDRAW CHAIN ---
@bot.message_handler(func=lambda msg: msg.text == "🎁 Google Play Redeem Code")
def process_voucher_step1(message):
    user_id = message.chat.id
    info = (
        "╔══════════════════════════════════╗\n"
        "   🎁 GOOGLE VOUCHER METHOD 🎁\n"
        "╚══════════════════════════════════╝\n"
        " Minimum balance needed here is ₹100.\n"
        " Please collect enough funds before request.\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("🚀 Continue with Voucher"), telebot.types.KeyboardButton("🔙 Back to Main Menu"))
    bot.send_message(user_id, info, reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "🚀 Continue with Voucher")
def handle_voucher_amount_input(message):
    user_id = message.chat.id
    msg = bot.send_message(user_id, "╔══════════════════════════════════╗\n   ✍️ ENTER AMOUNT VALUE (MIN 100) \n╚══════════════════════════════════╝")
    bot.register_next_step_handler(msg, finalize_voucher_payout)

def finalize_voucher_payout(message):
    user_id = message.chat.id
    try: amount = float(message.text.strip())
    except:
        bot.send_message(user_id, "❌ Error! Send numbers only.", reply_markup=main_menu_keyboard())
        return

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if amount < 100.0 or row[0] < amount:
        bot.send_message(user_id, "❌ Minimum balance 100 required for Google Play Cards.", reply_markup=main_menu_keyboard())
        conn.close()
        return

    new_balance = row[0] - amount
    cursor.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, user_id))
    conn.commit()
    conn.close()

    bot.send_message(user_id, "╔══════════════════════════════════╗\n   ✅ VOUCHER REQUEST FILED OK \n╚══════════════════════════════════╝\n Request sent. Wait up to 24 hours timeline.\n Admin will send code keys in DM chat directly.")

    admin_alert = (
        f"🚨 **NEW REDEEM CODE REQUEST** 🚨\n\n"
        f" 👤 User ID: `{user_id}`\n"
        f" 🎁 Cost: ₹{amount:.2f} INR\n"
        f" ━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f" Click button below to DM user code keys manually."
    )
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(telebot.types.InlineKeyboardButton(text="🎁 Send Code to User DM", url=f"tg://user?id={user_id}"))
    bot.send_message(ADMIN_ID, admin_alert, parse_mode="Markdown", reply_markup=markup)

# --- USER PROFILE CHECK BALANCE ---
@bot.message_handler(func=lambda msg: msg.text == "📊 Check My Balance")
def view_balance_statement(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT balance, upi_id, refer_count FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    stats = (
        "╔══════════════════════════════════╗\n"
        "   📊 YOUR LIVING ACCOUNT LEDGER CARD 📊\n"
        "╚══════════════════════════════════╝\n"
        f" 👤 Your User ID: `{user_id}`\n"
        f" 💰 Cash Balance: ₹{row[0]:.2f} INR\n"
        f" 💳 UPI Address: `{row[1]}`\n"
        f" 👥 Total Refers: {row[2]} Accounts\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Keep working hard to reach cash withdrawal milestones!"
    )
    bot.send_message(user_id, stats, parse_mode="Markdown")

# --- BONUS SYSTEM PANELS ---
@bot.message_handler(func=lambda msg: msg.text == "🎟️ Bonus Code")
def show_bonus_panel(message):
    user_id = message.chat.id
    fire_sticker(user_id, "LOADING")
    
    bonus_txt = (
        "╔══════════════════════════════════╗\n"
        "   🎟️ REDEEM PROMO CODE CENTRE 🎟️\n"
        "╚══════════════════════════════════╝\n"
        " Enter a code below to receive free gift coins.\n"
        " Codes are dropped random in channel feeds:\n"
        " 👉 Channel link: https://t.me/ethtical_zone\n"
        " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        " Type or paste your code box string text below:"
    )
    msg = bot.send_message(user_id, bonus_txt, reply_markup=back_keyboard())
    bot.register_next_step_handler(msg, process_coupon_redemption)

def process_coupon_redemption(message):
    user_id = message.chat.id
    code_input = message.text.strip()

    if "🔙" in code_input:
        bot.send_message(user_id, "Returned.", reply_markup=main_menu_keyboard())
        return

    now = int(time.time())
    
    if code_input in ["RC30", "RCLOOT", "BOTBABA"]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET balance = balance + 15.0 WHERE user_id = ?", (user_id,))
        conn.commit()
        conn.close()
        fire_sticker(user_id, "SUCCESS")
        bot.send_message(user_id, "🎉 *Promo Code Applied!* ₹15.00 added to your balance account.", parse_mode="Markdown", reply_markup=main_menu_keyboard())
        return

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT reward_value, expire_time FROM promo_codes WHERE code = ?", (code_input,))
    row = cursor.fetchone()

    if row:
        val, expiry = row[0], row[1]
        if now > expiry:
            bot.send_message(user_id, "❌ *Code Expired!* This code limit timestamp finished.", parse_mode="Markdown", reply_markup=main_menu_keyboard())
            cursor.execute("DELETE FROM promo_codes WHERE code = ?", (code_input,))
            conn.commit()
        else:
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (val, user_id))
            cursor.execute("DELETE FROM promo_codes WHERE code = ?", (code_input,)) 
            conn.commit()
            fire_sticker(user_id, "SUCCESS")
            bot.send_message(user_id, f"🎉 *Promo Success!* ₹{val:.2f} credited inside wallet storage rows.", parse_mode="Markdown", reply_markup=main_menu_keyboard())
    else:
        bot.send_message(user_id, "❌ *Invalid Promo Code.* Try a valid active code.", parse_mode="Markdown", reply_markup=main_menu_keyboard())
    conn.close()

# --- ADMIN POWER COMMAND ENGINE ---
@bot.message_handler(commands=['createcode'])
def admin_create_code(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        args = message.text.split()
        code = args[1]
        val = float(args[2])
        days = int(args[3])
        
        exp_stamp = int(time.time()) + (days * 24 * 3600)
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO promo_codes VALUES (?, ?, ?)", (code, val, exp_stamp))
        conn.commit()
        conn.close()
        bot.reply_to(message, f"✅ *Promo Code Setup Successfully:*\n🔹 Name: `{code}`\n💰 Value: ₹{val}\n⏳ Expiry: `{days} Days`", parse_mode="Markdown")
    except:
        bot.reply_to(message, "❌ *Format Error!* Use: `/createcode CODENAME VALUE DAYS` \nExample: `/createcode RC100 100 26`")

@bot.message_handler(commands=['dlcode'])
def admin_delete_code(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        code = message.text.split()[1]
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM promo_codes WHERE code = ?", (code,))
        conn.commit()
        conn.close()
        bot.reply_to(message, f"🗑️ Code `{code}` removed from databases perfectly.", parse_mode="Markdown")
    except:
        bot.reply_to(message, "❌ Use format: `/dlcode CODENAME`")

@bot.message_handler(commands=['addgrp'])
def admin_add_group(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        link = message.text.split()[1]
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO channels VALUES (?)", (link,))
        conn.commit()
        conn.close()
        bot.reply_to(message, f"✅ New channel link added to system database:\n`{link}`", parse_mode="Markdown")
    except:
        bot.reply_to(message, "❌ Use format: `/addgrp LINK`")

@bot.message_handler(commands=['vf'])
def execute_admin_approval_node(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        args = message.text.split()
        target_client = int(args[1])
        payout_val = args[2]
        
        client_alert = (
            "╔══════════════════════════════════╗\n"
            "   🔔 WITHDRAW APPROVED TRANSACTION 🔔\n"
            "╚══════════════════════════════════╝\n"
            " Admin checked and verified your manual payout request!\n"
            f" 💰 Sent Amount: ₹{payout_val} INR successfully transferred.\n"
            " ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            " Thank you for staying active on our platform system grid!"
        )
        bot.send_message(target_client, client_alert)
        bot.reply_to(message, f"✅ Approved sent confirmation slip to `{target_client}` node.")
    except Exception as err:
        bot.reply_to(message, f"❌ Handler processing fault error link: {str(err)}")

if __name__ == "__main__":
    print("Bot system running smoothly inside Termux/Render server...")
    bot.infinity_polling()

