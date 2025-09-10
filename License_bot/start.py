#!/usr/bin/env python3
"""
Discord License Bot Starter Script
This script checks for required dependencies and starts the bot.
"""

import sys
import subprocess
import os

def check_requirements():
    """Check if all required packages are installed"""
    required_packages = ['discord', 'aiofiles', 'dotenv']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n💡 Install them with:")
        print("   pip install -r requirements.txt")
        print("   or")
        print("   pip install discord.py aiofiles python-dotenv")
        return False
    
    return True

def check_env_file():
    """Check if .env file exists and has required variables"""
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("💡 Copy .env.example to .env and fill in your Discord bot token:")
        print("   cp .env.example .env")
        print("   # Then edit .env with your token")
        return False
    
    # Check if token is set
    from dotenv import load_dotenv
    load_dotenv()
    
    token = os.getenv('DISCORD_TOKEN')
    if not token or token == 'your_discord_bot_token_here':
        print("❌ DISCORD_TOKEN not set in .env file!")
        print("💡 Edit .env file and add your Discord bot token")
        return False
    
    return True

def main():
    """Main function to check requirements and start the bot"""
    print("🔐 Discord License Bot Starter")
    print("=" * 40)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        print(f"   Your version: {sys.version}")
        return 1
    
    print("✅ Python version OK")
    
    # Check requirements
    if not check_requirements():
        return 1
    
    print("✅ All packages installed")
    
    # Check .env file
    if not check_env_file():
        return 1
    
    print("✅ Configuration OK")
    print("\n🚀 Starting Discord License Bot...")
    print("=" * 40)
    
    # Start the bot
    try:
        import bot
    except KeyboardInterrupt:
        print("\n\n👋 Bot stopped by user")
        return 0
    except Exception as e:
        print(f"\n❌ Error starting bot: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())