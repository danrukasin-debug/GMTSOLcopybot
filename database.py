import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text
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

class ExchangeCredentials(Base):
    __tablename__ = 'exchange_credentials'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, nullable=False)
    exchange_name = Column(String, default='binance')
    encrypted_api_key = Column(Text, nullable=False)
    encrypted_api_secret = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TradeLog(Base):
    __tablename__ = 'trade_logs'
    
    id = Column(Integer, primary_key=True)
    leader_telegram_id = Column(String)
    follower_telegram_id = Column(String)
    exchange = Column(String, default='binance')
    pair = Column(String, nullable=False)
    side = Column(String, nullable=False)
    order_type = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    price = Column(Float)
    allocation_used = Column(Float)
    exchange_order_id = Column(String)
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
            user.updated_at = datetime.utcnow()
            self.session.commit()
        return user
    
    def get_credentials(self, telegram_id):
        return self.session.query(ExchangeCredentials).filter_by(telegram_id=str(telegram_id)).first()
    
    def save_credentials(self, telegram_id, exchange_name, encrypted_api_key, encrypted_api_secret):
        creds = self.get_credentials(telegram_id)
        if creds:
            creds.encrypted_api_key = encrypted_api_key
            creds.encrypted_api_secret = encrypted_api_secret
            creds.updated_at = datetime.utcnow()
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
    
    def close(self):
        self.session.close()
