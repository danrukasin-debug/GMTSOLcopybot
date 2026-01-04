#!/usr/bin/env python3
"""
GMT.Ai - Solana Telegram Tracking Bot
Main entry point for the bot
"""
import os
import sys
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def check_environment():
    required_vars = ['TELEGRAM_BOT_TOKEN', 'ENCRYPTION_KEY']
    missing = [var for var in required_vars if not os.environ.get(var)]
    
    if missing:
        logger.error(f"Missing required environment variables: {', '.join(missing)}")
        return False
    
    return True

def main():
    logger.info("=" * 60)
    logger.info("GMT.Ai - Solana Tracking Bot")
    logger.info("=" * 60)
    
    if not check_environment():
        logger.error("Environment check failed. Please set required variables.")
        sys.exit(1)
    
    logger.info("Environment check passed ✅")
    
    from bot import TradingBot
    try:
        bot = TradingBot()
        bot.run()
    except Exception as e:
        logger.error(f"Failed to run bot: {e}")

if __name__ == '__main__':
    main()
