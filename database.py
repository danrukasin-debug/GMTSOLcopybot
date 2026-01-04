import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, unique=True, nullable=False)
    username = Column(String)
    allocation_percentage = Column(Float, default=0.0)
    is_subscribed = Column(Boolean, default=False)
    is_paused = Column(Boolean, default=False)
    has_agreed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class WalletCredentials(Base):
    __tablename__ = 'wallet_credentials'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False, unique=True)
    wallet_pubkey = Column(String, nullable=False)
    encrypted_private_key = Column(Text, nullable=False)
    network = Column(String, default='devnet')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ExchangeCredentials(Base):
    __tablename__ = 'exchange_credentials'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    exchange_name = Column(String, default='binance')
    encrypted_api_key = Column(Text, nullable=False)
    encrypted_api_secret = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class LeaderWallet(Base):
    __tablename__ = 'leader_wallets'
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    wallet_address = Column(String, nullable=False, unique=True)
    description = Column(String)
    is_active = Column(Boolean, default=True)
    total_followers = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class FollowerLeader(Base):
    __tablename__ = 'follower_leaders'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    leader_id = Column(Integer, nullable=False)
    copy_percent = Column(Float, default=100.0)
    is_active = Column(Boolean, default=True)
    tag = Column(String, default="")
    copy_sells = Column(Boolean, default=True)
    buy_gas = Column(Float, default=0.0015)
    sell_gas = Column(Float, default=0.0015)
    slippage = Column(Float, default=15.0)
    auto_sell = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class StrategyConfig(Base):
    __tablename__ = 'strategy_config'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False, unique=True)
    limit_orders_enabled = Column(Boolean, default=False)
    dca_enabled = Column(Boolean, default=False)
    sniper_enabled = Column(Boolean, default=False)
    copy_trading_enabled = Column(Boolean, default=True)
    default_slippage_bps = Column(Integer, default=50)
    settings = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DCAJob(Base):
    __tablename__ = 'dca_jobs'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    job_name = Column(String, nullable=False)
    input_token = Column(String, nullable=False)
    output_token = Column(String, nullable=False)
    amount_per_cycle = Column(Float, nullable=False)
    interval_hours = Column(Integer, nullable=False)
    total_cycles = Column(Integer)
    cycles_completed = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    next_run = Column(DateTime, nullable=False)
    last_run = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

class SniperRule(Base):
    __tablename__ = 'sniper_rules'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    rule_name = Column(String, nullable=False)
    token_filter = Column(JSON)
    auto_buy_amount = Column(Float, nullable=False)
    max_slippage_bps = Column(Integer, default=100)
    is_active = Column(Boolean, default=True)
    triggers_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class LimitOrder(Base):
    __tablename__ = 'limit_orders'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    order_id = Column(String, unique=True)
    input_token = Column(String, nullable=False)
    output_token = Column(String, nullable=False)
    input_amount = Column(Float, nullable=False)
    expected_output = Column(Float, nullable=False)
    status = Column(String, default='active')
    created_at = Column(DateTime, default=datetime.utcnow)
    filled_at = Column(DateTime)

class CopyTrade(Base):
    __tablename__ = 'copy_trades'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    wallet_address = Column(String, nullable=False)
    tag = Column(String, default="Trader")
    buy_pct = Column(Float, default=10.0)
    buy_gas = Column(Float, default=0.0015)
    sell_gas = Column(Float, default=0.0015)
    slippage = Column(Float, default=15.0)
    copy_sells = Column(Boolean, default=True)
    auto_sell = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TradeLog(Base):
    __tablename__ = 'trade_logs'
    
    id = Column(Integer, primary_key=True)
    leader_telegram_id = Column(String)
    follower_telegram_id = Column(String)
    trade_type = Column(String, default='copy_trade')
    dex = Column(String, default='jupiter')
    input_token = Column(String, nullable=False)
    output_token = Column(String, nullable=False)
    input_amount = Column(Float, nullable=False)
    output_amount = Column(Float)
    allocation_used = Column(Float)
    tx_signature = Column(String)
    explorer_url = Column(String)
    status = Column(String, default='pending')
    error_message = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)

