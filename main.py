#!/usr/bin/env python3
"""
GMT.Ai - Solana Telegram Copy Trading Bot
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
    required_vars = ['TELEGRAM_BOT_TOKEN', 'DATABASE_URL', 'ENCRYPTION_KEY']
    missing = [var for var in required_vars if not os.environ.get(var)]
    
    if missing:
        logger.error(f"Missing required environment variables: {', '.join(missing)}")
        logger.info("Please set the following environment variables:")
        for var in missing:
            if var == 'ENCRYPTION_KEY':
                logger.info(f"  {var}: Run 'python encryption.py' to generate a key")
            else:
                logger.info(f"  {var}: Set this in Replit Secrets")
        return False
    
    optional_vars = ['ADMIN_TELEGRAM_ID', 'DRY_RUN', 'NETWORK']
    for var in optional_vars:
        if not os.environ.get(var):
            logger.warning(f"Optional variable {var} not set (default will be used)")
    
    return True

def main():
    logger.info("=" * 60)
    logger.info("GMT.Ai - Solana Copy Trading Bot")
    logger.info("=" * 60)
    
    if not check_environment():
        logger.error("Environment check failed. Please set required variables.")
        sys.exit(1)
    
    logger.info("Environment check passed ✅")
    
    network = os.environ.get('NETWORK', 'devnet').upper()
    logger.info(f"Network: {network}")
    
    dry_run = os.environ.get('DRY_RUN', 'false').lower() == 'true'
    if dry_run:
        logger.warning("🧪 DRY RUN MODE ENABLED - No real trades will be executed")
    
    logger.info("Starting Solana bot...")
    
    from bot import run_bot
    asyncio.run(run_bot())

if __name__ == '__main__':
    main()
