import asyncio
import logging
import re
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.enums import ParseMode
import aiohttp

from parser import (
    load_data, save_data, get_user_activity, 
    format_activity, check_new_activities,
    extract_username, get_wallet_from_username
)

# ========== SETTINGS ==========
# Get your token from @BotFather in Telegram
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# Check interval for new bets (in seconds)
CHECK_INTERVAL = 30  # every 30 seconds

# ===============================

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot initialization
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# User IDs who can control the bot (will be filled automatically)
authorized_users = set()


def is_wallet_address(text: str) -> bool:
    """Check if text is a wallet address"""
    return bool(re.match(r'^0x[a-fA-F0-9]{40}$', text.strip()))


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """/start command"""
    authorized_users.add(message.from_user.id)
    
    await message.answer(
        "👋 <b>Hi! I'm a bot for tracking bets on Polymarket.</b>\n\n"
        "📋 <b>How to add a user:</b>\n\n"
        "1️⃣ Send a profile link:\n"
        "<code>https://polymarket.com/@username</code>\n\n"
        "2️⃣ Or wallet address:\n"
        "<code>0x2B5EF92de415c159C6fB31ADDE7Bb2297D475F62</code>\n\n"
        "📋 <b>Commands:</b>\n"
        "/list - List of tracked users\n"
        "/check <code>name</code> - Recent bets\n"
        "/remove <code>name</code> - Remove user\n"
        "/help - Help",
        parse_mode=ParseMode.HTML
    )


@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """/help command"""
    await message.answer(
        "📖 <b>How to use the bot:</b>\n\n"
        "✅ <b>Method 1 - Link:</b>\n"
        "Just send a profile link:\n"
        "<code>https://polymarket.com/@username</code>\n\n"
        "✅ <b>Method 2 - Wallet:</b>\n"
        "Send wallet address directly:\n"
        "<code>0x2B5EF92de415c159C6fB31ADDE7Bb2297D475F62</code>\n\n"
        "🔍 <b>How to find wallet:</b>\n"
        "1. Open profile on Polymarket\n"
        "2. F12 → Network → Refresh page\n"
        "3. Find request with user=0x...\n\n"
        "Bot checks bets every 30 seconds! 🔔",
        parse_mode=ParseMode.HTML
    )


@dp.message(Command("add"))
async def cmd_add(message: types.Message):
    """Add user for tracking"""
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.answer(
            "❌ Usage:\n\n"
            "<code>/add https://polymarket.com/@username</code>\n"
            "or\n"
            "<code>/add 0x...</code> (wallet address)",
            parse_mode=ParseMode.HTML
        )
        return
    
    await add_user(message, args[1])


@dp.message(F.text)
async def handle_text(message: types.Message):
    """Handle any text"""
    # Ignore commands
    if message.text.startswith('/'):
        return
    
    text = message.text.strip()
    
    # Check if it's wallet address or link/username
    if is_wallet_address(text) or "polymarket.com/@" in text or text.startswith("@"):
        authorized_users.add(message.from_user.id)
        await add_user(message, text)


async def add_user(message: types.Message, text: str):
    """Add user by link, username or wallet"""
    text = text.strip()
    
    # If it's wallet address directly
    if is_wallet_address(text):
        wallet = text
        username = wallet[:10]  # Use beginning of wallet as name
        
        await message.answer(f"🔍 Checking wallet <code>{wallet[:10]}...{wallet[-6:]}</code>...", parse_mode=ParseMode.HTML)
        
        async with aiohttp.ClientSession() as session:
            # Check if wallet is valid - get its activity
            activities = await get_user_activity(session, wallet, limit=1)
            
            if not activities:
                await message.answer(
                    "⚠️ This wallet has no activity or doesn't exist.\n"
                    "But I'll add it for tracking anyway.",
                    parse_mode=ParseMode.HTML
                )
            
            # Get name from activity if available
            name = username
            if activities:
                name = activities[0].get("pseudonym") or activities[0].get("name") or username
            
            # Load data
            data = load_data()
            
            # Check for duplicate
            for existing_name, info in data["users"].items():
                existing_wallet = info if isinstance(info, str) else info.get("wallet")
                if existing_wallet and existing_wallet.lower() == wallet.lower():
                    await message.answer(
                        f"⚠️ This wallet is already tracked under name <b>{existing_name}</b>",
                        parse_mode=ParseMode.HTML
                    )
                    return
            
            # Add user
            data["users"][name] = {
                "wallet": wallet,
                "name": name,
                "username": name
            }
            
            if activities:
                data["last_activities"][wallet] = activities[0].get("timestamp", 0)
            
            save_data(data)
            
            await message.answer(
                f"✅ <b>{name}</b> added!\n\n"
                f"💼 Wallet: <code>{wallet[:10]}...{wallet[-6:]}</code>\n\n"
                f"I'll track new bets! 🔔",
                parse_mode=ParseMode.HTML
            )
            return
    
    # Otherwise it's link or username
    username = extract_username(text)
    
    if not username:
        await message.answer(
            "❌ Can't recognize.\n\n"
            "Send:\n"
            "• <code>https://polymarket.com/@username</code>\n"
            "• or wallet: <code>0x...</code>",
            parse_mode=ParseMode.HTML
        )
        return
    
    await message.answer(f"🔍 Looking for profile <b>@{username}</b>...", parse_mode=ParseMode.HTML)
    
    async with aiohttp.ClientSession() as session:
        profile = await get_wallet_from_username(session, username)
        
        if not profile or not profile.get("wallet"):
            await message.answer(
                f"❌ Couldn't find wallet for <b>@{username}</b>.\n\n"
                f"💡 <b>Try sending wallet address directly:</b>\n"
                f"1. Open profile on Polymarket\n"
                f"2. F12 → Network → Refresh page\n"
                f"3. Find request with <code>user=0x...</code>\n"
                f"4. Send me that address",
                parse_mode=ParseMode.HTML
            )
            return
        
        # Load data
        data = load_data()
        
        # Check for duplicate
        for name, info in data["users"].items():
            wallet = info if isinstance(info, str) else info.get("wallet")
            if wallet == profile["wallet"]:
                await message.answer(
                    f"⚠️ <b>@{username}</b> is already tracked",
                    parse_mode=ParseMode.HTML
                )
                return
        
        # Add user
        data["users"][username] = {
            "wallet": profile["wallet"],
            "name": profile["name"],
            "username": username
        }
        
        activities = await get_user_activity(session, profile["wallet"], limit=1)
        if activities:
            data["last_activities"][profile["wallet"]] = activities[0].get("timestamp", 0)
        
        save_data(data)
        
        await message.answer(
            f"✅ <b>{profile['name']}</b> (@{username}) added!\n\n"
            f"🔗 https://polymarket.com/@{username}\n"
            f"💼 Wallet: <code>{profile['wallet'][:10]}...{profile['wallet'][-6:]}</code>\n\n"
            f"I'll track new bets! 🔔",
            parse_mode=ParseMode.HTML
        )


