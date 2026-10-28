# Manual Testing Guide

The application uses the existing `weather_basic.db` file beside `app.py`.
Live weather and forecasts require an internet connection and the Open-Meteo
services used by the existing project. These are manual checks; a result should
only be marked passed after it has actually been observed.

| # | Test | Steps | Expected result |
|---|---|---|---|
| 1 | Launching the application | From the project folder, run `python app.py`. | The titled CustomTkinter window opens with left-side navigation, saved places, a city search field, and no heat-alert controls or badges. |
| 2 | Fetching weather for one city | Enter a valid city such as `Delhi` in the header search field and click **Fetch live weather**. | The interface remains usable and shows available temperature, humidity, wind, condition, observation time, and whether historical rows were saved. |
| 3 | Fetching weather for multiple cities | Enter two or more comma-separated city names, for example `Delhi, Mumbai`, and fetch. | Each city is attempted independently; successful readings are displayed and any failed city is reported without stopping other results. Existing table keys prevent duplicate rows for the same city and observation time/day. |
| 4 | Entering an invalid city | Enter a name that the geocoding service cannot find and fetch. | A city-specific not-found message is shown; the application remains open and other cities in the same request can still succeed. |
| 5 | Checking the city search placeholder | Launch the app and inspect the empty destination field. | The field displays the placeholder **Search city**. |
| 6 | Changing appearance mode | Use the **Change mode** button in the header or sidebar. | The app toggles between light and dark appearance without interrupting weather or history views. |
| 7 | Viewing historical readings | Select or enter a city saved in the database and click **View Weather History**. | Chronologically ordered saved observations show timestamp, temperature, humidity, wind speed, and condition. An explanatory message appears if there are no rows. |
| 8 | Viewing a forecast | Enter a valid city and click **Weather Forecast**. | The existing seven-day forecast API is used; dates, minimum and maximum temperatures, and precipitation probability are displayed when provided. Missing values are labeled unavailable. |
| 9 | Comparing temperatures across cities | Ensure readings for at least two cities exist in the database, then click **Compare Cities Graph**. | An embedded Matplotlib chart displays actual latest saved temperatures, with city labels and titled/labelled axes. A helpful message appears when fewer than two cities have readings. |
| 10 | Displaying a historical temperature graph | Select a city with at least two saved observations and click **Historical Temperature Graph**. | An embedded chronological temperature plot uses timestamps on the horizontal axis and temperature in °C on the vertical axis. Fewer than two readings produces a helpful message instead. |
| 11 | Handling a network failure | Disconnect from the internet (or block Open-Meteo temporarily), then fetch weather or a forecast. | The operation eventually reports the request failure; the GUI remains open and available. Weather fetching uses the existing retry behavior. |
| 12 | Checking GUI responsiveness | Start a live fetch and try resizing or interacting with the window while the network request is running. | The UI does not freeze during network work; action buttons are temporarily disabled and re-enabled when results arrive. |

## Database safety check

The GUI resolves `weather_basic.DB_FILE` relative to the location of `app.py`.
It does not create tables or a new database. Before testing, optionally record
the current database file size; after testing, verify that the same file is
still in use and that its existing `cities`, `hourly_weather`, and
`daily_weather` tables remain present.

## Premium UI checks

| # | Test | Steps | Expected result |
|---|---|---|---|
| 13 | Multi-city fetch in dashboard | Enter `Delhi, Mumbai` in the header destination field and select **Fetch live weather**. | Each city is fetched using background workers; the primary city appears as the large blue hero and other successful cities appear as responsive cards. Failures are individually described in the activity drawer. |
| 14 | Invalid city friendly state | Include a non-existent city in a multi-city fetch. | A concise not-found message appears for that city; the application stays open and successful cities still render. |
| 15 | Offline friendly state | Disconnect from the internet and fetch a city. | The loading state ends, an offline/network message is added to the activity drawer, and the dashboard remains usable. |
| 16 | Search and appearance controls | Inspect the destination field and activate **Change mode**. | The search placeholder reads **Search city** and the appearance control toggles themes. |
| 17 | Theme switch | Use the **Change mode** control. | Dashboard, navigation, cards, activity drawer, and charts switch between light and dark palettes without losing current data. |
| 18 | History view | Pick a saved city and open **History**. | Chronologically sorted saved observations are shown in a searchable, alternating-row list. |
| 19 | Forecast view | Enter a city and open **Forecast**. | The existing API's seven daily min/max and precipitation-probability values are displayed in a compact seven-day outlook card. No hourly forecast is invented. |
| 20 | Compare view | Ensure at least two cities have saved readings and open **Compare**. | Actual latest saved temperatures appear in city cards and a themed grouped/bar chart embedded in the main window. |
| 21 | Temperature trend view | Select a city with two or more saved observations and open **Temp trend**. | A styled embedded temperature-area trend appears in chronological order; sparse-data messages are shown if there are too few rows. |
| 22 | Activity drawer | Toggle the activity panel while fetching or viewing results. | The timestamped, severity-coloured activity log collapses and expands without blocking the dashboard. |
