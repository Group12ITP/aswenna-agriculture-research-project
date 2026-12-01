const MONTH_MAP = {
  jan: 1, january: 1,
  feb: 2, february: 2,
  mar: 3, march: 3,
  apr: 4, april: 4,
  may: 5,
  jun: 6, june: 6,
  jul: 7, july: 7,
  aug: 8, august: 8,
  sep: 9, sept: 9, september: 9,
  oct: 10, october: 10,
  nov: 11, november: 11,
  dec: 12, december: 12
};

const MONTH_NAMES = [
  '', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
];

/**
 * Normalizes season string: maha -> 'maha', yala -> 'yala', cycle 1 -> 'cycle_1', etc.
 */
function normalizeSeason(str) {
  if (!str) return 'all';
  const lower = str.trim().toLowerCase();
  if (lower.includes('maha')) return 'maha';
  if (lower.includes('yala')) return 'yala';
  if (lower.includes('third')) return 'third_season';
  if (lower.includes('cycle 1')) return 'cycle_1';
  if (lower.includes('cycle 2')) return 'cycle_2';
  return lower.replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
}

/**
 * Parses a single range token like:
 * "Oct W3-W4"
 * "Feb W4-Mar W1"
 * "Nov W3"
 * "June W2 to July W2"
 */
function parseWindowToken(token, defaultMonth = null) {
  const t = token.trim();
  if (!t) return null;

  // Pattern 1: Month1 WX - Month2 WY (or Month1 WX to Month2 WY)
  const crossMatch = t.match(/^([A-Za-z]+)\s+W?([1-4])\s*(?:-|to)\s*([A-Za-z]+)\s+W?([1-4])$/i);
  if (crossMatch) {
    const m1 = MONTH_MAP[crossMatch[1].toLowerCase()];
    const w1 = parseInt(crossMatch[2], 10);
    const m2 = MONTH_MAP[crossMatch[3].toLowerCase()];
    const w2 = parseInt(crossMatch[4], 10);
    if (m1 && m2 && w1 >= 1 && w1 <= 4 && w2 >= 1 && w2 <= 4) {
      return {
        from: { month: m1, week: w1 },
        to: { month: m2, week: w2 },
        lastMonth: m2
      };
    }
  }

  // Pattern 2: Month WX - WY (or Month WX to WY)
  const sameMonthMatch = t.match(/^([A-Za-z]+)\s+W?([1-4])\s*(?:-|to)\s*W?([1-4])$/i);
  if (sameMonthMatch) {
    const m = MONTH_MAP[sameMonthMatch[1].toLowerCase()];
    const w1 = parseInt(sameMonthMatch[2], 10);
    const w2 = parseInt(sameMonthMatch[3], 10);
    if (m && w1 >= 1 && w1 <= 4 && w2 >= 1 && w2 <= 4) {
      return {
        from: { month: m, week: w1 },
        to: { month: m, week: w2 },
        lastMonth: m
      };
    }
  }

  // Pattern 3: WX - WY (inheriting defaultMonth from previous segment in a comma list)
  const noMonthRangeMatch = t.match(/^W?([1-4])\s*(?:-|to)\s*W?([1-4])$/i);
  if (noMonthRangeMatch && defaultMonth) {
    const w1 = parseInt(noMonthRangeMatch[1], 10);
    const w2 = parseInt(noMonthRangeMatch[2], 10);
    if (w1 >= 1 && w1 <= 4 && w2 >= 1 && w2 <= 4) {
      return {
        from: { month: defaultMonth, week: w1 },
        to: { month: defaultMonth, week: w2 },
        lastMonth: defaultMonth
      };
    }
  }

  // Pattern 4: Single week: Month WX
  const singleMatch = t.match(/^([A-Za-z]+)\s+W?([1-4])$/i);
  if (singleMatch) {
    const m = MONTH_MAP[singleMatch[1].toLowerCase()];
    const w = parseInt(singleMatch[2], 10);
    if (m && w >= 1 && w <= 4) {
      return {
        from: { month: m, week: w },
        to: { month: m, week: w },
        lastMonth: m
      };
    }
  }

  // Pattern 5: Single week without month: WX (with defaultMonth)
  const singleNoMonthMatch = t.match(/^W?([1-4])$/i);
  if (singleNoMonthMatch && defaultMonth) {
    const w = parseInt(singleNoMonthMatch[1], 10);
    if (w >= 1 && w <= 4) {
      return {
        from: { month: defaultMonth, week: w },
        to: { month: defaultMonth, week: w },
        lastMonth: defaultMonth
      };
    }
  }

  return null;
}

/**
 * Parses comma-separated segments for a single season, e.g.:
 * "Jun W1-W2, Jun W3-W4, Jul W1-W2"
 * "Oct W3-W4, Nov W1"
 */
function parseSeasonSegments(segmentText, season) {
  const parts = segmentText.split(',').map(s => s.trim()).filter(Boolean);
  const results = [];
  let currentMonth = null;

  for (const part of parts) {
    const parsed = parseWindowToken(part, currentMonth);
    if (parsed) {
      currentMonth = parsed.lastMonth;
      results.push({
        season,
        from: parsed.from,
        to: parsed.to
      });
    } else {
      // If any comma token has a month name, check if it has multiple sub-tokens
      return null;
    }
  }

  return results.length > 0 ? results : null;
}

