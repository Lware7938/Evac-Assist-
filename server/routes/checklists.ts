import { Router } from "express";
import { db } from "../../db";
import { emergencyChecklists, checklistItems } from "../../db/schema";
import { requireAuth } from "../middleware";
import { eq, and, or } from "drizzle-orm";

const router = Router();

// Get checklists
router.get("/", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;
    const { groupId, category } = req.query;

    let query = db.query.emergencyChecklists.findMany({
      where: or(
        eq(emergencyChecklists.userId, userId),
        groupId ? eq(emergencyChecklists.groupId, parseInt(groupId as string)) : undefined,
        eq(emergencyChecklists.isTemplate, true)
      ),
      with: {
        items: true,
      },
    });

    const checklists = await query;

    res.json(checklists);
  } catch (error) {
    next(error);
  }
});

// Create checklist
router.post("/", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;
    const { title, description, category, groupId, isTemplate } = req.body;

    if (!title || !category) {
      return res.status(400).json({ error: "Title and category required" });
    }

    const [checklist] = await db.insert(emergencyChecklists).values({
      userId: isTemplate ? null : userId,
      groupId: groupId || null,
      title,
      description,
      category,
      isTemplate: isTemplate || false,
    }).returning();

    res.json(checklist);
  } catch (error) {
    next(error);
  }
});

// Get checklist items
router.get("/:checklistId/items", requireAuth, async (req, res, next) => {
  try {
    const checklistId = parseInt(req.params.checklistId);

    const items = await db.query.checklistItems.findMany({
      where: eq(checklistItems.checklistId, checklistId),
      orderBy: (items, { asc }) => [asc(items.order)],
    });

    res.json(items);
  } catch (error) {
    next(error);
  }
});

// Add checklist item
router.post("/:checklistId/items", requireAuth, async (req, res, next) => {
  try {
    const checklistId = parseInt(req.params.checklistId);
    const { title, description, priority, order } = req.body;

    if (!title) {
      return res.status(400).json({ error: "Title required" });
    }

    const [item] = await db.insert(checklistItems).values({
      checklistId,
      title,
      description,
      priority: priority || "medium",
      order: order || 0,
    }).returning();

    res.json(item);
  } catch (error) {
    next(error);
  }
});

// Update item completion status
router.patch("/items/:itemId", requireAuth, async (req, res, next) => {
  try {
    const itemId = parseInt(req.params.itemId);
    const { isCompleted } = req.body;

    const [updated] = await db
      .update(checklistItems)
      .set({ isCompleted })
      .where(eq(checklistItems.id, itemId))
      .returning();

    res.json(updated);
  } catch (error) {
    next(error);
  }
});

// Create default templates
router.post("/templates/create-defaults", requireAuth, async (req, res, next) => {
  try {
    const templates = [
      {
        title: "Hurricane Evacuation Checklist",
        description: "Essential items for hurricane evacuation",
        category: "hurricane",
        isTemplate: true,
        items: [
          { title: "Important documents (IDs, insurance papers)", priority: "high", order: 1 },
          { title: "Medications and medical supplies", priority: "high", order: 2 },
          { title: "Water (1 gallon per person per day for 3 days)", priority: "high", order: 3 },
          { title: "Non-perishable food for 3 days", priority: "high", order: 4 },
          { title: "First aid kit", priority: "high", order: 5 },
          { title: "Flashlight and extra batteries", priority: "medium", order: 6 },
          { title: "Cell phone chargers and portable battery", priority: "medium", order: 7 },
          { title: "Cash and credit cards", priority: "medium", order: 8 },
          { title: "Change of clothing", priority: "medium", order: 9 },
          { title: "Sleeping bags or blankets", priority: "low", order: 10 },
        ],
      },
      {
        title: "Wildfire Evacuation Checklist",
        description: "Quick evacuation essentials for wildfire",
        category: "wildfire",
        isTemplate: true,
        items: [
          { title: "N95 masks for smoke protection", priority: "high", order: 1 },
          { title: "Important documents", priority: "high", order: 2 },
          { title: "Medications", priority: "high", order: 3 },
          { title: "Water and snacks", priority: "high", order: 4 },
          { title: "Phone chargers", priority: "high", order: 5 },
          { title: "Change of clothes", priority: "medium", order: 6 },
          { title: "Pet supplies and carriers", priority: "medium", order: 7 },
          { title: "Valuables and photos", priority: "low", order: 8 },
        ],
      },
    ];

    const created = [];
    for (const template of templates) {
      const [checklist] = await db.insert(emergencyChecklists).values({
        title: template.title,
        description: template.description,
        category: template.category,
        isTemplate: true,
      }).returning();

      for (const item of template.items) {
        await db.insert(checklistItems).values({
          checklistId: checklist.id,
          ...item,
        });
      }

      created.push(checklist);
    }

    res.json(created);
  } catch (error) {
    next(error);
  }
});

export default router;
