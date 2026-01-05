import { Router } from "express";
import { WebClient } from "@slack/web-api";
import { requireAuth } from "../middleware";

const router = Router();

// Send emergency notification
router.post("/emergency", requireAuth, async (req, res, next) => {
  try {
    const { message, severity, location } = req.body;

    if (!message) {
      return res.status(400).json({ error: "Message required" });
    }

    const token = process.env.SLACK_BOT_TOKEN;
    const channel = process.env.SLACK_CHANNEL_ID;

    if (!token || !channel) {
      return res.status(500).json({ error: "Slack not configured" });
    }

    const slack = new WebClient(token);

    const severityEmoji = {
      low: ":information_source:",
      medium: ":warning:",
      high: ":rotating_light:",
      critical: ":sos:",
    };

    const emoji = severityEmoji[severity as keyof typeof severityEmoji] || ":warning:";

    await slack.chat.postMessage({
      channel,
      text: `${emoji} Emergency Alert: ${message}`,
      blocks: [
        {
          type: "header",
          text: {
            type: "plain_text",
            text: `${emoji} Emergency Alert`,
          },
        },
        {
          type: "section",
          text: {
            type: "mrkdwn",
            text: `*Severity:* ${severity.toUpperCase()}\n*Message:* ${message}`,
          },
        },
        location && {
          type: "section",
          text: {
            type: "mrkdwn",
            text: `*Location:* ${location.lat}, ${location.lng}`,
          },
        },
        {
          type: "context",
          elements: [
            {
              type: "mrkdwn",
              text: `Sent at: ${new Date().toLocaleString()}`,
            },
          ],
        },
      ].filter(Boolean),
    });

    res.json({ success: true });
  } catch (error) {
    next(error);
  }
});

export default router;
