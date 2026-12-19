from urllib.error import HTTPError, URLError

from fastapi import FastAPI, HTTPException, Query

from Get.WeatherAPI import get_weather


app = FastAPI(title="Weather API")


@app.get("/weather")
def read_weather(city: str = Query("London", min_length=1)):
    try:
        return get_weather(city)
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))
    except HTTPError as error:
        # WeatherAPI answers 400 when it can't find the location.
        if error.code == 400:
            raise HTTPException(status_code=404, detail=f"City not found: {city}")
        raise HTTPException(status_code=502, detail="Weather service returned an error.")
    except (URLError, TimeoutError):
        raise HTTPException(status_code=502, detail="Could not reach the weather service.")
