import logging
from database import Database
from exchange import ExchangeManager

logger = logging.getLogger(__name__)

class CopyTradingEngine:
    def __init__(self, database, exchange_manager):
        self.db = database
        self.exchange_manager = exchange_manager
    
    def execute_leader_trade(self, leader_telegram_id, pair, side, order_type, amount=None, price=None):
        logger.info(f"Leader trade initiated: {side} {amount} {pair} @ {price if price else 'market'}")
        
        results = {
            'leader_id': leader_telegram_id,
            'pair': pair,
            'side': side,
            'order_type': order_type,
            'amount': amount,
            'price': price,
            'followers': []
        }
        
        followers = self.db.get_all_active_followers()
        logger.info(f"Found {len(followers)} active followers")
        
        for follower in followers:
            try:
                result = self._copy_trade_for_follower(
                    follower,
                    leader_telegram_id,
                    pair,
                    side,
                    order_type,
                    amount,
                    price
                )
                results['followers'].append(result)
            except Exception as e:
                logger.error(f"Failed to copy trade for follower {follower.telegram_id}: {str(e)}")
                error_result = {
                    'telegram_id': follower.telegram_id,
                    'username': follower.username,
                    'success': False,
                    'error': str(e)
                }
                results['followers'].append(error_result)
                
                self.db.log_trade(
                    leader_telegram_id=str(leader_telegram_id),
                    follower_telegram_id=str(follower.telegram_id),
                    pair=pair,
                    side=side,
                    order_type=order_type,
                    amount=0,
                    allocation_used=follower.allocation_percentage,
                    status='failed',
                    error_message=str(e)
                )
        
        return results
    
    def _copy_trade_for_follower(self, follower, leader_telegram_id, pair, side, order_type, leader_amount, price):
        creds = self.db.get_credentials(follower.telegram_id)
        if not creds:
            raise Exception("No exchange credentials found")
        
        exchange = self.exchange_manager.get_user_exchange(
            creds.encrypted_api_key,
            creds.encrypted_api_secret,
            creds.exchange_name
        )
        
        follower_amount = self.exchange_manager.calculate_trade_amount(
            exchange,
            pair,
            follower.allocation_percentage,
            trade_amount=leader_amount
        )
        
        if follower_amount <= 0:
            raise Exception(f"Calculated amount is too small: {follower_amount}")
        
        order = self.exchange_manager.execute_trade(
            exchange,
            pair,
            side,
            order_type,
            follower_amount,
            price
        )
        
        self.db.log_trade(
            leader_telegram_id=str(leader_telegram_id),
            follower_telegram_id=str(follower.telegram_id),
            exchange=creds.exchange_name,
            pair=pair,
            side=side,
            order_type=order_type,
            amount=follower_amount,
            price=price or order.get('price', 0),
            allocation_used=follower.allocation_percentage,
            exchange_order_id=str(order.get('id', '')),
            status='success'
        )
        
        logger.info(f"Trade copied for {follower.telegram_id}: {side} {follower_amount} {pair}")
        
        return {
            'telegram_id': follower.telegram_id,
            'username': follower.username,
            'success': True,
            'amount': follower_amount,
            'order_id': order.get('id', ''),
            'allocation': follower.allocation_percentage
        }
    
    def execute_leader_trade_usd(self, leader_telegram_id, pair, side, usd_value):
        logger.info(f"Leader USD trade initiated: {side} ${usd_value} worth of {pair}")
        
        results = {
            'leader_id': leader_telegram_id,
            'pair': pair,
            'side': side,
            'usd_value': usd_value,
            'followers': []
        }
        
        followers = self.db.get_all_active_followers()
        logger.info(f"Found {len(followers)} active followers")
        
        for follower in followers:
            try:
                result = self._copy_trade_for_follower_usd(
                    follower,
                    leader_telegram_id,
                    pair,
                    side,
                    usd_value
                )
                results['followers'].append(result)
            except Exception as e:
                logger.error(f"Failed to copy trade for follower {follower.telegram_id}: {str(e)}")
                error_result = {
                    'telegram_id': follower.telegram_id,
                    'username': follower.username,
                    'success': False,
                    'error': str(e)
                }
                results['followers'].append(error_result)
                
                self.db.log_trade(
                    leader_telegram_id=str(leader_telegram_id),
                    follower_telegram_id=str(follower.telegram_id),
                    pair=pair,
                    side=side,
                    order_type='market',
                    amount=0,
                    allocation_used=follower.allocation_percentage,
                    status='failed',
                    error_message=str(e)
                )
        
        return results
    
    def _copy_trade_for_follower_usd(self, follower, leader_telegram_id, pair, side, usd_value):
        creds = self.db.get_credentials(follower.telegram_id)
        if not creds:
            raise Exception("No exchange credentials found")
        
        exchange = self.exchange_manager.get_user_exchange(
            creds.encrypted_api_key,
            creds.encrypted_api_secret,
            creds.exchange_name
        )
        
        ticker = self.exchange_manager.get_ticker(exchange, pair)
        current_price = ticker['last']
        
        follower_usd_value = usd_value * (follower.allocation_percentage / 100)
        
        follower_amount = follower_usd_value / current_price
        
        if follower_amount <= 0:
            raise Exception(f"Calculated amount is too small: {follower_amount}")
        
        order = self.exchange_manager.execute_trade(
            exchange,
            pair,
            side,
            'market',
            follower_amount,
            None
        )
        
        self.db.log_trade(
            leader_telegram_id=str(leader_telegram_id),
            follower_telegram_id=str(follower.telegram_id),
            exchange=creds.exchange_name,
            pair=pair,
            side=side,
            order_type='market',
            amount=follower_amount,
            price=current_price,
            allocation_used=follower.allocation_percentage,
            exchange_order_id=str(order.get('id', '')),
            status='success'
        )
        
        logger.info(f"Trade copied for {follower.telegram_id}: {side} {follower_amount} {pair} (${follower_usd_value:.2f})")
        
        return {
            'telegram_id': follower.telegram_id,
            'username': follower.username,
            'success': True,
            'amount': follower_amount,
            'usd_value': follower_usd_value,
            'order_id': order.get('id', ''),
            'allocation': follower.allocation_percentage
        }
