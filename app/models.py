from datetime import datetime, timezone
from .extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

def utcnow():
    """返回不带时区信息的 UTC 时间，与 MySQL DATETIME 字段保持一致。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(db.Model):
    __tablename__='users'; id=db.Column(db.Integer,primary_key=True); username=db.Column(db.String(80),unique=True,nullable=False); password_hash=db.Column(db.String(255),nullable=False); created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    def set_password(self,p): self.password_hash=generate_password_hash(p)
    def check_password(self,p): return check_password_hash(self.password_hash,p)
class Category(db.Model):
    __tablename__='categories'; __table_args__=(db.UniqueConstraint('user_id','type','name',name='uq_category_user_type_name'),)
    id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey('users.id',ondelete='CASCADE'),nullable=False); name=db.Column(db.String(80),nullable=False); type=db.Column(db.Enum('income','expense'),nullable=False); is_default=db.Column(db.Boolean,default=False,nullable=False); created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
class Transaction(db.Model):
    __tablename__='transactions'
    __table_args__=(
        db.CheckConstraint('amount >= 0',name='chk_tx_amount'),
        db.Index('ix_user_date','user_id','txn_date'),
        db.Index('ix_user_type_date','user_id','type','txn_date'),
        db.Index('ix_user_cat','user_id','category_id'),
    )
    id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey('users.id',ondelete='CASCADE'),nullable=False); category_id=db.Column(db.Integer,db.ForeignKey('categories.id'),nullable=False); type=db.Column(db.Enum('income','expense'),nullable=False); amount=db.Column(db.Numeric(10,2),nullable=False); txn_date=db.Column(db.Date,nullable=False); note=db.Column(db.String(255),default='',nullable=False); created_at=db.Column(db.DateTime,default=utcnow,nullable=False); updated_at=db.Column(db.DateTime,default=utcnow,onupdate=utcnow,nullable=False)
class Budget(db.Model):
    __tablename__='budgets'; __table_args__=(db.UniqueConstraint('user_id','year_month',name='uq_budget_user_month'),db.CheckConstraint('amount >= 0',name='chk_budget_amount'))
    id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey('users.id',ondelete='CASCADE'),nullable=False); year_month=db.Column(db.String(7),nullable=False); amount=db.Column(db.Numeric(10,2),nullable=False); created_at=db.Column(db.DateTime,default=utcnow,nullable=False); updated_at=db.Column(db.DateTime,default=utcnow,onupdate=utcnow,nullable=False)
