from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Integer, Numeric, Boolean
import datetime
from typing import Annotated

class Base(DeclarativeBase):
    pass

intpk = Annotated[int, mapped_column(primary_key=True)]
str_x = lambda x:Annotated[String, mapped_column(String(x), nullable=True)]
numeric = Annotated[Numeric, mapped_column(Numeric(10, 4), nullable=True)]
intgr = Annotated[int, mapped_column(Integer, nullable=True)]


class TotalBets(Base):
    __tablename__ = 'total_bets'
    id: Mapped[intpk]
    name: Mapped[str_x(256)]
    color: Mapped[intgr]
    category: Mapped[str_x(15)]
    avg_price: Mapped[numeric]
    serv: Mapped[str_x(10)]
    time: Mapped[datetime.datetime] = mapped_column(nullable=True)

class MyBets(Base):
    __tablename__ = 'my_bets'
    id: Mapped[intpk]
    name: Mapped[str_x(256)]
    icon_path: Mapped[str_x(256)]
    color: Mapped[intgr]
    avg_price: Mapped[numeric]
    bet: Mapped[numeric]
    buy: Mapped[numeric]
    my_bet: Mapped[bool] = mapped_column(Boolean, default=False)
    serv: Mapped[str_x(10)]
    time: Mapped[datetime.datetime] = mapped_column(nullable=True)
    time_check: Mapped[datetime.datetime] = mapped_column(nullable=True)

class BetsConditions(Base):
    __tablename__ = 'bets_conditions'
    id: Mapped[intpk]
    name: Mapped[str_x(256)]
    icon_path: Mapped[str_x(256)]
    color: Mapped[intgr]
    # category: Mapped[str_x(15)]
    avg_price: Mapped[numeric]
    sold_count: Mapped[intgr]
    max_bet_price: Mapped[numeric]
    serv: Mapped[str_x(10)]
    bet_deny: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_time: Mapped[datetime.datetime] = mapped_column(nullable=True)

class DenyBets(Base):
    __tablename__ = 'deny_bets'
    id: Mapped[intpk]
    name: Mapped[str_x(256)]
    color: Mapped[intgr]

class DenyLotNameParts(Base):
    __tablename__ = 'deny_lot_name_parts'
    id: Mapped[intpk]
    name: Mapped[str_x(256)]