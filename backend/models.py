from sqlalchemy import String, Integer, Numeric, Date, ForeignKey, BigInteger, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
class DimDate(Base):
    __tablename__='dim_date'
    date_key: Mapped[int]=mapped_column(Integer,primary_key=True); full_date: Mapped[object]=mapped_column(Date,unique=True,nullable=False)
    day: Mapped[int]=mapped_column(Integer); month: Mapped[int]=mapped_column(Integer); month_name: Mapped[str]=mapped_column(String(15)); quarter: Mapped[int]=mapped_column(Integer); year: Mapped[int]=mapped_column(Integer)
class DimProduct(Base):
    __tablename__='dim_product'
    product_key: Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); product_id: Mapped[str]=mapped_column(String(40),unique=True); product_name: Mapped[str]=mapped_column(String(160)); category: Mapped[str]=mapped_column(String(100)); unit_price: Mapped[float]=mapped_column(Numeric(12,2))
class DimCustomer(Base):
    __tablename__='dim_customer'
    customer_key: Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); customer_id: Mapped[str]=mapped_column(String(40),unique=True)
class DimStore(Base):
    __tablename__='dim_store'
    store_key: Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); store_id: Mapped[str]=mapped_column(String(40),unique=True); store_name: Mapped[str]=mapped_column(String(160))
class FactSales(Base):
    __tablename__='fact_sales'; __table_args__=(UniqueConstraint('invoice_id','product_key',name='uq_invoice_product'),)
    sales_key: Mapped[int]=mapped_column(BigInteger().with_variant(Integer,'sqlite'),primary_key=True,autoincrement=True)
    invoice_id: Mapped[str]=mapped_column(String(60),nullable=False); date_key: Mapped[int]=mapped_column(ForeignKey('dim_date.date_key'))
    product_key: Mapped[int]=mapped_column(ForeignKey('dim_product.product_key')); customer_key: Mapped[int]=mapped_column(ForeignKey('dim_customer.customer_key')); store_key: Mapped[int]=mapped_column(ForeignKey('dim_store.store_key'))
    quantity: Mapped[int]=mapped_column(Integer); unit_price: Mapped[float]=mapped_column(Numeric(12,2)); revenue: Mapped[float]=mapped_column(Numeric(14,2))
