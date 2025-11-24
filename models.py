from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class City(Base):
    __tablename__ = "city"
    city_id = Column(String, primary_key=True)
    name = Column(String)
    long = Column(Float)
    lat = Column(Float)
    country = Column(String)

    weather = relationship("Weather", back_populates="city", cascade="all, delete")
    weather_info = relationship("WeatherInfo", back_populates="city", cascade="all, delete")
    wind_info = relationship("WindInfo", back_populates="city", cascade="all, delete")


class Weather(Base):
    __tablename__ = "weather"
    weather_id = Column(String, primary_key=True)
    city_id = Column(String, ForeignKey("city.city_id"))
    main = Column(String)
    description = Column(String)

    city = relationship("City", back_populates="weather")


class WeatherInfo(Base):
    __tablename__ = "weather_info"
    id = Column(Integer, primary_key=True, autoincrement=True)
    city_id = Column(String, ForeignKey("city.city_id"))
    temp = Column(Float)
    feels_like = Column(Float)
    temp_min = Column(Float)
    temp_max = Column(Float)
    humidity = Column(Integer)

    city = relationship("City", back_populates="weather_info")


class WindInfo(Base):
    __tablename__ = "wind_info"
    id = Column(Integer, primary_key=True, autoincrement=True)
    city_id = Column(String, ForeignKey("city.city_id"))
    speed = Column(Float)
    gust = Column(Float)

    city = relationship("City", back_populates="wind_info")
