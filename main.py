from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker

from models import Base, BetsConditions
from dotenv import load_dotenv
import os

load_dotenv()
url = URL.create('postgresql+psycopg2', username='postgres', password=os.environ.get('db_pass'), host='localhost', database='items')
engine = create_engine(url)
session = sessionmaker(engine)


def main():
    # Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)



if __name__ == '__main__':
    # main()
    # print(BetsConditions.autosell.type.__name__)
    print(bool(None))



