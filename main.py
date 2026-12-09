from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker

from models import Base, TotalBets, BetsConditions, DenyBets

url = URL.create('postgresql+psycopg2', username='postgres', password='098-=-', host='localhost', database='items')
engine = create_engine(url)
session = sessionmaker(engine)


def main():
    # Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)



if __name__ == '__main__':
    main()



