import { Router } from "express";
import Anthropic from "@anthropic-ai/sdk";
import { requireAuth } from "../middleware";

const router = Router();

// Analyze emergency situation
router.post("/analyze", requireAuth, async (req, res, next) => {
  try {
    const { situation, location, weatherData, familyMembers } = req.body;

    if (!situation) {
      return res.status(400).json({ error: "Situation description required" });
    }

    const apiKey = process.env.ANTHROPIC_API_KEY;
    if (!apiKey) {
      return res.status(500).json({ error: "AI service not configured" });
    }

    const anthropic = new Anthropic({ apiKey });

    const prompt = `You are an emergency evacuation assistant. Analyze the following situation and provide specific recommendations.

Situation: ${situation}
Location: ${location ? `${location.lat}, ${location.lng}` : 'Unknown'}
Weather: ${weatherData ? JSON.stringify(weatherData) : 'No data'}
Family Members: ${familyMembers ? familyMembers.length : 0} people

Please provide:
1. Immediate safety recommendations
2. Evacuation priority (Low/Medium/High/Critical)
3. Suggested evacuation destinations
4. Items to pack
5. Route considerations
6. Communication plan

Keep your response concise and actionable.`;

    const message = await anthropic.messages.create({
      model: "claude-3-5-sonnet-20241022",
      max_tokens: 1024,
      messages: [
        {
          role: "user",
          content: prompt,
        },
      ],
    });

    const response = message.content[0].type === "text" ? message.content[0].text : "";

    res.json({ analysis: response });
  } catch (error) {
    next(error);
  }
});

// Get route recommendations with AI
router.post("/recommend-route", requireAuth, async (req, res, next) => {
  try {
    const { routes, weatherData, hazards } = req.body;

    if (!routes || routes.length === 0) {
      return res.status(400).json({ error: "Routes required" });
    }

    const apiKey = process.env.ANTHROPIC_API_KEY;
    if (!apiKey) {
      return res.status(500).json({ error: "AI service not configured" });
    }

    const anthropic = new Anthropic({ apiKey });

    const prompt = `You are an emergency evacuation assistant. Analyze these evacuation routes and recommend the best one.

Routes:
${routes.map((r: any, i: number) => `
Route ${i + 1}:
- Distance: ${r.legs[0].distance.text}
- Duration: ${r.legs[0].duration.text}
- Summary: ${r.summary}
`).join('\n')}

Weather Conditions: ${weatherData ? JSON.stringify(weatherData) : 'Unknown'}
Known Hazards: ${hazards ? JSON.stringify(hazards) : 'None reported'}

Which route do you recommend and why? Consider safety, speed, and current conditions. Be concise.`;

    const message = await anthropic.messages.create({
      model: "claude-3-5-sonnet-20241022",
      max_tokens: 512,
      messages: [
        {
          role: "user",
          content: prompt,
        },
      ],
    });

    const response = message.content[0].type === "text" ? message.content[0].text : "";

    res.json({ recommendation: response });
  } catch (error) {
    next(error);
  }
});

export default router;
