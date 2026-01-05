import { Router } from "express";
import { db } from "../../db";
import { evacuationPlans } from "../../db/schema";
import { requireAuth } from "../middleware";
import { eq, and } from "drizzle-orm";

const router = Router();

// Get evacuation plans for a group
router.get("/plans", requireAuth, async (req, res, next) => {
  try {
    const { groupId } = req.query;

    if (!groupId) {
      return res.status(400).json({ error: "Group ID required" });
    }

    const plans = await db.query.evacuationPlans.findMany({
      where: eq(evacuationPlans.groupId, parseInt(groupId as string)),
    });

    res.json(plans);
  } catch (error) {
    next(error);
  }
});

// Create evacuation plan
router.post("/plans", requireAuth, async (req, res, next) => {
  try {
    const { groupId, name, origin, destination } = req.body;

    if (!groupId || !name || !origin || !destination) {
      return res.status(400).json({ error: "Missing required fields" });
    }

    // Get route from Google Maps
    let route = null;
    let alternativeRoutes = null;
    let estimatedDuration = null;
    let estimatedDistance = null;

    const apiKey = process.env.GOOGLE_MAPS_API_KEY;
    if (apiKey) {
      try {
        const directionsUrl = new URL("https://maps.googleapis.com/maps/api/directions/json");
        directionsUrl.searchParams.set("origin", `${origin.lat},${origin.lng}`);
        directionsUrl.searchParams.set("destination", `${destination.lat},${destination.lng}`);
        directionsUrl.searchParams.set("alternatives", "true");
        directionsUrl.searchParams.set("key", apiKey);

        const response = await fetch(directionsUrl.toString());
        const data = await response.json();

        if (data.status === "OK" && data.routes.length > 0) {
          route = data.routes[0];
          alternativeRoutes = data.routes.slice(1);
          estimatedDuration = Math.round(route.legs[0].duration.value / 60);
          estimatedDistance = route.legs[0].distance.value / 1000;
        }
      } catch (error) {
        console.error("Google Maps API error:", error);
      }
    }

    const [plan] = await db.insert(evacuationPlans).values({
      groupId,
      name,
      origin,
      destination,
      route,
      alternativeRoutes,
      estimatedDuration,
      estimatedDistance,
    }).returning();

    res.json(plan);
  } catch (error) {
    next(error);
  }
});

// Get directions
router.post("/directions", requireAuth, async (req, res, next) => {
  try {
    const { origin, destination } = req.body;

    if (!origin || !destination) {
      return res.status(400).json({ error: "Origin and destination required" });
    }

    const apiKey = process.env.GOOGLE_MAPS_API_KEY;
    if (!apiKey) {
      return res.status(500).json({ error: "Google Maps API not configured" });
    }

    const directionsUrl = new URL("https://maps.googleapis.com/maps/api/directions/json");
    directionsUrl.searchParams.set("origin", `${origin.lat},${origin.lng}`);
    directionsUrl.searchParams.set("destination", `${destination.lat},${destination.lng}`);
    directionsUrl.searchParams.set("alternatives", "true");
    directionsUrl.searchParams.set("key", apiKey);

    const response = await fetch(directionsUrl.toString());
    const data = await response.json();

    if (data.status !== "OK") {
      throw new Error(`Directions API error: ${data.status}`);
    }

    res.json(data);
  } catch (error) {
    next(error);
  }
});

// Activate/deactivate plan
router.patch("/plans/:planId/activate", requireAuth, async (req, res, next) => {
  try {
    const planId = parseInt(req.params.planId);
    const { isActive } = req.body;

    const [updated] = await db
      .update(evacuationPlans)
      .set({ isActive, updatedAt: new Date() })
      .where(eq(evacuationPlans.id, planId))
      .returning();

    res.json(updated);
  } catch (error) {
    next(error);
  }
});

export default router;