class Database:
    def __init__(self, database_url=None):
        if database_url is None:
            database_url = os.environ.get('DATABASE_URL')
        
        if not database_url:
            raise ValueError("DATABASE_URL environment variable not set")
        
        self.engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_recycle=300,
        )
        
        Base.metadata.create_all(self.engine)
        
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
    
    def get_user(self, telegram_id):
        return self.session.query(User).filter_by(telegram_id=str(telegram_id)).first()
    
    def create_user(self, telegram_id, username=None):
        user = User(telegram_id=str(telegram_id), username=username)
        self.session.add(user)
        self.session.commit()
        return user
    
    def update_user(self, telegram_id, **kwargs):
        user = self.get_user(telegram_id)
        if user:
            for key, value in kwargs.items():
                setattr(user, key, value)
            self.session.commit()
        return user
    
    def get_wallet(self, telegram_id):
        return self.session.query(WalletCredentials).filter_by(telegram_id=str(telegram_id)).first()
    
    def save_wallet(self, telegram_id, wallet_pubkey, encrypted_private_key, network='devnet'):
        wallet = self.get_wallet(telegram_id)
        if wallet:
            wallet.wallet_pubkey = wallet_pubkey
            wallet.encrypted_private_key = encrypted_private_key
            wallet.network = network
        else:
            wallet = WalletCredentials(
                telegram_id=str(telegram_id),
                wallet_pubkey=wallet_pubkey,
                encrypted_private_key=encrypted_private_key,
                network=network
            )
            self.session.add(wallet)
        self.session.commit()
        return wallet
    
    def delete_wallet(self, telegram_id):
        wallet = self.get_wallet(telegram_id)
        if wallet:
            self.session.delete(wallet)
            self.session.commit()
            return True
        return False
    
    def get_credentials(self, telegram_id):
        return self.session.query(ExchangeCredentials).filter_by(telegram_id=str(telegram_id)).first()
    
    def save_credentials(self, telegram_id, exchange_name, encrypted_api_key, encrypted_api_secret):
        creds = self.get_credentials(telegram_id)
        if creds:
            creds.encrypted_api_key = encrypted_api_key
            creds.encrypted_api_secret = encrypted_api_secret
        else:
            creds = ExchangeCredentials(
                telegram_id=str(telegram_id),
                exchange_name=exchange_name,
                encrypted_api_key=encrypted_api_key,
                encrypted_api_secret=encrypted_api_secret
            )
            self.session.add(creds)
        self.session.commit()
        return creds
    
    def get_strategy_config(self, telegram_id):
        config = self.session.query(StrategyConfig).filter_by(telegram_id=str(telegram_id)).first()
        if not config:
            config = StrategyConfig(telegram_id=str(telegram_id))
            self.session.add(config)
            self.session.commit()
        return config
    
    def update_strategy_config(self, telegram_id, **kwargs):
        config = self.get_strategy_config(telegram_id)
        for key, value in kwargs.items():
            setattr(config, key, value)
        self.session.commit()
        return config
    
    def create_dca_job(self, **kwargs):
        job = DCAJob(**kwargs)
        self.session.add(job)
        self.session.commit()
        return job
    
    def get_active_dca_jobs(self, telegram_id=None):
        query = self.session.query(DCAJob).filter_by(is_active=True)
        if telegram_id:
            query = query.filter_by(telegram_id=str(telegram_id))
        return query.all()
    
    def create_sniper_rule(self, **kwargs):
        rule = SniperRule(**kwargs)
        self.session.add(rule)
        self.session.commit()
        return rule
    
    def get_active_sniper_rules(self, telegram_id=None):
        query = self.session.query(SniperRule).filter_by(is_active=True)
        if telegram_id:
            query = query.filter_by(telegram_id=str(telegram_id))
        return query.all()
    
    def create_limit_order(self, **kwargs):
        order = LimitOrder(**kwargs)
        self.session.add(order)
        self.session.commit()
        return order
    
    def get_active_limit_orders(self, telegram_id=None):
        query = self.session.query(LimitOrder).filter_by(status='active')
        if telegram_id:
            query = query.filter_by(telegram_id=str(telegram_id))
        return query.all()
    
    def log_trade(self, **kwargs):
        trade_log = TradeLog(**kwargs)
        self.session.add(trade_log)
        self.session.commit()
        return trade_log
    
    def get_all_active_followers(self):
        return self.session.query(User).filter_by(
            is_subscribed=True,
            is_paused=False,
            has_agreed=True
        ).all()
    
    def get_trade_logs(self, telegram_id=None, limit=10):
        query = self.session.query(TradeLog)
        if telegram_id:
            query = query.filter_by(follower_telegram_id=str(telegram_id))
        return query.order_by(TradeLog.timestamp.desc()).limit(limit).all()
    
    def create_leader(self, name: str, wallet_address: str, description: str = ""):
        leader = LeaderWallet(
            name=name,
            wallet_address=wallet_address,
            description=description
        )
        self.session.add(leader)
        self.session.commit()
        return leader
    
    def get_all_leaders(self, active_only=True):
        query = self.session.query(LeaderWallet)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.all()
    
    def get_leader_by_address(self, wallet_address: str):
        return self.session.query(LeaderWallet).filter_by(wallet_address=wallet_address).first()
    
    def get_leader_by_id(self, leader_id: int):
        return self.session.query(LeaderWallet).filter_by(id=leader_id).first()
    
    def follow_leader(self, telegram_id: str, leader_id: int, copy_percent: float = 100.0):
        existing = self.session.query(FollowerLeader).filter_by(
            telegram_id=str(telegram_id),
            leader_id=leader_id
        ).first()
        
        if existing:
            existing.is_active = True
            existing.copy_percent = copy_percent
        else:
            follow = FollowerLeader(
                telegram_id=str(telegram_id),
                leader_id=leader_id,
                copy_percent=copy_percent
            )
            self.session.add(follow)
        
        self.session.commit()
        return True
    
    def add_follower(self, telegram_id: str, leader_id: int, copy_percentage: float = 10.0,
                     tag: str = "", copy_sells: bool = True, buy_gas: float = 0.0015,
                     sell_gas: float = 0.0015, slippage: float = 15.0, auto_sell: bool = False):
        """Add or update follower with full configuration"""
        existing = self.session.query(FollowerLeader).filter_by(
            telegram_id=str(telegram_id),
            leader_id=leader_id
        ).first()
        
        if existing:
            existing.is_active = True
            existing.copy_percent = copy_percentage
            existing.tag = tag
            existing.copy_sells = copy_sells
            existing.buy_gas = buy_gas
            existing.sell_gas = sell_gas
            existing.slippage = slippage
            existing.auto_sell = auto_sell
        else:
            follow = FollowerLeader(
                telegram_id=str(telegram_id),
                leader_id=leader_id,
                copy_percent=copy_percentage,
                tag=tag,
                copy_sells=copy_sells,
                buy_gas=buy_gas,
                sell_gas=sell_gas,
                slippage=slippage,
                auto_sell=auto_sell
            )
            self.session.add(follow)
        
        self.session.commit()
        return True
    
    def unfollow_leader(self, telegram_id: str, leader_id: int):
        follow = self.session.query(FollowerLeader).filter_by(
            telegram_id=str(telegram_id),
            leader_id=leader_id
        ).first()
        
        if follow:
            follow.is_active = False
            self.session.commit()
            return True
        return False
    
    def get_user_following(self, telegram_id: str):
        return self.session.query(FollowerLeader).filter_by(
            telegram_id=str(telegram_id),
            is_active=True
        ).all()
    
    def get_leader_followers(self, leader_id: int):
        return self.session.query(FollowerLeader).filter_by(
            leader_id=leader_id,
            is_active=True
        ).all()
    
    def get_copy_trades(self, telegram_id: str):
        """Get all copy trades for a user"""
        return self.session.query(CopyTrade).filter_by(
            telegram_id=str(telegram_id)
        ).all()
    
    def get_active_copy_trades(self, telegram_id: str):
        """Get active copy trades for a user"""
        return self.session.query(CopyTrade).filter_by(
            telegram_id=str(telegram_id),
            is_active=True
        ).all()
    
    def add_copy_trade(self, telegram_id: str, wallet_address: str, tag: str = "Trader",
                       buy_pct: float = 10.0, buy_gas: float = 0.0015, sell_gas: float = 0.0015,
                       slippage: float = 15.0, copy_sells: bool = True, auto_sell: bool = False):
        """Add a new copy trade"""
        copy_trade = CopyTrade(
            telegram_id=str(telegram_id),
            wallet_address=wallet_address,
            tag=tag,
            buy_pct=buy_pct,
            buy_gas=buy_gas,
            sell_gas=sell_gas,
            slippage=slippage,
            copy_sells=copy_sells,
            auto_sell=auto_sell,
            is_active=True
        )
        self.session.add(copy_trade)
        self.session.commit()
        return copy_trade
    
    def update_copy_trade(self, copy_trade_id: int, **kwargs):
        """Update a copy trade"""
        copy_trade = self.session.query(CopyTrade).filter_by(id=copy_trade_id).first()
        if copy_trade:
            for key, value in kwargs.items():
                if hasattr(copy_trade, key):
                    setattr(copy_trade, key, value)
            self.session.commit()
        return copy_trade
    
    def delete_copy_trade(self, copy_trade_id: int):
        """Delete a copy trade"""
        copy_trade = self.session.query(CopyTrade).filter_by(id=copy_trade_id).first()
        if copy_trade:
            self.session.delete(copy_trade)
            self.session.commit()
            return True
        return False
    
    def pause_all_copy_trades(self, telegram_id: str):
        """Pause all copy trades for a user"""
        self.session.query(CopyTrade).filter_by(
            telegram_id=str(telegram_id)
        ).update({'is_active': False})
        self.session.commit()
    
    def resume_all_copy_trades(self, telegram_id: str):
        """Resume all copy trades for a user"""
        self.session.query(CopyTrade).filter_by(
            telegram_id=str(telegram_id)
        ).update({'is_active': True})
        self.session.commit()
    
    def close(self):
        self.session.close()
