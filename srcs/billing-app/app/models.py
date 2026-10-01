import os

from sqlalchemy import Column, Integer, Numeric, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

engine = create_engine(
    f"postgresql://{os.environ['BILLING_DB_USER']}:{os.environ['BILLING_DB_PASSWORD']}"
    f"@localhost:5432/{os.environ['BILLING_DB_NAME']}"
)
Session = sessionmaker(bind=engine)
Base = declarative_base()


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    number_of_items = Column(Integer, nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)


def init_db():
    Base.metadata.create_all(engine)
