from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import os
import requests
import logging
from sqlalchemy.orm import Session
from database import get_db, engine, Base
import models

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("weather-app")

app = FastAPI(
    title="Weather Cloth Suggester Web Application",
    description="Weather app + outfit suggestion",
    version="1.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create DB Tables on Startup
@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    logger.info("DB Tables ensured.")

# HOME PAGE
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!doctype html>
    <html lang="en">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width,initial-scale=1" />
      <title>Weather Cloth Suggester</title>
      <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;500;700;800&display=swap" rel="stylesheet">
      <style>
        :root{
          --bg1:#8ce7dd;
          --bg2:#b6c9ff;
          --card:#ffffffcc;
          --accent:#0d6efd;
          --deep:#12324a;
        }
        *{box-sizing:border-box}
        body{
          font-family:'Poppins',system-ui,-apple-system,Segoe UI,Roboto,"Helvetica Neue",Arial;
          margin:0;min-height:100vh;
          background: linear-gradient(180deg,var(--bg1),var(--bg2));
          display:flex;align-items:center;justify-content:center;
          padding:48px;
        }

        .stage{
          width:100%;max-width:980px;
          position:relative;
        }

        /* main card */
        .card {
          background: var(--card);
          border-radius:28px;
          padding:48px;
          box-shadow: 0 20px 50px rgba(17,24,39,0.15);
          display:flex;
          gap:36px;
          align-items:center;
          justify-content:space-between;
        }

        .left {
          flex:1;
          min-width:300px;
        }

        .logo {
          display:flex;align-items:center;gap:14px;margin-bottom:6px;
        }
        .logo .emoji{font-size:34px}
        h1{margin:0;font-size:34px;color:var(--deep);letter-spacing:-0.5px}
        p.lead{color:#334155;margin:14px 0 22px;font-size:15px}

        /* input area */
        .search {
          display:flex;gap:12px;align-items:center;
        }
        input.city {
          flex:1;padding:14px 16px;border-radius:12px;border:2px solid rgba(13,110,253,0.18);
          outline:none;font-size:16px;background:transparent;
        }
        button.get {
          background:var(--accent);color:white;border:none;padding:12px 18px;border-radius:12px;font-weight:700;
          cursor:pointer;box-shadow:0 6px 18px rgba(13,110,253,0.18);
        }

        /* right area: output card */
        .output-wrap { width:420px; min-width:320px; }
        .output {
          background: linear-gradient(180deg,#ffffff, #f8fbff);
          border-radius: 18px;
          padding: 22px;
          box-shadow: 0 12px 30px rgba(17,24,39,0.08);
          text-align:center;
        }

        .temp {
          font-size:48px; font-weight:800;color:var(--deep);
        }
        .desc { font-size:15px;color:#486581;margin-top:6px; }
        .meta { margin-top:12px;color:#334155;font-weight:600 }
        .suggest { margin-top:16px;padding:12px;border-radius:12px;background:#eef6ff;color:var(--accent);font-weight:700; }

        .small { font-size:12px;color:#94a3b8;margin-top:10px }

        /* animated cloud / sun decorations - subtle */
        .sun {
          position:absolute;right:-40px;top:-40px;width:120px;height:120px;border-radius:999px;
          background: radial-gradient(circle at 30% 30%, #ffd54d, #ffb74d);
          filter: blur(6px);opacity:0.9;z-index:0;
        }

        /* error */
        .error { color:#ef4444;font-weight:800;margin-top:14px;display:none; }

        /* responsiveness */
        @media (max-width:920px){
          .card{flex-direction:column; padding:30px}
          .output-wrap{width:100%}
        }
      </style>
    </head>
    <body>
      <div class="stage">
        <div class="sun" aria-hidden="true"></div>
        <div class="card">
          <div class="left">
            <div class="logo"><div class="emoji">🌤️</div><h1>Weather Cloth Suggester</h1></div>
            <p class="lead">Type a city below and click <strong>Get Weather</strong> to see live data and outfit suggestions.</p>

            <div class="search" role="search">
              <input id="city" class="city" placeholder="e.g. Delhi" aria-label="City name" />
              <button id="btn" class="get">Get Weather</button>
            </div>

            <div id="error" class="error" role="alert"></div>
            <div class="small">Designed by <b>Murtaza Ahmad</b> • Data via OpenWeather API</div>
          </div>

          <div class="output-wrap">
            <div id="output" class="output" aria-live="polite">
              <div class="temp" id="temp">-- °C</div>
              <div class="desc" id="desc">No data yet</div>
              <div class="meta" id="meta">Enter a city and press Get Weather</div>
              <div class="suggest" id="suggest" style="display:none">Suggestion</div>
            </div>
          </div>
        </div>
      </div>

      <script>
        const btn = document.getElementById('btn');
        const cityInput = document.getElementById('city');
        const tempEl = document.getElementById('temp');
        const descEl = document.getElementById('desc');
        const metaEl = document.getElementById('meta');
        const suggestEl = document.getElementById('suggest');
        const errorEl = document.getElementById('error');
        const outputWrap = document.getElementById('output');

        function suggestOutfit(temp){
          if(temp === null || temp === undefined) return "No suggestion";
          if(temp < 10) return "🧥 Heavy jacket, gloves and boots";
          if(temp < 20) return "🧣 Light jacket or sweater";
          if(temp < 30) return "👕 T-shirt and jeans";
          return "☀️ Light cotton clothes - stay cool!";
        }

        async function fetchWeather(city){
          errorEl.style.display='none';
          tempEl.textContent = '...';
          descEl.textContent = 'Fetching live weather...';
          metaEl.textContent = '';
          suggestEl.style.display='none';

          try{
            const res = await fetch('/sync-weather', {
              method:'POST',
              headers:{'Content-Type':'application/json'},
              body: JSON.stringify([city])
            });

            const text = await res.text();
            let data = null;
            try{ data = JSON.parse(text); } catch(e){ data = null; }

            if(!res.ok){
              const msg = data?.detail || (text || 'Unknown error');
              throw new Error(msg);
            }

            const r = (data && data.results && data.results[0]) || null;
            if(!r){
              throw new Error('No data found for this city');
            }

            // display values
            tempEl.textContent = Math.round(r.temp) + ' °C';
            descEl.textContent = (r.description || '—').toLowerCase();
            metaEl.textContent = 'Source: ' + (data.cities && data.cities[0] ? data.cities[0] : city);
            const suggestion = suggestOutfit(r.temp);
            suggestEl.textContent = suggestion;
            suggestEl.style.display='block';

          }catch(err){
            console.error(err);
            errorEl.style.display='block';
            errorEl.textContent = '✖ Error: ' + (err.message || 'Unable to fetch data.');
            tempEl.textContent = '-- °C';
            descEl.textContent = '—';
            metaEl.textContent = '';
            suggestEl.style.display='none';
          }
        }

        btn.addEventListener('click', ()=>{
          const city = cityInput.value.trim();
          if(!city){ errorEl.style.display='block'; errorEl.textContent='✖ Enter a city name'; return; }
          fetchWeather(city);
        });

        // Allow Enter key
        cityInput.addEventListener('keypress', (e)=>{ if(e.key === 'Enter') btn.click(); });

        // If you want default example on load:
        // window.addEventListener('load', ()=>{ cityInput.value='Delhi'; fetchWeather('Delhi'); });
      </script>
    </body>
    </html>
    """
# MOCK DATA (when API key fails)
def mock_weather(city):
    return {
        "id": 9999,
        "name": city.title(),
        "coord": {"lon": 0, "lat": 0},
        "sys": {"country": "XX"},
        "weather": [{"id": 800, "main": "Clear", "description": "clear sky"}],
        "main": {"temp": 25, "feels_like": 25, "temp_min": 20, "temp_max": 28, "humidity": 55},
        "wind": {"speed": 1, "gust": None}
    }

# MAIN SYNC WEATHER ENDPOINT
@app.post("/sync-weather")
def sync_weather(cities: List[str], db: Session = Depends(get_db)):
    API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
    URL = "http://api.openweathermap.org/data/2.5/weather"

    results = []
    stored = []

    for city_name in cities:
        data = None

        # Try real API
        if API_KEY:
            try:
                res = requests.get(URL, params={"q": city_name, "units": "metric", "appid": API_KEY})
                if res.status_code == 200:
                    data = res.json()
                else:
                    logger.warning("API Error %s: %s", res.status_code, res.text)
            except:
                logger.warning("Network/API failure.")

        # Use mock on failure
        if data is None:
            logger.info("Using MOCK DATA for city: %s", city_name)
            data = mock_weather(city_name)

        # --- Save to DB ---
        city_obj = models.City(
            city_id=str(data["id"]),
            name=data["name"],
            long=data["coord"]["lon"],
            lat=data["coord"]["lat"],
            country=data["sys"]["country"]
        )

        weather_obj = models.Weather(
            weather_id=str(data["weather"][0]["id"]),
            city_id=str(data["id"]),
            main=data["weather"][0]["main"],
            description=data["weather"][0]["description"]
        )

        main = data["main"]
        weather_info_obj = models.WeatherInfo(
            city_id=str(data["id"]),
            temp=main["temp"],
            feels_like=main["feels_like"],
            temp_min=main["temp_min"],
            temp_max=main["temp_max"],
            humidity=main["humidity"]
        )

        wind = data["wind"]
        wind_info_obj = models.WindInfo(
            city_id=str(data["id"]),
            speed=wind.get("speed"),
            gust=wind.get("gust")
        )

        db.merge(city_obj)
        db.merge(weather_obj)
        db.merge(weather_info_obj)
        db.merge(wind_info_obj)
        db.commit()

        stored.append(city_obj.name)
        results.append({
            "city": city_obj.name,
            "temp": weather_info_obj.temp,
            "description": weather_obj.description
        })

    return {"success": True, "cities": stored, "results": results}

