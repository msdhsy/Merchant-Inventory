from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core import Base


class Business(Base):

    __tablename__ = "business"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    address = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=False, index=True)
    email = Column(String(100), nullable=False, index=True)
    status = Column(String(20), default="正常")
    create_time = Column(DateTime, server_default=func.now(), index=True)
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())

    inventories = relationship("Inventory", back_populates="business", cascade="all, delete-orphan")



