# Smart Irrigation System using Artificial Intelligence

## Overview
The **Smart Irrigation System** is an AI-powered solution designed to optimize water usage for plants by automatically determining irrigation needs based on real-time sensor data. The system collects environmental data (temperature, humidity, pressure, soil moisture) via sensors connected to a Raspberry Pi Pico, calculates water requirements using ET₀ and crop coefficients, and controls a water pump for precise irrigation.

This project demonstrates the integration of **IoT hardware**, **data-driven decision-making**, and a **web-based interface** for monitoring and controlling irrigation automatically or manually.

---

## Features
- Real-time sensor data collection from Raspberry Pi Pico:
  - Temperature, minimum and maximum temperatures
  - Humidity
  - Atmospheric pressure
  - Soil moisture
- Automatic ET₀ (Evapotranspiration) calculation for irrigation needs
- Crop-specific Kc coefficients for water demand adjustment
- Automatic irrigation control via water pump
- Manual override and pump control through a web interface
- Historical logging:
  - Sensor data history
  - Manual prediction history
  - Automatic irrigation decision history
- Web-based dashboard for monitoring and decision-making
- User authentication and admin dashboard for managing users

---

## Technologies Used
- **Backend:** Python, Flask
- **Frontend:** HTML, Bootstrap 5, Jinja2 templates
- **Database / Storage:** CSV files for sensor data and history logs
- **IoT Hardware:** Raspberry Pi Pico W
- **Sensors:** BME280 (temperature, humidity, pressure), soil moisture sensor
- **Water Pump:** Controlled via GPIO and relay module
- **Machine Learning / Prediction:** ET₀ calculation using sensor data and crop-specific coefficients
- **Other Tools:** Flask-Mail for contact form, Pandas for data handling

---

## System Diagram

```text
                 ┌─────────────┐
                 │  Sensors    │
                 │ Temp/Humid  │
                 │ Pressure    │
                 │ Soil Moist  │
                 └─────┬───────┘
                       │
                       ▼
                 ┌─────────────┐
                 │ Raspberry   │
                 │ Pi Pico W   │
                 └─────┬───────┘
                       │ Upload JSON
                       ▼
                 ┌─────────────┐
                 │ Flask App   │
                 │ - /upload   │
                 │ - /auto_dec │
                 │ - /status   │
                 └─────┬───────┘
         ┌─────────────┼─────────────┐
         ▼             ▼             ▼
 ┌─────────────┐ ┌──────────────┐ ┌─────────────┐
 │ Auto History│ │ Web Dashboard│ │ Manual Pump │
 │ CSV Logging │ │ Templates    │ │ Control     │
 └─────────────┘ └──────────────┘ └─────────────┘
                       │
                       ▼
                 ┌─────────────┐
                 │ Water Pump  │
                 │ GPIO Relay  │
                 └─────────────┘
```
---

## How It Works
1. **Sensor Data Upload:**
   - Raspberry Pi Pico collects sensor readings and posts JSON data to the Flask endpoint `/upload`.
   - Data includes timestamp, temperature, humidity, pressure, and soil moisture.

2. **Automatic Irrigation Decision:**
   - Flask reads the latest sensor data and calculates ET₀.
   - Crop-specific Kc coefficient is applied to compute ETc.
   - Water needed is calculated based on pot size and current soil moisture.
   - Decision logic determines if the pump should run and for how long.
   - Automatic decisions are logged in `auto_history.csv` and current status saved to `pump_auto.txt` for the Pico.

3. **Manual Control and Monitoring:**
   - Users can view dashboards with current sensor readings and irrigation predictions.
   - Manual pump activation is possible through the web interface.
   - Historical data visualization is available for both manual and automatic decisions.

4. **IoT Integration:**
   - Raspberry Pi Pico periodically polls `/status` and `/pump/auto_status` endpoints.
   - Based on these endpoints, the Pico triggers the water pump to irrigate the plants automatically.

---

## Future Improvements
- **Crop Flexibility:** Add dynamic crop selection with corresponding Kc values.
- **Advanced ML Models:** Replace ET₀-based predictions with ML models for more accurate irrigation predictions.
- **Cloud Database:** Move from CSV storage to a relational database for scalability.
- **Mobile App:** Develop a mobile interface for real-time monitoring and notifications.
- **Alert System:** Send email/SMS alerts when irrigation is needed or completed.
- **Data Analytics:** Graph historical trends and predict water needs based on past patterns.
- **Integration with Weather API:** Adjust irrigation automatically based on weather forecasts.

---

**Project Status:** Fully functional with AI-based automatic irrigation and Raspberry Pi Pico integration.  
