/**
 * Parses Pepco energy report text and extracts structured data.
 */

export function parsePepcoReport(text) {
  const result = {
    dateRange: null,
    status: null,
    usage: {
      you: null,
      similarHomes: null,
      efficientHomes: null,
    },
    percentageHigher: null,
    tips: [],
    rawText: text,
  }

  // Extract date range (e.g. "Jan 23 - Feb 19, 2026")
  const dateMatch = text.match(/(\w{3}\s+\d{1,2})\s*[-–]\s*(\w{3}\s+\d{1,2},?\s*\d{4})/i)
  if (dateMatch) {
    result.dateRange = `${dateMatch[1]} - ${dateMatch[2]}`
  }

  // Extract status (Fair / Good / Great)
  const statusMatch = text.match(/Status indicator is pointing to\s+(fair|good|great)/i)
  if (statusMatch) {
    result.status = statusMatch[1].charAt(0).toUpperCase() + statusMatch[1].slice(1).toLowerCase()
  } else {
    // fallback: scan for the words after rating scale
    const fallback = text.match(/\b(Fair|Good|Great)\b/i)
    if (fallback) result.status = fallback[1]
  }

  // Extract kWh values
  const efficientMatch = text.match(/Efficient homes[:\s]+(\d[\d,]+)\s*kWh/i)
  if (efficientMatch) result.usage.efficientHomes = parseInt(efficientMatch[1].replace(/,/g, ''))

  const similarMatch = text.match(/Similar homes[:\s]+(\d[\d,]+)\s*kWh/i)
  if (similarMatch) result.usage.similarHomes = parseInt(similarMatch[1].replace(/,/g, ''))

  const youMatch = text.match(/You[:\s]+(\d[\d,]+)\s*kWh/i)
  if (youMatch) result.usage.you = parseInt(youMatch[1].replace(/,/g, ''))

  // Extract percentage higher
  const pctMatch = text.match(/higher than similar homes by\s*\n?\s*(\d+)\s*\n?\s*%/i)
  if (pctMatch) {
    result.percentageHigher = parseInt(pctMatch[1])
  } else {
    // Try to compute if missing
    if (result.usage.you && result.usage.similarHomes) {
      result.percentageHigher = Math.round(
        ((result.usage.you - result.usage.similarHomes) / result.usage.similarHomes) * 100
      )
    }
  }

  // Extract tips
  result.tips = extractTips(text)

  return result
}

function extractTips(text) {
  const tips = []

  // Known tip patterns with explicit human-readable titles
  const tipPatterns = [
    {
      pattern: /Keep warm with extra blankets or comforters/i,
      title: 'Keep warm with extra blankets or comforters',
      description: 'Lowering your thermostat by 7-10°F at night can reduce your heating bills by up to 10%.',
      category: 'heating',
    },
    {
      pattern: /Reduce your water heater.s temperature/i,
      title: "Reduce your water heater's temperature",
      description: 'You can save up to 18% of energy spent on water heating by keeping it at 120°F.',
      category: 'water_heating',
    },
    {
      pattern: /Set your refrigerator.s temperature to 38/i,
      title: "Set your refrigerator's temperature to 38°F",
      description: 'Keeping your fridge at 38°F minimizes its running cost.',
      category: 'appliances',
    },
    {
      pattern: /install.*LED|switch.*LED|LED.*bulb/i,
      title: 'Switch to LED lighting',
      description: 'LED bulbs use up to 75% less energy and last 25× longer than incandescent bulbs.',
      category: 'lighting',
    },
    {
      pattern: /smart thermostat|programmable thermostat/i,
      title: 'Install a smart thermostat',
      description: 'A smart thermostat can automatically adjust temperatures and save up to 10% on heating and cooling.',
      category: 'heating',
    },
    {
      pattern: /seal.*air leak|weatherstrip|caulk/i,
      title: 'Seal air leaks and add weatherstripping',
      description: 'Sealing drafts around windows and doors can cut heating and cooling costs significantly.',
      category: 'heating',
    },
  ]

  // Generic savings line extraction
  const savingsMatches = [...text.matchAll(/Save up to \$(\d+) per year/gi)]

  tipPatterns.forEach((pattern, i) => {
    if (pattern.pattern.test(text)) {
      const savings = savingsMatches[i] ? parseInt(savingsMatches[i][1]) : null
      tips.push({
        title: pattern.title,
        description: pattern.description,
        category: pattern.category,
        savingsPerYear: savings,
      })
    }
  })

  // If no tips matched by pattern, try generic extraction
  if (tips.length === 0) {
    const lines = text.split('\n').map(l => l.trim()).filter(Boolean)
    let currentTip = null
    lines.forEach(line => {
      if (line.match(/^[A-Z].{10,80}$/) && !line.match(/kWh|homes|report|energy use/i)) {
        if (currentTip) tips.push(currentTip)
        currentTip = { title: line, description: '', category: 'general', savingsPerYear: null }
      } else if (currentTip && line.match(/Save up to \$(\d+)/i)) {
        const m = line.match(/\$(\d+)/)
        if (m) currentTip.savingsPerYear = parseInt(m[1])
        tips.push(currentTip)
        currentTip = null
      }
    })
    if (currentTip) tips.push(currentTip)
  }

  return tips.slice(0, 6)
}

export function getCategoryLabel(category) {
  const map = {
    heating: 'Heating',
    water_heating: 'Water Heating',
    appliances: 'Appliances',
    general: 'General',
    cooling: 'Cooling',
    lighting: 'Lighting',
  }
  return map[category] || 'General'
}

export function getCategoryColor(category) {
  const map = {
    heating: 'orange',
    water_heating: 'blue',
    appliances: 'purple',
    general: 'gray',
    cooling: 'cyan',
    lighting: 'yellow',
  }
  return map[category] || 'gray'
}

export function getStatusLevel(status) {
  const levels = { fair: 0, good: 1, great: 2 }
  return levels[(status || '').toLowerCase()] ?? 0
}