@dp.message(Command("remove"))
async def cmd_remove(message: types.Message):
    """Remove user"""
    args = message.text.split()[1:] if len(message.text.split()) > 1 else []
    
    if len(args) < 1:
        await message.answer("❌ Usage: <code>/remove name</code>", parse_mode=ParseMode.HTML)
        return
    
    name = args[0].lstrip('@')
    data = load_data()
    
    if name not in data["users"]:
        await message.answer(f"❌ <b>{name}</b> not found.", parse_mode=ParseMode.HTML)
        return
    
    info = data["users"].pop(name)
    wallet = info if isinstance(info, str) else info.get("wallet")
    if wallet in data["last_activities"]:
        del data["last_activities"][wallet]
    
    save_data(data)
    
    await message.answer(f"✅ <b>{name}</b> removed.", parse_mode=ParseMode.HTML)


@dp.message(Command("list"))
async def cmd_list(message: types.Message):
    """List of tracked users"""
    data = load_data()
    
    if not data["users"]:
        await message.answer(
            "📋 List is empty.\n\n"
            "Send a link or wallet to add!",
            parse_mode=ParseMode.HTML
        )
        return
    
    users_list = []
    for username, info in data["users"].items():
        name = info.get("name", username) if isinstance(info, dict) else username
        wallet = info.get("wallet", "") if isinstance(info, dict) else info
        users_list.append(f"• <b>{name}</b>\n  <code>{wallet[:10]}...{wallet[-6:]}</code>")
    
    await message.answer(
        f"📋 <b>Tracked ({len(data['users'])}):</b>\n\n" + "\n\n".join(users_list),
        parse_mode=ParseMode.HTML
    )


@dp.message(Command("check"))
async def cmd_check(message: types.Message):
    """Check recent bets"""
    args = message.text.split()[1:] if len(message.text.split()) > 1 else []
    
    if len(args) < 1:
        await message.answer("❌ Usage: <code>/check name</code>", parse_mode=ParseMode.HTML)
        return
    
    name = args[0].lstrip('@')
    data = load_data()
    
    if name not in data["users"]:
        await message.answer(f"❌ <b>{name}</b> not found.", parse_mode=ParseMode.HTML)
        return
    
    info = data["users"][name]
    wallet = info if isinstance(info, str) else info.get("wallet")
    
    await message.answer("🔍 Loading...")
    
    async with aiohttp.ClientSession() as session:
        activities = await get_user_activity(session, wallet, limit=5)
        
        if not activities:
            await message.answer("❌ No bets found")
            return
        
        for activity in activities[:3]:
            await message.answer(format_activity(activity), parse_mode=ParseMode.HTML)
            await asyncio.sleep(0.3)


async def monitor_activities():
    """Background monitoring"""
    await asyncio.sleep(5)
    
    logger.info("🔄 Monitoring started")
    
    while True:
        try:
            data = load_data()
            
            if data["users"]:
                async with aiohttp.ClientSession() as session:
                    new_activities = await check_new_activities(session, data)
                    
                    if new_activities:
                        save_data(data)
                        
                        for user_id in authorized_users:
                            for activity in new_activities:
                                try:
                                    await bot.send_message(
                                        user_id,
                                        format_activity(activity),
                                        parse_mode=ParseMode.HTML
                                    )
                                    await asyncio.sleep(0.3)
                                except Exception as e:
                                    logger.error(f"Error: {e}")
        
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
        
        await asyncio.sleep(CHECK_INTERVAL)


async def main():
    """Start bot"""
    asyncio.create_task(monitor_activities())
    logger.info("🚀 Bot started!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
