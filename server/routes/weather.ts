import { Router } from "express";
import { requireAuth } from "../middleware";

const router = Router();

// Get current weather
router.get("/current", requireAuth, async (req, res, next) => {
  try {
    const { lat, lon } = req.query;

    if (!lat || !lon) {
      return res.status(400).json({ error: "Latitude and longitude required" });
    }

    const apiKey = process.env.OPENWEATHER_API_KEY;
    if (!apiKey) {
      return res.status(500).json({ error: "Weather API not configured" });
    }

    const response = await fetch(
      `https://api.openweathermap.org/data/2.5/weather?lat=${lat}&lon=${lon}&appid=${apiKey}&units=metric`
    );

    if (!response.ok) {
      throw new Error("Weather API request failed");
    }

    const data = await response.json();
    res.json(data);
  } catch (error) {
    next(error);
  }
});

// Get weather forecast
router.get("/forecast", requireAuth, async (req, res, next) => {
  try {
    const { lat, lon } = req.query;

    if (!lat || !lon) {
      return res.status(400).json({ error: "Latitude and longitude required" });
    }

    const apiKey = process.env.OPENWEATHER_API_KEY;
    if (!apiKey) {
      return res.status(500).json({ error: "Weather API not configured" });
    }

    const response = await fetch(
      `https://api.openweathermap.org/data/2.5/forecast?lat=${lat}&lon=${lon}&appid=${apiKey}&units=metric`
    );

    if (!response.ok) {
      throw new Error("Weather API request failed");
    }

    const data = await response.json();
    res.json(data);
  } catch (error) {
    next(error);
  }
});

// Get weather alerts
router.get("/alerts", requireAuth, async (req, res, next) => {
  try {
    const { lat, lon } = req.query;

    if (!lat || !lon) {
      return res.status(400).json({ error: "Latitude and longitude required" });
    }

    const apiKey = process.env.OPENWEATHER_API_KEY;
    if (!apiKey) {
      return res.status(500).json({ error: "Weather API not configured" });
    }

    const response = await fetch(
      `https://api.openweathermap.org/data/3.0/onecall?lat=${lat}&lon=${lon}&appid=${apiKey}&units=metric`
    );

    if (!response.ok) {
      throw new Error("Weather API request failed");
    }

    const data = await response.json();
    res.json(data.alerts || []);
  } catch (error) {
    next(error);
  }
});

export default router;
