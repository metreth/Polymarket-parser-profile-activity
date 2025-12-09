import asyncio
import aiohttp
import json
import re
from datetime import datetime
from pathlib import Path

# Polymarket Data API
API_URL = "https://data-api.polymarket.com/activity"
PROFILES_API_URL = "https://data-api.polymarket.com/profiles"

# Data storage file
DATA_FILE = Path(__file__).parent / "data.json"


def load_data() -> dict:
    """Load data from file"""
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"users": {}, "last_activities": {}}


def save_data(data: dict):
    """Save data to file"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def extract_username(url_or_username: str) -> str | None:
    """Extract username from link or return as is"""
    # Remove whitespace
    text = url_or_username.strip()
    
    # If it's a polymarket.com/@username link
    match = re.search(r'polymarket\.com/@([a-zA-Z0-9_-]+)', text)
    if match:
        return match.group(1)
    
    # If it's just @username
    if text.startswith('@'):
        return text[1:]
    
    # If it's username without @
    if re.match(r'^[a-zA-Z0-9_-]+$', text):
        return text
    
    return None


async def get_wallet_from_username(session: aiohttp.ClientSession, username: str) -> dict | None:
    """Get wallet address by username via profiles API"""
    
    # Try profiles endpoint
    url = f"{PROFILES_API_URL}/{username}"
    
    try:
        async with session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                wallet = data.get("proxyWallet") or data.get("address") or data.get("wallet")
                if wallet:
                    return {
                        "wallet": wallet,
                        "name": data.get("name") or data.get("pseudonym") or username,
                        "username": username
                    }
    except Exception as e:
        print(f"Profiles API error: {e}")
    
    # Alternative method - search via gamma-api
    try:
        gamma_url = f"https://gamma-api.polymarket.com/profiles/{username}"
        async with session.get(gamma_url) as response:
            if response.status == 200:
                data = await response.json()
                wallet = data.get("proxyWallet") or data.get("address") or data.get("wallet")
                if wallet:
                    return {
                        "wallet": wallet,
                        "name": data.get("name") or data.get("pseudonym") or username,
                        "username": username
                    }
    except Exception as e:
        print(f"Gamma API error: {e}")
    
    # Another method - via search
    try:
        search_url = f"https://data-api.polymarket.com/profiles?username={username}"
        async with session.get(search_url) as response:
            if response.status == 200:
                data = await response.json()
                if isinstance(data, list) and len(data) > 0:
                    profile = data[0]
                    wallet = profile.get("proxyWallet") or profile.get("address")
                    if wallet:
                        return {
                            "wallet": wallet,
                            "name": profile.get("name") or profile.get("pseudonym") or username,
                            "username": username
                        }
                elif isinstance(data, dict):
                    wallet = data.get("proxyWallet") or data.get("address")
                    if wallet:
                        return {
                            "wallet": wallet,
                            "name": data.get("name") or data.get("pseudonym") or username,
                            "username": username
                        }
    except Exception as e:
        print(f"Search API error: {e}")
    
    return None


async def get_user_activity(session: aiohttp.ClientSession, wallet: str, limit: int = 10) -> list:
    """Get user activity"""
    params = {
        "user": wallet,
        "limit": limit,
        "sortBy": "TIMESTAMP",
        "sortDirection": "DESC",
        "type": "TRADE"  # Only trades
    }
    
    try:
        async with session.get(API_URL, params=params) as response:
            if response.status == 200:
                return await response.json()
            else:
                print(f"API error: {response.status}")
                return []
    except Exception as e:
        print(f"Request error: {e}")
        return []


def format_activity(activity: dict) -> str:
    """Format activity for notification"""
    timestamp = activity.get("timestamp", 0)
    dt = datetime.fromtimestamp(timestamp) if timestamp else datetime.now()
    
    side = "🟢 BUY" if activity.get("side") == "BUY" else "🔴 SELL"
    title = activity.get("title", "Unknown Market")
    outcome = activity.get("outcome", "?")
    size = activity.get("usdcSize", 0)
    price = activity.get("price", 0)
    
    # Market link
    event_slug = activity.get("eventSlug", "")
    market_url = f"https://polymarket.com/event/{event_slug}" if event_slug else ""
    
    pseudonym = activity.get("pseudonym", "Unknown")
    
    message = f"""
🎰 <b>New bet from {pseudonym}!</b>

{side} <b>{outcome}</b>
📊 Market: {title}
💰 Amount: ${size:.2f}
📈 Price: {price:.2f}
🕐 Time: {dt.strftime("%Y-%m-%d %H:%M:%S")}
"""
    
    if market_url:
        message += f"\n🔗 <a href='{market_url}'>Open market</a>"
    
    return message.strip()


async def check_new_activities(session: aiohttp.ClientSession, data: dict) -> list:
    """Check new activities for all users"""
    new_activities = []
    
    for name, info in data["users"].items():
        wallet = info if isinstance(info, str) else info.get("wallet")
        activities = await get_user_activity(session, wallet)
        
        if not activities:
            continue
        
        # Get last known timestamp for this user
        last_timestamp = data["last_activities"].get(wallet, 0)
        
        for activity in activities:
            activity_timestamp = activity.get("timestamp", 0)
            
            # If activity is new
            if activity_timestamp > last_timestamp:
                new_activities.append(activity)
        
        # Update last timestamp
        if activities:
            newest_timestamp = max(a.get("timestamp", 0) for a in activities)
            if newest_timestamp > last_timestamp:
                data["last_activities"][wallet] = newest_timestamp
    
    return new_activities


# === Parser test ===
async def test_parser():
    """Test function to verify parser"""
    print("🔍 Testing Polymarket parser...\n")
    
    # Test getting wallet by username
    test_username = "GCRClassic"
    
    async with aiohttp.ClientSession() as session:
        # Test getting profile
        print(f"📋 Getting profile @{test_username}...")
        profile = await get_wallet_from_username(session, test_username)
        
        if profile:
            print(f"✅ Found: {profile['name']}")
            print(f"   Wallet: {profile['wallet']}\n")
            
            # Test getting activity
            activities = await get_user_activity(session, profile['wallet'], limit=3)
            
            if activities:
                print(f"📊 Last {len(activities)} bets:\n")
                for activity in activities:
                    print(format_activity(activity))
                    print("-" * 50)
            else:
                print("❌ No bets found")
        else:
            print("❌ Profile not found via API")
            print("\n⚠️ Try specifying wallet address directly")


if __name__ == "__main__":
    asyncio.run(test_parser())
