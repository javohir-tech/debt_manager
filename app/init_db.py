from app.database import Base, engine
from app import models  # Modellar metadata ichiga yuklanadi.


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Jadvallar yaratildi.")
