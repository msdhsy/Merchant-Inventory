
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from app.core import Base


class User(Base):

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="用户名")
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False, comment="bcrypt哈希密码")
    is_active: Mapped[bool] = mapped_column(default=True, comment="是否启用")
