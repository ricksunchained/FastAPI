import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

from dotenv import load_dotenv


load_dotenv()


WEATHER_URL = "https://api.weatherapi.com/v1/current.json"


def get_weather(city="London"):
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        raise RuntimeError("Set WEATHER_API_KEY in your .env file or environment.")

    query = urlencode({"key": api_key, "q": city, "aqi": "yes"})
    with urlopen(f"{WEATHER_URL}?{query}", timeout=10) as response:
        return json.load(response)