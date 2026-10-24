-- Simple queries for weather_basic.db  (run in DB Browser for SQLite: Execute SQL)

-- 1. Show all stored cities
SELECT * FROM cities;

-- 2. First 10 hourly rows
SELECT obs_time, temperature, humidity, condition FROM hourly_weather LIMIT 10;

-- 3. Hourly rows with city name (JOIN)
SELECT c.name, h.obs_time, h.temperature, h.condition
FROM hourly_weather h
JOIN cities c ON c.city_id = h.city_id
ORDER BY h.obs_time DESC LIMIT 10;

-- 4. Average, highest and lowest temperature per day (GROUP BY)
SELECT substr(obs_time, 1, 10) AS day,
       ROUND(AVG(temperature), 1) AS avg_temp,
       MAX(temperature) AS max_temp,
       MIN(temperature) AS min_temp
FROM hourly_weather
GROUP BY day ORDER BY day;

-- 5. Hottest hour
SELECT obs_time, temperature FROM hourly_weather
ORDER BY temperature DESC LIMIT 1;

-- 6. Number of hours for each weather condition
SELECT condition, COUNT(*) AS hours
FROM hourly_weather
GROUP BY condition ORDER BY hours DESC;

-- 7. Days with more than 5 mm of rain (HAVING)
SELECT substr(obs_time, 1, 10) AS day, ROUND(SUM(rain), 1) AS rain_mm
FROM hourly_weather
GROUP BY day HAVING SUM(rain) > 5;

-- 8. Daily table (max/min temperature, sunrise, sunset)
SELECT day, max_temp, min_temp, sunrise, sunset, daylight_hours
FROM daily_weather ORDER BY day;
