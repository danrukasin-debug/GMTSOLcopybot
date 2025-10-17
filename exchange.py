import os
import ccxt
from encryption import EncryptionManager

class ExchangeManager:
    def __init__(self, encryption_manager=None):
        self.encryption_manager = encryption_manager or EncryptionManager()
        self.dry_run = os.environ.get('DRY_RUN', 'false').lower() == 'true'
    
    def create_exchange(self, exchange_name, api_key, api_secret):
        exchange_class = getattr(ccxt, exchange_name)
        
        config = {
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,
        }
        
        if self.dry_run:
            config['sandbox'] = True
        
        exchange = exchange_class(config)
        
        return exchange
    
    def get_user_exchange(self, encrypted_api_key, encrypted_api_secret, exchange_name='binance'):
        api_key = self.encryption_manager.decrypt(encrypted_api_key)
        api_secret = self.encryption_manager.decrypt(encrypted_api_secret)
        
        return self.create_exchange(exchange_name, api_key, api_secret)
    
    def test_credentials(self, api_key, api_secret, exchange_name='binance'):
        try:
            exchange = self.create_exchange(exchange_name, api_key, api_secret)
            balance = exchange.fetch_balance()
            return True, balance
        except Exception as e:
            return False, str(e)
    
    def execute_trade(self, exchange, pair, side, order_type, amount, price=None):
        try:
            if self.dry_run:
                return {
                    'id': f'dry_run_{side}_{pair}',
                    'status': 'dry_run',
                    'symbol': pair,
                    'type': order_type,
                    'side': side,
                    'amount': amount,
                    'price': price or 0,
                    'info': 'Dry run mode - no real trade executed'
                }
            
            if order_type.lower() == 'market':
                if side.lower() == 'buy':
                    order = exchange.create_market_buy_order(pair, amount)
                else:
                    order = exchange.create_market_sell_order(pair, amount)
            elif order_type.lower() == 'limit':
                if not price:
                    raise ValueError("Price required for limit orders")
                if side.lower() == 'buy':
                    order = exchange.create_limit_buy_order(pair, amount, price)
                else:
                    order = exchange.create_limit_sell_order(pair, amount, price)
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            return order
        except Exception as e:
            raise Exception(f"Trade execution failed: {str(e)}")
    
    def get_balance(self, exchange, currency='USDT'):
        try:
            balance = exchange.fetch_balance()
            return balance.get(currency, {}).get('free', 0)
        except Exception as e:
            raise Exception(f"Failed to fetch balance: {str(e)}")
    
    def get_ticker(self, exchange, pair):
        try:
            ticker = exchange.fetch_ticker(pair)
            return ticker
        except Exception as e:
            raise Exception(f"Failed to fetch ticker: {str(e)}")
    
    def calculate_trade_amount(self, exchange, pair, allocation_percentage, trade_value=None, trade_amount=None):
        try:
            base_currency = pair.split('/')[1]
            balance = self.get_balance(exchange, base_currency)
            
            usable_balance = balance * (allocation_percentage / 100)
            
            if trade_amount:
                return min(trade_amount * (allocation_percentage / 100), trade_amount)
            elif trade_value:
                ticker = self.get_ticker(exchange, pair)
                price = ticker['last']
                amount = (usable_balance / price) if usable_balance > 0 else 0
                return amount
            else:
                raise ValueError("Either trade_value or trade_amount must be provided")
        
        except Exception as e:
            raise Exception(f"Failed to calculate trade amount: {str(e)}")
