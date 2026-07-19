from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# URL kết nối map đúng với file docker-compose.yml (container tên là 'db')
SQLALCHEMY_DATABASE_URL = "postgresql://traffic_user:secretpassword@db:5432/traffic_system_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency cung cấp session cho các API sau này
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()