/**
 * Main export: parseTimingText(text)
 * Parses complex timing strings such as:
 * - "Maha Jan W3-W4; Yala May W2-W3"
 * - "Maha Feb W4-Mar W1"
 * - "Yala Jun W1-W2, Jun W3-W4, Jul W1-W2"
 * - "Direct seeding with basal fertilizer: Maha Nov W1-W2; Yala Apr W1-W2"
 * - "Harvesting mature seed heads (March for Maha cycle, July for Yala cycle)"
 *
 * Returns structured array [{ season, from: { month, week }, to: { month, week } }]
 * or { parseFailed: true, raw: text } if no valid calendar timing window is present.
 */
export function parseTimingText(text) {
  if (!text || typeof text !== 'string') {
    return { parseFailed: true, raw: text, reason: 'empty_or_non_string' };
  }

  const raw = text.trim();

  // If text doesn't contain any week indicator (W1-W4 or W1..W4),
  // we do not guess weeks for purely descriptive/monthly text.
  if (!/W[1-4]/i.test(raw)) {
    return { parseFailed: true, raw, reason: 'no_week_tokens' };
  }

  // Check if string contains multiple seasons split by semicolons:
  // e.g., "Maha: Oct W3-W4; Yala: Mar W3-W4" or "Maha Jan W3-W4; Yala May W2-W3"
  // or "Cycle 1 Dec W3-Jan W2; Cycle 2 Apr W3-May W2"
  const semiClauses = raw.split(';').map(c => c.trim()).filter(Boolean);
  const allWindows = [];

  for (const clause of semiClauses) {
    let season = 'general';
    let timingPart = clause;

    // Check if there is an explicit season prefix or label
    const seasonMatch = clause.match(/(?:^|.*?[;:]\s*|\b)(maha|yala|third[ -_]?season|cycle\s*[12])\b(?:\s*:)?\s*(.*)$/i);
    
    // Check if the clause has a colon with timing following it, e.g.:
    // "Direct seeding / broadcasting into paddy stubble: Mar W3-Apr W1 (where paddy fields...)"
    const colonIdx = clause.indexOf(':');
    if (colonIdx !== -1) {
      const beforeColon = clause.substring(0, colonIdx);
      const afterColon = clause.substring(colonIdx + 1).trim();
      
      // If after colon has Month WX pattern:
      if (/[A-Za-z]{3,9}\s+W[1-4]/i.test(afterColon)) {
        timingPart = afterColon;
        if (/\byala\b/i.test(clause)) season = 'yala';
        else if (/\bmaha\b/i.test(clause)) season = 'maha';
        else if (/third/i.test(clause)) season = 'third_season';
      } else if (seasonMatch) {
        season = normalizeSeason(seasonMatch[1]);
        timingPart = seasonMatch[2].trim();
      }
    } else if (seasonMatch) {
      season = normalizeSeason(seasonMatch[1]);
      timingPart = seasonMatch[2].trim();
    } else {
      // Check if clause contains parentheses e.g. "Note: ... (June W2 to July W2)"
      const parenMatch = clause.match(/\(([^)]*W[1-4][^)]*)\)/i);
      if (parenMatch) {
        timingPart = parenMatch[1].trim();
        if (/\byala\b/i.test(clause)) season = 'yala';
        else if (/\bmaha\b/i.test(clause)) season = 'maha';
      } else {
        if (/\byala\b/i.test(clause)) season = 'yala';
        else if (/\bmaha\b/i.test(clause)) season = 'maha';
      }
    }

    // If timingPart contains parentheses with W[1-4], extract the inner timing:
    // e.g. "Note: 'Cultivate on paddy fields' (June W2 to July W2)"
    const innerParenMatch = timingPart.match(/\(([^)]*W[1-4][^)]*)\)/i);
    if (innerParenMatch) {
      timingPart = innerParenMatch[1].trim();
    } else {
      // Clean any trailing non-timing notes or conditions in parentheses
      // e.g. "Mar W3-Apr W1 (where paddy fields are not cultivated in Yala)"
      timingPart = timingPart.replace(/\([^)]*\)/g, '').trim();
    }

    // Now timingPart should be like:
    // "Oct W3-W4"
    // "Feb W4-Mar W1"
    // "Jun W1-W2, Jun W3-W4, Jul W1-W2"
    // "Nov W1-W2"
    const parsedSegments = parseSeasonSegments(timingPart, season);
    if (parsedSegments && parsedSegments.length > 0) {
      allWindows.push(...parsedSegments);
    } else {
      // Try extracting individual tokens with regex directly from clause if complex
      const tokenRegex = /([A-Za-z]{3,9}\s+W[1-4](?:\s*(?:-|to)\s*(?:[A-Za-z]{3,9}\s+)?W[1-4])?)/gi;
      const matches = timingPart.match(tokenRegex);
      if (matches && matches.length > 0) {
        let lastM = null;
        for (const mStr of matches) {
          const tok = parseWindowToken(mStr, lastM);
          if (tok) {
            lastM = tok.lastMonth;
            allWindows.push({
              season,
              from: tok.from,
              to: tok.to
            });
          }
        }
      }
    }
  }

  if (allWindows.length === 0) {
    return { parseFailed: true, raw, reason: 'unrecognized_pattern' };
  }

  return allWindows;
}

export { MONTH_MAP, MONTH_NAMES };
