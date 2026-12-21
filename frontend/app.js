/**
 * NEURA-X: TRUSTED AI DATABASE ASSISTANT
 * PS7: Natural-Language Database Question Answering (100% Offline)
 * Hallucination Detection & Reliability Scoring
 *
 * Architecture: ASK → PROTECT → QUERY → VERIFY → TRUST
 */

const { useState, useEffect, useRef, useMemo, useCallback, createElement: h } = React;

const API_BASE = "";
const SHOW_CLAIMS = true;

// =============================================================================
// ICON LIBRARY
// =============================================================================
function Icon({ name, className = "w-4 h-4" }) {
  const icons = {
    sparkles: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'm12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    shieldCheck: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('polyline', { points: '9 12 11 14 15 10', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    shieldAlert: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('line', { x1: 12, y1: 8, x2: 12, y2: 12, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 12, y1: 16, x2: 12.01, y2: 16, strokeWidth: 2, strokeLinecap: 'round' })
    ),
    shieldZap: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('polygon', { points: '13 7 9 13 12 13 11 17 15 11 12 11 13 7', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    trophy: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M6 9H4.5a2.5 2.5 0 0 1 0-5H6', strokeWidth: 1.5 }),
      h('path', { d: 'M18 9h1.5a2.5 2.5 0 0 0 0-5H18', strokeWidth: 1.5 }),
      h('path', { d: 'M4 22h16', strokeWidth: 1.5 }),
      h('path', { d: 'M10 14.66V17c0 .55-.45 1-1 1H8c-.55 0-1 .45-1 1v1c0 .55.45 1 1 1h8c.55 0 1-.45 1-1v-1c0-.55-.45-1-1-1h-1c-.55 0-1-.45-1-1v-2.34', strokeWidth: 1.5 }),
      h('path', { d: 'M18 4H6v7a6 6 0 0 0 12 0V4Z', strokeWidth: 1.5 })
    ),
    database: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('ellipse', { cx: 12, cy: 5, rx: 9, ry: 3, strokeWidth: 1.5 }),
      h('path', { d: 'M21 12c0 1.66-4 3-9 3s-9-1.34-9-3', strokeWidth: 1.5 }),
      h('path', { d: 'M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5', strokeWidth: 1.5 })
    ),
    table: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('rect', { width: 18, height: 18, x: 3, y: 3, rx: 2, strokeWidth: 1.5 }),
      h('path', { d: 'M3 9h18', strokeWidth: 1.5 }),
      h('path', { d: 'M3 15h18', strokeWidth: 1.5 }),
      h('path', { d: 'M9 3v18', strokeWidth: 1.5 }),
      h('path', { d: 'M15 3v18', strokeWidth: 1.5 })
    ),
    chart: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('line', { x1: 18, y1: 20, x2: 18, y2: 10, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 12, y1: 20, x2: 12, y2: 4, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 6, y1: 20, x2: 6, y2: 14, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    code: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('polyline', { points: '16 18 22 12 16 6', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('polyline', { points: '8 6 2 12 8 18', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    send: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M5 12h14', strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('path', { d: 'm12 5 7 7-7 7', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    mic: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z', strokeWidth: 1.5 }),
      h('path', { d: 'M19 10v2a7 7 0 0 1-14 0v-2', strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 12, x2: 12, y1: 19, y2: 22, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    copy: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('rect', { width: 14, height: 14, x: 8, y: 8, rx: 2, ry: 2, strokeWidth: 1.5 }),
      h('path', { d: 'M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2', strokeWidth: 1.5 })
    ),
    download: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4', strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('polyline', { points: '7 10 12 15 17 10', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('line', { x1: 12, x2: 12, y1: 15, y2: 3, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    chevronDown: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('polyline', { points: '6 9 12 15 18 9', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    chevronRight: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('polyline', { points: '9 18 15 12 9 6', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    chevronLeft: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('polyline', { points: '15 18 9 12 15 6', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    history: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('circle', { cx: 12, cy: 12, r: 10, strokeWidth: 1.5 }),
      h('polyline', { points: '12 6 12 12 16 14', strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    activity: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('polyline', { points: '22 12 18 12 15 21 9 3 6 12 2 12', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    settings: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('circle', { cx: 12, cy: 12, r: 3, strokeWidth: 1.5 }),
      h('path', { d: 'M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z', strokeWidth: 1.5 })
    ),
    sun: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('circle', { cx: 12, cy: 12, r: 5, strokeWidth: 1.5 }),
      h('line', { x1: 12, y1: 1, x2: 12, y2: 3, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 12, y1: 21, x2: 12, y2: 23, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 4.22, y1: 4.22, x2: 5.64, y2: 5.64, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 18.36, y1: 18.36, x2: 19.78, y2: 19.78, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 1, y1: 12, x2: 3, y2: 12, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 21, y1: 12, x2: 23, y2: 12, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 4.22, y1: 19.78, x2: 5.64, y2: 18.36, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 18.36, y1: 5.64, x2: 19.78, y2: 4.22, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    moon: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    checkCircle: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M22 11.08V12a10 10 0 1 1-5.93-9.14', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('polyline', { points: '22 4 12 14.01 9 11.01', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    xCircle: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('circle', { cx: 12, cy: 12, r: 10, strokeWidth: 1.5 }),
      h('line', { x1: 15, y1: 9, x2: 9, y2: 15, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 9, y1: 9, x2: 15, y2: 15, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    arrowUpRight: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('line', { x1: 7, y1: 17, x2: 17, y2: 7, strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('polyline', { points: '7 7 17 7 17 17', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    search: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('circle', { cx: 11, cy: 11, r: 8, strokeWidth: 1.5 }),
      h('path', { d: 'm21 21-4.35-4.35', strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    alertTriangle: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'm10.29 3.86-8.37 14.5A2 2 0 0 0 3.63 21H20.37a2 2 0 0 0 1.71-3.02l-8.37-14.5a2 2 0 0 0-3.42.38z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('line', { x1: 12, y1: 9, x2: 12, y2: 13, strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('line', { x1: 12, y1: 17, x2: 12.01, y2: 17, strokeWidth: 2, strokeLinecap: 'round' })
    ),
    flask: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M10 2v7.31l-3.7 5.39A4 4 0 0 0 9.53 21h4.94a4 4 0 0 0 3.23-6.3L14 9.31V2', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('line', { x1: 8.5, y1: 2, x2: 15.5, y2: 2, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    upload: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4', strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('polyline', { points: '17 8 12 3 7 8', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }),
      h('line', { x1: 12, x2: 12, y1: 3, y2: 15, strokeWidth: 1.5, strokeLinecap: 'round' })
    ),
    paperclip: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'm21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
    sidebar: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('rect', { width: 18, height: 18, x: 3, y: 3, rx: 2, strokeWidth: 1.5 }),
      h('line', { x1: 9, y1: 3, x2: 9, y2: 21, strokeWidth: 1.5 })
    ),
    plus: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('line', { x1: 12, y1: 5, x2: 12, y2: 19, strokeWidth: 1.75, strokeLinecap: 'round' }),
      h('line', { x1: 5, y1: 12, x2: 19, y2: 12, strokeWidth: 1.75, strokeLinecap: 'round' })
    ),
    pin: h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
      h('path', { d: 'M12 17v5', strokeWidth: 1.5, strokeLinecap: 'round' }),
      h('path', { d: 'M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' })
    ),
  };
  return icons[name] || h('svg', { className, fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' },
    h('circle', { cx: 12, cy: 12, r: 10, strokeWidth: 1.5 })
  );
}

// =============================================================================
// CONSTANTS
// =============================================================================
const DEMO_SCENARIOS_BY_DB = {
  college_records: [
    { label: "Section A Tutor", query: "Who is the tutor of section A?" },
    { label: "OS Faculty A", query: "Who is the os faculty of section A?" },
    { label: "AI Dept Count", query: "How many students are in the AI department?" },
    { label: "Data Quality Checks · 0-Row Guard", query: "Show students with attendance above 100%." },
    { label: "Top Attendance", query: "Who has the highest attendance?" },
  ],
  ecommerce_store: [
    { label: "Top 5 Products", query: "What are the top 5 most expensive products?" },
    { label: "Customers A-Z", query: "List all customers in alphabetical order" },
    { label: "Revenue by Status", query: "Total orders and revenue by order status" },
    { label: "Average Price", query: "What is the average price of products?" },
    { label: "Membership Tiers", query: "Customer count by membership tier" },
  ],
  healthcare: [
    { label: "Doctors A-Z", query: "List all doctors in alphabetical order" },
    { label: "Cardiologists", query: "List all doctors in Cardiology department" },
    { label: "Top Experience", query: "List doctors ordered by experience years" },
    { label: "Blood Groups", query: "Show patient count by blood group" },
    { label: "Billing Status", query: "Total billing amount by payment status" },
  ],
  hospital_records: [
    { label: "Top Treatments", query: "What are the top 3 most expensive treatments?" },
    { label: "Patients A-Z", query: "List all patients in alphabetical order" },
    { label: "Doctors & Specs", query: "List all doctors and their specializations" },
    { label: "Admissions", query: "Show patient count by admission status" },
    { label: "Billing & Insurance", query: "Total billing amount and insurance coverage by payment status" },
  ],
  banking_finance: [
    { label: "Top Accounts", query: "What are the top 5 accounts with the highest balance?" },
    { label: "Branches A-Z", query: "List all branches in alphabetical order" },
    { label: "Transaction Volume", query: "Total transaction volume and amount by transaction type" },
    { label: "High Interest Loans", query: "List all loans with interest rate above 7%" },
    { label: "Loan Portfolio", query: "Total loan amount and count by loan status" },
  ],
};
const DEMO_QUESTIONS = DEMO_SCENARIOS_BY_DB.college_records;

const CURATED_PROMPTS = {
  college_records: [
    "Who is the tutor of section A?",
    "How many students are in the AI department?",
    "Who has the highest attendance?",
    "List the tutors who have names starting with A.",
  ],
  ecommerce_store: [
    "List all customers in alphabetical order",
    "What are the top 5 most expensive products?",
    "Total orders and revenue by order status",
    "Customer count by membership tier",
  ],
  healthcare: [
    "List all doctors in alphabetical order",
    "List all doctors in Cardiology department",
    "List doctors ordered by experience years",
    "Show patient count by blood group",
    "Total billing amount by payment status",
  ],
  hospital_records: [
    "List all patients in alphabetical order",
    "List all doctors and their specializations",
    "Show patient count by admission status",
    "Total billing amount and insurance coverage by payment status",
    "What are the top 3 most expensive treatments?",
  ],
  banking_finance: [
    "List all branches in alphabetical order",
    "What are the top 5 accounts with the highest balance?",
    "Total transaction volume and amount by transaction type",
    "Total loan amount and count by loan status",
    "List all loans with interest rate above 7%",
  ],
};

const PAGE_SIZE = 20;

// =============================================================================
// =============================================================================
// EVIDENCE TOOLTIP & MARKDOWN RENDERER
// =============================================================================
function findVerifiedColumn(rawVal, rows, columns) {
  if (!rows || !rows.length || !columns || !columns.length || rawVal === null || rawVal === undefined) return null;
  const str = String(rawVal).trim();
  if (!str) return null;
  const clean = str.replace(/^[*_`"']+|[*_`"']+$/g, '').trim().toLowerCase();
  if (!clean || clean.length === 0) return null;

  // Clean numeric representation: strip ₹, Rs, INR, $, commas, and %
  const cleanNumStr = clean.replace(/^(?:₹|rs\.?|inr|\$|€|£)\s*/i, '').replace(/,/g, '').replace(/%$/, '');
  const isNum = !isNaN(Number(cleanNumStr)) && cleanNumStr !== '';
  const numVal = isNum ? parseFloat(cleanNumStr) : null;

  // Strip honorifics for entity matching: e.g. Mrs. Raashma -> raashma
  const stripHon = (s) => s.replace(/^(?:mr\.|mrs\.|ms\.|dr\.|prof\.)\s*/i, '').trim().toLowerCase();
  const targetStripped = stripHon(clean);

  for (const r of rows) {
    for (const c of columns) {
      const dbVal = r[c];
      if (dbVal === null || dbVal === undefined) continue;
      const dbStr = String(dbVal).trim().toLowerCase();
      const dbStripped = stripHon(dbStr);

      // Exact string match or honorific stripped match
      if (clean === dbStr || (targetStripped && (targetStripped === dbStripped || dbStripped.includes(targetStripped) || targetStripped.includes(dbStripped)))) {
        return c.toUpperCase();
      }

      // Numeric match
      if (numVal !== null) {
        let dbNum = null;
        if (typeof dbVal === 'number') dbNum = dbVal;
        else if (typeof dbVal === 'string') {
          const parsed = parseFloat(dbVal.replace(/^(?:₹|rs\.?|inr|\$|€|£)\s*/i, '').replace(/,/g, ''));
          if (!isNaN(parsed)) dbNum = parsed;
        }
        if (dbNum !== null && Math.abs(dbNum - numVal) < 0.01) {
          return c.toUpperCase();
        }
      }
    }
  }
  return null;
}

function VerifiedToken({ text, column }) {
  return h('span', {
    className: 'verified-token',
    tabIndex:0,title: `Value matched in column ${column}`
  },
    h('span', null, text),
    h('span', { className: 'verified-tooltip' },
      h(Icon, { name: 'shieldCheck', className: 'w-3 h-3 text-[var(--verified)] shrink-0' }),
      h('span', null, `Value matched in column ${column}`)
    )
  );
}

function renderTextWithVerifiedNumbers(text, rows, columns, keyGen) {
  if (!text) return [];
  const numRegex = /((?:₹|Rs\.?|INR|\$)?\s*\b\d+(?:,\d+)*(?:\.\d+)?%?\b)/gi;
  const parts = text.split(numRegex);
  const elements = [];
  for (const part of parts) {
    if (!part) continue;
    if (numRegex.test(part)) {
      numRegex.lastIndex = 0;
      const col = findVerifiedColumn(part, rows, columns);
      if (col) {
        elements.push(h(VerifiedToken, { key: keyGen(), text: part, column: col }));
      } else {
        elements.push(h('span', { key: keyGen() }, part));
      }
    } else {
      elements.push(h('span', { key: keyGen() }, part));
    }
  }
  return elements;
}

function MarkdownEditorial({ text, rows = [], columns = [] }) {
  if (!text) return null;
  const lines = text.split('\n');
  return h('div', { className: 'space-y-1.5 text-[var(--text-primary)] font-normal leading-relaxed' },
    lines.map((line, lIdx) => {
      if (!line.trim()) return h('div', { key: lIdx, className: 'h-1' });
      const elements = [];
      let remaining = line;
      let key = 0;
      const nextKey = () => key++;
      while (remaining.length > 0) {
        const boldMatch = remaining.match(/\*\*(.*?)\*\*/);
        const codeMatch = remaining.match(/`(.*?)`/);
        let firstMatch = null;
        let matchType = null;
        if (boldMatch && (!codeMatch || boldMatch.index < codeMatch.index)) {
          firstMatch = boldMatch; matchType = 'bold';
        } else if (codeMatch) {
          firstMatch = codeMatch; matchType = 'code';
        }
        if (firstMatch) {
          const before = remaining.slice(0, firstMatch.index);
          if (before) elements.push(...renderTextWithVerifiedNumbers(before, rows, columns, nextKey));
          if (matchType === 'bold') {
            const boldCol = findVerifiedColumn(firstMatch[1], rows, columns);
            if (boldCol) {
              elements.push(h(VerifiedToken, { key: nextKey(), text: firstMatch[1], column: boldCol }));
            } else {
              elements.push(h('strong', { key: nextKey(), className: 'font-semibold text-[var(--text-primary)]' }, firstMatch[1]));
            }
          } else if (matchType === 'code') {
            elements.push(h('code', { key: nextKey(), className: 'bg-[var(--bg-surface-soft)] px-1.5 py-0.5 rounded text-[var(--champagne)] font-mono text-xs border border-[var(--border-subtle)]' }, firstMatch[1]));
          }
          remaining = remaining.slice(firstMatch.index + firstMatch[0].length);
        } else {
          elements.push(...renderTextWithVerifiedNumbers(remaining, rows, columns, nextKey));
          break;
        }
      }
      return h('div', { key: lIdx }, elements);
    })
  );
}

// =============================================================================
// VERIFICATION BADGE — compact, single instance
// =============================================================================
function VerificationBadge({ verification, security }) {
  if (!verification) return null;
  const { status, reliability_score, reason, grounded } = verification;

  let badgeClass = status==='VERIFIED'?'badge-verified-luxury':'badge-warning-luxury';
  let icon = 'shieldCheck';
  if (status === 'MOSTLY VERIFIED') { badgeClass = 'badge-mostly-verified-luxury'; icon = 'shieldCheck'; }
  else if (status === 'NEEDS REVIEW') { badgeClass = 'badge-warning-luxury'; icon = 'alertTriangle'; }
  else if (status === 'UNVERIFIED') { badgeClass = 'badge-danger-luxury'; icon = 'shieldAlert'; }

  const scoreColor = reliability_score >= 90
    ? 'text-[var(--verified)]'
    : reliability_score >= 70
    ? 'text-[var(--champagne)]'
    : 'text-[var(--danger)]';

  return h('div', { className: 'space-y-2' },
    h('div', { className: 'flex flex-wrap items-center gap-2' },
      h('div', { className: `inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-bold ${badgeClass}` },
        h(Icon, { name: icon, className: 'w-3.5 h-3.5' }),
        h('span', null, status)
      ),
      h('div', { className: 'flex items-center space-x-1 px-2.5 py-1 rounded-lg bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)]' },
        h('span', { className: `text-xs font-bold font-mono ${scoreColor}` }, `Rule score ${reliability_score}/100`)
      ),
      security?.status === 'SAFE' && h('div', { className: 'flex items-center space-x-1.5 px-2.5 py-1 rounded-lg bg-[var(--verified-bg)] border border-[var(--verified-border)]' },
        h('span', { className: 'w-1.5 h-1.5 rounded-full bg-[var(--verified)]' }),
        h('span', { className: 'text-[10px] font-mono font-bold text-[var(--verified)] uppercase' }, 'READ-ONLY')
      )
    ),
    reason && h('p', { className: 'text-xs text-[var(--text-secondary)] leading-relaxed pl-1' }, reason)
  );
}

// =============================================================================
// DATA TABLE — bordered, sticky header, paginated, searchable
// =============================================================================
function formatTableCell(col, val) {
  if (val === null || val === undefined) return h('span', { className: 'text-[var(--text-muted)] italic' }, 'NULL');
  const c = col.toLowerCase();
  const isMonetary = (
    c.includes('price') || c.includes('amount') || c.includes('salary') ||
    c.includes('budget') || c.includes('balance') || c.includes('fee') ||
    c.includes('cost') || c.includes('revenue') || c.includes('bill') ||
    c.includes('loan') || c.includes('spent') || c.includes('volume')
  ) && !c.includes('count') && !c.includes('id') && !c.includes('pct') && !c.includes('percentage') && !c.includes('rate');

  if (isMonetary && (typeof val === 'number' || (!isNaN(val) && val !== ''))) {
    const num = Number(val);
    const formatted = Number.isInteger(num) ? num.toLocaleString('en-IN') : num.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return `₹${formatted}`;
  }
  return String(val);
}

function _cellMatchesProof(val, col, proof) {
  if (!proof || val === null || val === undefined) return false;
  const cellStr = String(val).trim().toLowerCase();
  if (!cellStr) return false;

  const targets = [];
  if (proof.entity) targets.push(String(proof.entity).trim().toLowerCase());
  if (proof.dbValue !== undefined && proof.dbValue !== null && proof.dbValue !== '') {
    targets.push(String(proof.dbValue).trim().toLowerCase());
  }
  if (proof.correctedValue !== undefined && proof.correctedValue !== null && proof.correctedValue !== '') {
    targets.push(String(proof.correctedValue).trim().toLowerCase());
  }
  if (proof.claimText) {
    const nums = String(proof.claimText).match(/\b\d+(?:\.\d+)?\b/g) || [];
    for (const n of nums) targets.push(n.toLowerCase());
  }

  for (const t of targets) {
    if (!t) continue;
    if (cellStr === t) return true;
    if (!isNaN(Number(cellStr)) && !isNaN(Number(t)) && Math.abs(Number(cellStr) - Number(t)) < 0.01) return true;
    if (t.length >= 3 && isNaN(Number(t)) && cellStr.includes(t)) return true;
  }
  return false;
}

function DataTable({ columns, rows, highlightFirst = false, activeProofClaim = null }) {
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  // Reset page when rows/search change
  useEffect(() => { setPage(1); }, [rows, search]);

  const filtered = useMemo(() => {
    if (!search) return rows;
    const q = search.toLowerCase();
    return rows.filter(row =>
      Object.values(row).some(v => String(v ?? '').toLowerCase().includes(q))
    );
  }, [rows, search]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const paged = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return h('div', { className: 'space-y-2' },

    // Search + meta row
    h('div', { className: 'flex flex-wrap items-center justify-between gap-2' },
      h('div', { className: 'relative' },
        h('div', { className: 'absolute inset-y-0 left-2.5 flex items-center pointer-events-none' },
          h(Icon, { name: 'search', className: 'w-3.5 h-3.5 text-[var(--text-muted)]' })
        ),
        h('input', {
          id: 'table-search',
          type: 'text',
          placeholder: 'Search records...',
          value: search,
          onChange: (e) => setSearch(e.target.value),
          className: 'pl-7 pr-3 py-1.5 bg-[var(--bg-surface)] border border-[var(--border-subtle)] rounded-lg text-xs text-[var(--text-primary)] placeholder-[var(--text-muted)] outline-none focus:border-[var(--champagne)] w-44 sm:w-56 font-medium transition'
        })
      ),
      h('span', { className: 'text-[11px] font-mono text-[var(--text-muted)]' },
        search
          ? `${filtered.length} of ${rows.length} rows`
          : `${rows.length} row${rows.length !== 1 ? 's' : ''}`
      )
    ),

    // Table container
    h('div', { className: 'rounded-xl border border-[var(--border-medium)] overflow-hidden shadow-inner' },
      h('div', { className: 'result-table-container' },
        h('table', { className: 'result-data-table min-w-full text-left text-xs font-mono' },
          h('thead', null,
            h('tr', null,
              columns.map((col, idx) =>
                h('th', {
                  key: idx,
                  className: 'px-4 py-2.5 font-semibold text-[var(--text-secondary)] uppercase tracking-wider whitespace-nowrap text-[10px]',
                  style: {
                    borderRight: idx < columns.length - 1 ? '1px solid var(--border-subtle)' : 'none',
                    minWidth: '110px'
                  }
                }, col.replace(/_/g, ' '))
              )
            )
          ),
          h('tbody', { className: 'bg-[var(--bg-surface)]' },
            paged.length === 0
              ? h('tr', null,
                  h('td', { colSpan: columns.length, className: 'px-4 py-8 text-center text-[var(--text-muted)] font-sans' },
                    search ? 'No records match your search.' : 'No data returned.'
                  )
                )
              : paged.map((row, rIdx) => {
                  const isFirst = rIdx === 0 && (page === 1) && highlightFirst;
                  const cellMatches = columns.map(col => _cellMatchesProof(row[col], col, activeProofClaim));
                  const rowHasProof = activeProofClaim && cellMatches.some(Boolean);
                  const isContradicted = activeProofClaim?.verdict === 'CONTRADICTED';
                  const rowProofClass = rowHasProof
                    ? (isContradicted ? 'row-proof-contradicted' : 'row-proof-supported')
                    : (isFirst ? 'row-evidence-highlight' : '');
                  return h('tr', {
                    key: `${rIdx}-${activeProofClaim ? activeProofClaim.idx : 'none'}`,
                    className: `transition-colors ${rowProofClass}`
                  },
                    columns.map((col, cIdx) => {
                      const isProofCell = rowHasProof && cellMatches[cIdx];
                      const cellProofClass = isProofCell
                        ? (isContradicted ? 'cell-proof-contradicted' : 'cell-proof-supported')
                        : '';
                      return h('td', {
                        key: cIdx,
                        className: `px-4 py-2.5 text-[var(--text-primary)] whitespace-nowrap font-medium ${cellProofClass}`,
                        style: {
                          borderRight: cIdx < columns.length - 1 ? '1px solid var(--border-subtle)' : 'none',
                          minWidth: '110px'
                        }
                      },
                        row[col] !== null && row[col] !== undefined
                          ? formatTableCell(col, row[col])
                          : h('span', { className: 'text-[var(--text-muted)] italic' }, 'NULL')
                      );
                    })
                  );
                })
          )
        )
      )
    ),

    // Pagination
    totalPages > 1 && h('div', { className: 'flex items-center justify-between pt-1' },
      h('button', {
        onClick: () => setPage(p => Math.max(1, p - 1)),
        disabled: page === 1,
        className: 'flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold btn-ghost-luxury disabled:opacity-40 disabled:cursor-not-allowed'
      },
        h(Icon, { name: 'chevronLeft', className: 'w-3.5 h-3.5' }),
        h('span', null, 'Prev')
      ),
      h('div', { className: 'flex items-center space-x-1' },
        Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
          let pg = i + 1;
          if (totalPages > 5) {
            if (page <= 3) pg = i + 1;
            else if (page >= totalPages - 2) pg = totalPages - 4 + i;
            else pg = page - 2 + i;
          }
          return h('button', {
            key: pg,
            onClick: () => setPage(pg),
            className: `w-7 h-7 rounded text-xs font-mono font-semibold transition ${
              page === pg
                ? 'bg-[var(--champagne)] text-[#0F172A]'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] bg-[var(--bg-surface-soft)]'
            }`
          }, pg);
        })
      ),
      h('button', {
        onClick: () => setPage(p => Math.min(totalPages, p + 1)),
        disabled: page === totalPages,
        className: 'flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold btn-ghost-luxury disabled:opacity-40 disabled:cursor-not-allowed'
      },
        h('span', null, 'Next'),
        h(Icon, { name: 'chevronRight', className: 'w-3.5 h-3.5' })
      )
    )
  );
}

// =============================================================================
// TRUST PIPELINE — compact collapsible
// =============================================================================
function TrustPipelineDrawer({ trustPipeline, isOpen, onToggle }) {
  if (!trustPipeline || trustPipeline.length === 0) return null;
  const allPassed = trustPipeline.every(s => tone(s.status)==='pass');
  return h('div', { className: 'rounded-xl border border-[var(--border-subtle)] overflow-hidden' },
    h('button', {
      onClick: onToggle,
      className: 'w-full px-4 py-2.5 flex items-center justify-between bg-[var(--bg-surface)] hover:bg-[var(--bg-surface-soft)] transition text-left'
    },
      h('div', { className: 'flex items-center space-x-2' },
        h(Icon, { name: 'shieldCheck', className: 'w-3.5 h-3.5 text-[var(--champagne)]' }),
        h('span', { className: 'text-xs font-semibold text-[var(--text-primary)]' }, 'Trust Pipeline'),
        h('span', { className: `text-[10px] font-mono px-2 py-0.5 rounded font-bold ${allPassed ? 'text-[var(--verified)] bg-[var(--verified-bg)]' : 'text-[var(--warning)] bg-[var(--warning-bg)]'}` },
          `${trustPipeline.length} checks`
        )
      ),
      h(Icon, { name: isOpen ? 'chevronDown' : 'chevronRight', className: 'w-3.5 h-3.5 text-[var(--text-muted)]' })
    ),
    isOpen && h('div', { className: 'px-4 py-3 bg-[var(--bg-surface-soft)] border-t border-[var(--border-subtle)] space-y-1.5' },
      trustPipeline.map((step, i) => {
        const ok = ['SUCCESS', 'PASSED', 'VERIFIED', 'SAFE'].includes(step.status);
        const skipped = ['SKIPPED', 'UNAVAILABLE'].includes(step.status);
        const caution = ['WARNING', 'INCONCLUSIVE', 'CLARIFICATION_REQUIRED', 'NEEDS REVIEW'].includes(step.status);
        const color = skipped ? 'text-[var(--text-muted)]' : caution ? 'text-[var(--warning)]' : ok?'text-[var(--verified)]':'text-[var(--danger)]';
        return h('div', { key: i, className: 'flex items-start space-x-2.5 text-xs' },
          h('div', { className: `mt-0.5 w-4 h-4 rounded-full flex items-center justify-center shrink-0 text-[9px] font-bold ${color}` },
            ok ? '✓' : skipped ? '–' : '!'
          ),
          h('div', { className: 'flex-1 min-w-0' },
            h('div', { className: 'flex items-center space-x-2' },
              h('span', { className: 'font-semibold text-[var(--text-primary)]' }, step.name),
              h('span', { className: `text-[9px] font-mono font-bold px-1.5 py-0.5 rounded ${color}` }, step.status)
            ),
            h('p', { className: 'text-[var(--text-muted)] text-[11px] leading-relaxed truncate' }, step.description)
          )
        );
      })
    )
  );
}

// =============================================================================
// SQL DRAWER — collapsible
// =============================================================================
function SQLDrawer({ sql, intent, executionTimeMs, isOpen, onToggle, showToast }) {
  if (!sql) return null;
  return h('div', { className: 'rounded-xl border border-[var(--border-subtle)] overflow-hidden' },
    h('button', {
      onClick: onToggle,
      className: 'w-full px-4 py-2.5 flex items-center justify-between bg-[var(--bg-surface)] hover:bg-[var(--bg-surface-soft)] transition text-left'
    },
      h('div', { className: 'flex items-center space-x-2' },
        h(Icon, { name: 'code', className: 'w-3.5 h-3.5 text-[var(--champagne)]' }),
        h('span', { className: 'text-xs font-semibold text-[var(--text-primary)]' }, 'Generated SQL'),
        h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)]' }, `${executionTimeMs}ms`)
      ),
      h(Icon, { name: isOpen ? 'chevronDown' : 'chevronRight', className: 'w-3.5 h-3.5 text-[var(--text-muted)]' })
    ),
    isOpen && h('div', { className: 'px-4 py-3 bg-[var(--bg-surface-soft)] border-t border-[var(--border-subtle)] space-y-3' },
      h('div', { className: 'flex items-center justify-between' },
        h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, `Intent: ${intent || 'Data Retrieval'}`),
        h('button', {
          onClick: () => { navigator.clipboard.writeText(sql); showToast('SQL copied.'); },
          className: 'flex items-center space-x-1.5 text-[10px] font-mono text-[var(--champagne)] hover:underline'
        },
          h(Icon, { name: 'copy', className: 'w-3 h-3' }),
          h('span', null, 'Copy')
        )
      ),
      h('pre', { className: 'sql-luxury-box p-3.5 text-xs font-mono overflow-x-auto leading-relaxed text-[var(--champagne)] rounded-xl' }, sql)
    )
  );
}

// =============================================================================
// VERIFICATION CLAIMS DRAWER — collapsible verification detail
// =============================================================================
const semanticCases = [
  ['Missing status filter', 'ecommerce_store', 'Show completed orders', 'SELECT * FROM orders'],
  ['Precision loss after AVG', 'ecommerce_store', 'Average price of products', 'SELECT ROUND(AVG(price), 0) FROM products'],
  ['Wrong aggregation', 'ecommerce_store', 'Average price of products', 'SELECT SUM(price) FROM products'],
  ['Incorrect boundary', 'college_records', 'Show students with CGPA above 8', 'SELECT * FROM students WHERE cgpa >= 8'],
  ['Wrong direction', 'college_records', 'Top 5 students by CGPA', 'SELECT name, cgpa FROM students ORDER BY cgpa ASC LIMIT 5'],
  ['Wrong limit', 'college_records', 'Top 5 students by CGPA', 'SELECT name, cgpa FROM students ORDER BY cgpa DESC LIMIT 2'],
  ['Unsupported extra condition', 'ecommerce_store', 'Show orders', "SELECT * FROM orders WHERE status = 'Pending'"],
  ['Ambiguous intent', 'college_records', 'Show the best students', 'SELECT name, cgpa FROM students ORDER BY cgpa DESC LIMIT 5']
];

function CounterfactualPanel({ result }) {
  if (!result) return null;
  const failed = result.status === 'COUNTEREXAMPLE';
  const color = failed ? 'text-[var(--danger)]' : result.status === 'PASSED'
    ? 'text-[var(--verified)]' : result.status === 'SKIPPED' ? 'text-[var(--text-muted)]' : 'text-[var(--warning)]';
  return h('details', {open: failed, className:'pt-2 border-t border-[var(--border-subtle)] space-y-2'},
    h('summary', {className:'cursor-pointer font-semibold '+color},
      'Counterfactual tests · '+result.status+' · '+result.executed+(result.executed===1?' run':' runs')),
    h('p',null,result.reason),
    h('p',{className:'text-[var(--text-muted)]'},'Isolated synthetic SQLite · '+result.latency_ms+' ms · finite tests only'),
    result.tests.map(t=>h('div',{key:t.world,className:'space-y-1'},
      h('strong', {className:t.status==='PASS'?'text-[var(--verified)]':'text-[var(--danger)]'},t.world+' · '+t.status),
      h('p',null,'Rows expected '+t.expected_count+' · observed '+t.observed_count),
      t.witness && h('div',{className:'box'},
        h('div',{className:'split'},['expected','observed'].map(k=>h('div',{key:k},k.toUpperCase(),h('pre',null,JSON.stringify(t.witness[k]))))),
        diagnostic('Synthetic inputs','Inspect rows',t.witness.synthetic_inputs??t.synthetic_inputs)))));
}

function AutoHealPanel({data,studio=false}) {
  const status = data.repair_status;
  if (!status || status === 'SKIPPED' || status === 'NOT_REQUIRED') return null;
  const accepted = status === 'REPAIRED';
  const color = accepted ? 'text-[var(--verified)]' :
    ['TIMEOUT','REPAIR_FAILED'].includes(status) ? 'text-[var(--danger)]' : 'text-[var(--text-muted)]';
  const sql = (title, text) => h('div',{className:'min-w-0'},
    h('strong',null,title), h('pre',{className:'whitespace-pre-wrap break-all bg-[var(--bg-surface-soft)] rounded p-2 mt-1'},text));
  return h('details',{open:true,className:'rounded-xl border border-[var(--border-subtle)] p-3 space-y-2'},
    h('summary',{className:'cursor-pointer font-semibold '+color},
      'AutoHeal · '+status.replaceAll('_',' ')+' · '+data.total_repair_latency+' ms'),
    h('p',null,data.repair_reason),
    data.original_semantic_audit?.checks.filter(s=>s.status==='FAIL').map(s=>
      h('p',{key:s.id,className:'text-[var(--danger)]'},s.name+' · '+s.explanation)),
    !studio&&data.original_counterfactual?.status==='COUNTEREXAMPLE' &&
      h(CounterfactualPanel,{result:data.original_counterfactual}),
    h('div',{className:'diff-panes grid gap-2 grid-cols-1 sm:grid-cols-2'},
      sql('Original SQL',data.original_sql), sql(accepted?'Accepted SQL':'Final SQL (unrepaired)',data.final_sql)),
    data.repair_trace.map(a=>h('div',{key:a.number,className:'border-t border-[var(--border-subtle)] pt-2 space-y-2'},
      h('strong',null,'Attempt '+a.number+' · '+a.strategy+' · '+a.latency_ms+' ms'),
      a.changes.map((change,i)=>h('div',{key:i,className:'break-all'},
        h('div',null,change.rule),
        h('del',{className:'text-[var(--danger)]'},change.before || 'Missing'),
        ' → ',h('ins',{className:'text-[var(--verified)]'},change.after || 'Removed'))),
      !a.accepted && sql('Rejected proposal',a.proposed_sql),
      h('p',null,'Security '+a.security+' · Semantics '+(a.semantic_audit?.verdict || 'SKIPPED')+
        ' · Synthetic '+(a.counterfactual?.status || 'SKIPPED')),
      a.resolved != null && h('p',null,a.resolved?'Original counterexample resolved':'Original counterexample unresolved'),
      h('p',{className:a.accepted?'text-[var(--verified)]':'text-[var(--danger)]'},a.reason))));
}

function IntentPanel({ data }) {
  const c = data.intent_contract;
  if (!c) return null;
  const tone = state => ({
    PASS: 'text-[var(--verified)]', ALIGNED: 'text-[var(--verified)]',
    FAIL: 'text-[var(--danger)]', MISMATCH: 'text-[var(--danger)]',
    SKIPPED: 'text-[var(--text-muted)]', UNAVAILABLE: 'text-[var(--text-muted)]'
  }[state] || 'text-[var(--warning)]');
  const fields = [
    ['Entities / tables', c.tables.join(', ')], ['Attributes', c.attributes.join(', ')],
    ['Metric', c.metric], ['Aggregation', c.aggregation], ['Group by', c.grouping.join(', ')],
    ['Filters', c.filters.map(f => [f.column, f.operator, f.value].join(' ')).join(' AND ')],
    ['Ordering', [c.sort,c.direction].filter(Boolean).join(' ')], ['Requested limit', c.limit],
    ['Shape', c.shape + (c.distinct ? ' · distinct' : '')], ['Inferred', c.inferred.join(', ')],
    ['Ambiguities', c.ambiguities.join(' ')], ['Unresolved', c.unresolved.join(' ')]
  ];
  return h('section', {className:'rounded-xl border border-[var(--border-subtle)] p-3 space-y-2 text-xs break-words min-w-0'},
    h('div',{className:'flex flex-wrap justify-between gap-2 font-semibold'},
      'Static semantic audit', h('span',{className:tone(data.semantic_verdict)}, data.semantic_verdict.replaceAll('_',' '))),
    data.counterfactual?.status === 'COUNTEREXAMPLE' && h('p',{className:'text-[var(--danger)]'},'Synthetic data exposed a discrepancy. Verification blocked.'),
    data.semantic_verdict !== 'ALIGNED' && h('p',{className:tone(data.semantic_verdict)},
      data.clarification_question || 'SQL intent is unverified. Any rows and claim receipts describe only the candidate result.'),
    h(AutoHealPanel,{data}),
    h(CounterfactualPanel,{result:data.counterfactual}),
    h('details',null,h('summary',{className:'cursor-pointer'}, c.method+' · '+(c.complete?'Complete':'Incomplete')+' contract'),
      h('p',{className:'my-2'},c.question),
      h('dl',{className:'grid grid-cols-1 sm:grid-cols-2 gap-2'},
        fields.map(([key,val])=>h('div',{key},h('dt',{className:'text-[var(--text-muted)]'},key),h('dd',null,val ?? '—'))))),
    h('details',{open:data.semantic_verdict!=='ALIGNED'},
      h('summary',{className:'cursor-pointer font-semibold'},'Semantic SQL Audit · '+data.semantic_audit.latency_ms+' ms'),
      data.semantic_checks.map(s=>h('div',{key:s.id,className:'py-2 border-b border-[var(--border-subtle)] space-y-1'},
        h('strong',{className:tone(s.status)},s.status+' · '+s.name),
        h('div',null,'Expected '+s.expected+' · Observed '+s.observed),
        h('p',null,s.explanation),
        s.fragment && h('code',{className:'block whitespace-pre-wrap break-all text-[var(--text-muted)]'},s.fragment)))));
}

function VerificationDetailDrawer({ verification, isOpen, onToggle }) {
  if (!verification) return null;
  const { claims_breakdown, checks, evidence, hallucination_risk_pct, hallucination_risk_level } = verification;
  const hasClaims = claims_breakdown && claims_breakdown.length > 0;
  const hasChecks = checks && Object.keys(checks).length > 0;
  const hasEvidence = evidence && evidence.length > 0;

  return h('div', { className: 'rounded-xl border border-[var(--border-subtle)] overflow-hidden' },
    h('button', {
      onClick: onToggle,
      className: 'w-full px-4 py-2.5 flex items-center justify-between bg-[var(--bg-surface)] hover:bg-[var(--bg-surface-soft)] transition text-left'
    },
      h('div', { className: 'flex items-center space-x-2' },
        h(Icon, { name: 'shieldZap', className: 'w-3.5 h-3.5 text-[var(--champagne)]' }),
        h('span', { className: 'text-xs font-semibold text-[var(--text-primary)]' }, 'Verification Detail'),
        hallucination_risk_pct !== undefined && h('span', {
          className: `text-[10px] font-mono px-2 py-0.5 rounded font-bold ${hallucination_risk_pct > 30 ? 'text-[var(--danger)] bg-[var(--danger-bg)]' : 'text-[var(--verified)] bg-[var(--verified-bg)]'}`
        }, `Risk heuristic ${hallucination_risk_pct}/100`)
      ),
      h(Icon, { name: isOpen ? 'chevronDown' : 'chevronRight', className: 'w-3.5 h-3.5 text-[var(--text-muted)]' })
    ),
    isOpen && h('div', { className: 'px-4 py-3 bg-[var(--bg-surface-soft)] border-t border-[var(--border-subtle)] space-y-4' },

      // Evidence snippets
      hasEvidence && h('div', { className: 'space-y-2' },
        h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'DB Evidence Snippets'),
        h('div', { className: 'flex flex-wrap gap-1.5' },
          evidence.map((ev, i) =>
            h('div', { key: i, className: 'bg-[var(--bg-surface)] border border-[var(--border-subtle)] px-2.5 py-1.5 rounded-lg text-[11px] font-mono flex items-center space-x-1.5' },
              h('span', { className: 'w-1.5 h-1.5 rounded-full bg-[var(--champagne)] shrink-0' }),
              h('span', { className: 'text-[var(--text-secondary)]' }, ev)
            )
          )
        )
      ),

      // Claims breakdown
      hasClaims && h('div', { className: 'space-y-2' },
        h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, `Statement Analysis — ${claims_breakdown.length} claims`),
        h('div', { className: 'space-y-1.5' },
          claims_breakdown.map((c, idx) => {
            const ok = c.status === 'GROUNDED';
            return h('div', {
              key: idx,
              className: `p-2.5 rounded-xl border flex items-center justify-between text-xs gap-2 ${ok ? 'bg-[var(--verified-bg)] border-[var(--verified-border)]' : 'bg-[var(--danger-bg)] border-[var(--danger-border)]'}`
            },
              h('div', { className: 'flex items-center space-x-2 min-w-0' },
                h('span', { className: `w-1.5 h-1.5 rounded-full shrink-0 ${ok ? 'bg-[var(--verified)]' : 'bg-[var(--danger)]'}` }),
                h('span', { className: 'font-medium text-[var(--text-primary)] truncate' }, `"${c.claim}"`)
              ),
              h('span', { className: `text-[10px] font-mono font-bold px-2 py-0.5 rounded shrink-0 ${ok ? 'bg-[var(--verified)] text-white' : 'bg-[var(--danger)] text-white'}` }, c.status)
            );
          })
        )
      ),

      // Sub-checks grid
      hasChecks && h('div', { className: 'space-y-2' },
        h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Grounding Checks'),
        h('div', { className: 'grid grid-cols-2 gap-2' },
          [
            { key: "intent_alignment", label: "Intent Alignment" },
            { key: "row_attribution", label: "Claim Attribution" },
            { key: "semantic_verification", label: "Semantic Review" },
            { key: "numeric_consistency", label: "Numeric Consistency" },
            { key: "entity_consistency", label: "Entity Match" },
            { key: "claim_grounding", label: "Superlative Filter" },
            { key: "aggregate_consistency", label: "Aggregation Check" }
          ].map(chk => {
            const item = checks[chk.key];
            const status = item?.status ?? (item?.passed == null ? 'SKIPPED' : item.passed ? 'PASSED' : 'FAILED');
            const passed = status === 'PASSED';
            return h('div', { key: chk.key, className: 'p-2 rounded-lg bg-[var(--bg-surface)] border border-[var(--border-subtle)] flex items-center justify-between' },
              h('span', { className: 'text-[var(--text-secondary)] text-[10px] font-medium truncate mr-2' }, chk.label),
              h('span', { className: `text-[9px] font-mono font-bold px-1.5 py-0.5 rounded ${['SKIPPED', 'UNAVAILABLE'].includes(status) ? 'text-[var(--text-muted)]' : passed ? 'text-[var(--verified)] bg-[var(--verified-bg)]' : 'text-[var(--danger)] bg-[var(--danger-bg)]'}` },
                status
              )
            );
          })
        )
      )
    )
  );
}

// =============================================================================
// CLAIM RECEIPTS — per-claim verification receipts under the answer card
// =============================================================================
function AggregateEvidence({stages}) {
  const run = stages.execution
  const data = run.aggregate
  if (!data) return null
  const generated = stages.candidate.original_sql
  return h('section',{className:'space-y-2 text-xs break-words'},
    h('strong',null,'Aggregate evidence · '+stages.request.database_id),
    h('p',null,stages.request.question),
    data.tables && h('p',null,'Tables · '+data.tables.join(', ')),
    data.columns?.length>0 && h('p',null,'Columns · '+data.columns.join(', ')),
    data.operations && h('p',null,'Operations · '+data.operations.join(', ')),
    data.filters && h('p',null,'Filters · '+(data.filters.join(' · ') || 'No WHERE or HAVING clause')),
    h('p',null,'Generated SQL'),h('code',{className:'block whitespace-pre-wrap break-all'},generated),
    generated!==run.sql && h('p',null,'Executed SQL · ',h('code',null,run.sql)),
    h('p',null,'Returned result · '+JSON.stringify(run.rows)),
    h('p',null,'Verification applies to the aggregate answer. Individual records are not independently verified.'),
    data.records == null
      ? h('p',null,'Complete source attribution unavailable for this database, query shape or record limit.')
      : h(React.Fragment,null,
          data.calculations.map(c=>h('p',{key:c.column},c.expression+' · '+
            (c.operation==='COUNT' ? c.count+' matching records' :
             !c.count ? 'No non-null values' :
             c.operation==='AVG' ? 'Sum '+c.total+' ÷ '+c.count+' non-null values' :
             'Sum of '+c.count+' non-null values')+' → '+String(c.result))),
          h('details',null,h('summary',{className:'cursor-pointer'},'Matching synthetic records ('+data.records.length+')'),
            h('p',null,'Selected fields from the same read snapshot. Physical storage locations are unknown.'),
            h('code',{className:'block whitespace-pre-wrap break-all'},data.source_sql),
            data.records.map((r,i)=>h('p',{key:i},Object.entries(r).map(([k,v])=>k+' = '+String(v)).join(' · '))))))
}

function ClaimReceipts({ claims, receipt, loading = false, error = null, onRetry = null, onSelectClaim = null, activeClaimIdx = null }) {
  const [expanded, setExpanded] = useState({});

  if (!SHOW_CLAIMS) return null;

  if (loading) {
    return h('div', { className: 'mt-4 rounded-2xl luxury-card p-5 flex items-center space-x-3 animate-entrance' },
      h('div', { className: 'w-6 h-6 rounded-full bg-[var(--champagne-dim)] border border-[var(--champagne-border)] flex items-center justify-center shrink-0' },
        h('span', { className: 'w-2 h-2 rounded-full bg-[var(--champagne)] animate-ping' })
      ),
      h('span', { className: 'text-xs font-medium text-[var(--text-secondary)]' }, 'Verifying claim receipts against database...')
    );
  }

  if (error) {
    return h('div', { className: 'mt-4 rounded-2xl luxury-card p-4 border border-[var(--danger-border)] bg-[var(--danger-bg)] flex items-center justify-between gap-3 animate-entrance' },
      h('div', { className: 'flex items-center space-x-2.5 min-w-0' },
        h(Icon, { name: 'shieldAlert', className: 'w-4 h-4 text-[var(--danger)] shrink-0' }),
        h('span', { className: 'text-xs text-[var(--text-primary)] truncate' }, error)
      ),
      onRetry && h('button', {
        type: 'button',
        onClick: onRetry,
        className: 'btn-ghost-luxury px-2.5 py-1 rounded-lg text-[11px] font-semibold shrink-0'
      }, 'Retry')
    );
  }

  // If "claims" is missing from the response (or empty), hide the section silently
  if (!Array.isArray(claims) || claims.length === 0) return null;

  const normalizeVerdict = (raw) => {
    const v = String(raw || 'UNVERIFIABLE').toUpperCase();
    if (v === 'SUPPORTED' || v === 'GROUNDED') return 'SUPPORTED';
    if (v === 'CONTRADICTED' || v === 'HALLUCINATED') return 'CONTRADICTED';
    return 'UNVERIFIABLE';
  };

  const verdictBadgeStyle = (verdict) => {
    if (verdict === 'SUPPORTED') return 'badge-verified-luxury';
    if (verdict === 'CONTRADICTED') return 'badge-danger-luxury';
    return 'badge-warning-luxury';
  };

  let signedStages
  if (receipt?.payload && Object.values(expanded).some(Boolean)) {
    try {
      signedStages = Object.fromEntries(JSON.parse(receipt.payload).chain.map(s=>[s.stage,s.data]))
    } catch {
      // Older saved claims may have no readable receipt.
    }
  }
  const toggleClaim = (idx) => setExpanded(prev => ({ ...prev, [idx]: !prev[idx] }));

  return h('div', { className: 'mt-4 rounded-2xl luxury-card overflow-hidden border border-[var(--border-subtle)] animate-entrance' },
    h('div', { className: 'px-5 py-3 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--bg-surface-soft)]' },
      h('div', { className: 'flex items-center space-x-2' },
        h('span', { className: 'text-[10px] font-mono tracking-widest text-[var(--champagne)] uppercase font-semibold' }, 'CLAIM RECEIPTS'),
        h('span', { className: 'text-[10px] font-mono bg-[var(--bg-surface)] text-[var(--text-secondary)] border border-[var(--border-subtle)] px-2 py-0.5 rounded font-semibold' },
          `${claims.length} claim${claims.length !== 1 ? 's' : ''}`
        )
      ),
      h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)]' }, 'Inspect evidence')
    ),
    h('div', { className: 'divide-y divide-[var(--border-subtle)]' },
      claims.map((c, idx) => {
        const verdict = normalizeVerdict(c.verdict || c.status);
        const claimText = c.claim_text || c.claim || c.text || c.statement || '';
        const reasonText = c.reason || c.explanation || c.flag || '';
        const receiptSql = c.receipt_sql || c.sql || '';
        const dbValue = c.database_value ?? c.db_value ?? c.actual_value ?? c.value;
        const correctedValue = c.corrected_value ?? c.correction ?? c.expected_value ?? (verdict === 'CONTRADICTED' ? dbValue : undefined);
        const table = c.table || c.evidence?.table;
        const column = c.column || c.evidence?.column;
        const entity = c.entity || c.evidence?.entity;
        const rawCaveats = c.caveats ?? c.evidence?.caveats;
        const caveats = Array.isArray(rawCaveats) ? rawCaveats : (rawCaveats ? [rawCaveats] : []);
        const isOpen = !!expanded[idx];
        const isSelected = activeClaimIdx === idx;

        return h('div', { key: idx, className: isSelected ? 'bg-[rgba(226,194,117,0.05)]' : '' },
          h('button', {
            type: 'button',
            onClick: () => {
              toggleClaim(idx);
              if (onSelectClaim) onSelectClaim(c, verdict, idx);
            },
            className: `w-full text-left px-5 py-3.5 hover:bg-[var(--bg-surface-soft)] border-l-2 ${isSelected ? 'border-l-[var(--champagne)]' : 'border-transparent hover:border-l-[var(--champagne)]'} transition flex items-start justify-between gap-3`
          },
            h('div', { className: 'space-y-1.5 min-w-0 flex-1' },
              h('div', { className: 'flex flex-wrap items-center gap-2' },
                h('span', { className: `inline-flex items-center px-2.5 py-0.5 rounded-lg text-[10px] font-mono font-bold uppercase shrink-0 ${verdictBadgeStyle(verdict)}` }, verdict),
                h('span', { className: 'text-sm font-medium text-[var(--text-primary)] leading-snug' }, claimText.replaceAll('**',''))
              ),
              (reasonText || (dbValue !== undefined && dbValue !== null && dbValue !== '') || (verdict === 'CONTRADICTED' && correctedValue !== undefined && correctedValue !== null && correctedValue !== '')) &&
                h('div', { className: 'flex flex-wrap items-center gap-2 text-xs pl-0.5' },
                  reasonText && h('span', { className: 'text-[var(--text-secondary)]' }, reasonText),
                  dbValue !== undefined && dbValue !== null && dbValue !== '' &&
                    h('span', { className: 'font-mono text-[11px] bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] text-[var(--text-primary)] px-2 py-0.5 rounded' },
                      `DB: ${String(dbValue)}`
                    ),
                  verdict === 'CONTRADICTED' && correctedValue !== undefined && correctedValue !== null && correctedValue !== '' &&
                    h('span', { className: 'font-mono text-[11px] badge-verified-luxury px-2 py-0.5 rounded font-semibold' },
                      `Corrected: ${String(correctedValue)}`
                    )
                )
            ),
            h(Icon, { name: isOpen ? 'chevronDown' : 'chevronRight', className: 'w-4 h-4 text-[var(--text-muted)] shrink-0 mt-1' })
          ),
          isOpen && h('div', { className: 'px-5 pb-4 pt-3 bg-[var(--bg-surface-soft)] border-t border-[var(--border-subtle)] space-y-3' },
            h('div', { className: 'grid grid-cols-1 sm:grid-cols-3 gap-2' },
              [
                { label: 'Table', value: table },
                { label: 'Column', value: column },
                { label: 'Entity', value: entity },
              ].map(item =>
                h('div', { key: item.label, className: 'p-2.5 rounded-lg bg-[var(--bg-surface)] border border-[var(--border-subtle)]' },
                  h('span', { className: 'block text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, item.label),
                  h('span', { className: 'block text-xs font-mono text-[var(--text-primary)] mt-0.5 break-words' },
                    item.value !== undefined && item.value !== null && item.value !== '' ? String(item.value) : '—'
                  )
                )
              )
            ),
            signedStages && h(AggregateEvidence,{stages:signedStages}),
            caveats.length > 0 && h('div', { className: 'rounded-xl p-3 bg-[var(--warning-bg)] border border-[var(--warning-border)] space-y-1.5' },
              h('div', { className: 'flex items-center space-x-1.5 text-[var(--warning)]' },
                h(Icon, { name: 'alertTriangle', className: 'w-3.5 h-3.5 shrink-0' }),
                h('span', { className: 'text-[10px] font-mono font-bold uppercase tracking-wider' }, 'Caveats')
              ),
              h('ul', { className: 'list-disc list-inside space-y-1 text-xs text-[var(--text-primary)]' },
                caveats.map((cav, cIdx) => h('li', { key: cIdx }, typeof cav === 'string' ? cav : JSON.stringify(cav)))
              )
            ),
            receiptSql && h('div', { className: 'rounded-lg p-2.5 bg-[var(--bg-surface)] border border-[var(--border-subtle)]' },
              h('span', { className: 'block text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold mb-1' }, 'Receipt SQL'),
              h('pre', { className: 'text-[11px] font-mono text-[var(--champagne)] whitespace-pre-wrap break-all' }, receiptSql)
            )
          )
        );
      })
    )
  );
}

// =============================================================================
// RESULT PANEL — the most important component
// =============================================================================
function saveEvidenceFile(value, filename) {
  if(value.payload&&!confirm('This signed file includes readable questions, SQL and result data. Save only in a trusted location. Continue?'))return;
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], {type:'application/json'}));
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function EvidenceDNA({receipt,expanded=false}) {
  const [feedback, setFeedback] = useState(null);
  const [busy, setBusy] = useState(false);
  const [identity,setIdentity]=useState('Key scope unavailable')
  const [inspecting,inspectOpen]=useState(expanded)
  useEffect(()=>{if(!inspecting)return;getKey().then(k=>setIdentity(k.key_id!==body.header.key_id?'Different server key':k.scope==='process'?'Temporary server key':k.scope==='persisted'?'Persisted server key':'Configured server key')).catch(()=>setIdentity('Key unavailable'))},[receipt,inspecting])
  const body = useMemo(() => JSON.parse(receipt.payload), [receipt]);
  const stages = Object.fromEntries(body.chain.map(stage => [stage.stage,stage.data]));
  const run = stages.execution;
  const action = 'text-xs rounded-lg border border-[var(--border-subtle)] px-3 py-2 cursor-pointer hover:text-[var(--champagne)]';
  async function getKey() {
    const response = await fetch(API_BASE+'/api/query/evidence/key',{cache:'no-store'});
    if (!response.ok) throw Error();
    return await response.json();
  }
  async function inspect(file, downloadKey=false) {
    setBusy(true);
    setFeedback(null);
    try {
      const key = await getKey();
      if (downloadKey) {
        if(key.key_id!==body.header.key_id){
          setFeedback({valid:false,message:'The server key has changed. Use the original public key saved with this receipt.'})
          return
        }
        saveEvidenceFile(key,'neura-x-key-'+key.key_id.slice(0,12)+'.json');
        return;
      }
      if(file?.size>8388608){setFeedback({valid:false,message:'File exceeds 8 MiB browser import limit.'});return}
      const candidate = file ? JSON.parse(await file.text()) : receipt;
      if (typeof candidate?.payload!=='string'||typeof candidate.signature!=='string'||Object.keys(candidate).sort().join(',') !== 'payload,signature') throw Error();
      if(JSON.parse(candidate.payload).header.key_id!==key.key_id){
        setFeedback({valid:false,message:'Untrusted signing key. Verify with the original trusted key offline.'});return
      }
      const decode = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
      const verifier = await crypto.subtle.importKey('raw',decode(key.public_key),'Ed25519',false,['verify']);
      const valid = await crypto.subtle.verify('Ed25519',verifier,decode(candidate.signature),new TextEncoder().encode(candidate.payload));
      const report = valid ? JSON.parse(candidate.payload) : null;
      const subject = file ? file.name : 'Current receipt';
      setFeedback({valid, message: subject + (valid ?
        ' · Signature valid · '+report.header.receipt_id+' · Recorded answer '+report.chain.at(-1).data.verification.status :
        ' · Invalid signature.')});
    } catch {
      setFeedback({valid:false,message:'Unable to verify. Check the file, server key and browser Ed25519 support.'});
    } finally { setBusy(false); }
  }
  return h('details',{open:expanded,onToggle:e=>{if(e.target===e.currentTarget)inspectOpen(e.currentTarget.open)},className:'rounded-xl border border-[var(--border-subtle)] p-3 text-xs space-y-3 break-words'},
    h('summary',{className:'cursor-pointer font-semibold text-[var(--champagne)]'},'Evidence DNA · '+body.chain.length+' stages · Ed25519'),
    h('p',null,identity+'. Signature verification checks the recorded evidence. Answer accuracy is assessed separately.'),
    h('div',{className:'certificate'},
      h('div',{className:'between'},h('strong',null,glyph('fingerprint',23),' Signed record'),h('span',null,'Answer ',badge(stages.decision.verification.status))),
      h('p',null,'Receipt · '+body.header.receipt_id+' · '+new Date(body.header.issued_at).toLocaleString()),
      h('div',null,'Evidence root',h('code',null,body.root)),
      h('div',null,'Key fingerprint',h('code',null,body.header.key_id))),
    h('div',{className:'actions'},
      h('button',{className:'gold-btn',disabled:busy,onClick:()=>inspect()},glyph('shield-check',16),'Verify signature'),
      h('button',{className:action,onClick:()=>saveEvidenceFile(receipt,'neura-x-'+body.header.receipt_id+'.json')},'Save receipt'),
      h('button',{className:action,disabled:busy,onClick:()=>inspect(null,true)},'Save public key'),
      h('label',{className:action},'Verify saved file',h('input',{type:'file',className:'sr-only',accept:'.json',disabled:busy,onChange:e=>{
        const file=e.target.files[0]; e.target.value=''; if(file) inspect(file);
      }}))),
    h('p',{className:'text-[var(--text-muted)]'},'Exports contain returned data. Save the public key separately for offline checks after a server restart. File verification uses the current server key in this browser.'),
    busy && h('p',{role:'status'},'Checking key…'),
    !busy&&h('p',{role:'status',className:!feedback?'neutral':feedback.valid?'pass':'fail'},feedback?.message||'Signature has not been checked yet.'),
    h('strong',null,'Claim evidence'),h('p',null,'References identify result cells and source columns where available. Physical source rows may be unknown.'),
    h(AggregateEvidence,{stages}),
    stages.claims.length===0 && h('p',null,'No result claims recorded.'),
    stages.claims.map((claim,i)=>h('div',{key:i,className:'border-l-2 border-[var(--champagne-border)] pl-3 space-y-1'},
      h('p',null,claim.verdict+' · '+claim.claim.replaceAll('**','')),
      claim.scope==='result_set' && h('p',null,'Result set · '+run.row_count+' rows'),
      claim.scope==='unresolved' && h('p',null,'No direct cell link established'),
      claim.cells.map(({row,column},j)=>{
        const source=run.column_lineage.find(s=>s.column===column);
        return h('p',{key:j,className:'font-mono break-all text-[var(--text-secondary)]'},
          'Row '+(row+1)+' · '+column+' = '+JSON.stringify(run.rows[row][column])+' ← '+(source?.sources.join(', ') || source?.status || 'Unresolved'));
      }))),
    h('details',{open:expanded},h('summary',{className:'cursor-pointer'},'Inspect signed stages'),inspecting&&h(SignedChain,{body})));
}

function ResultPanel({ result, activeQuery, exportCSV, exportJSON, showToast, theme, children }) {
  const [openDrawers, setOpenDrawers] = useState({ sql: false, verification: false, trust: false });
  const chartCanvasRef = useRef(null);
  const chartInstanceRef = useRef(null);
  const evidenceSectionRef = useRef(null);
  const [showChart, setShowChart] = useState(false);
  const [activeProofClaim, setActiveProofClaim] = useState(null);

  useEffect(() => {
    setActiveProofClaim(null);
  }, [result]);

  const handleSelectProofClaim = (claim, verdict, idx) => {
    setActiveProofClaim(prev => {
      if (prev && prev.idx === idx) return null;
      return {
        idx,
        verdict,
        entity: claim.entity || claim.evidence?.entity || '',
        dbValue: claim.database_value ?? claim.db_value ?? claim.actual_value ?? claim.value,
        correctedValue: claim.corrected_value ?? claim.correction ?? claim.expected_value,
        claimText: claim.claim_text || claim.claim || claim.text || claim.statement || '',
        column: claim.column || claim.evidence?.column || ''
      };
    });
    if (evidenceSectionRef.current) {
      evidenceSectionRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  };

  const toggleDrawer = (name) => setOpenDrawers(prev => ({ ...prev, [name]: !prev[name] }));

  // Chart rendering
  useEffect(() => {
    if (showChart && result?.chart && chartCanvasRef.current) {
      if (chartInstanceRef.current) chartInstanceRef.current.destroy();
      try {
        const ctx = chartCanvasRef.current.getContext('2d');
        const isDark = theme === 'dark';
        const textColor = isDark ? '#e7e1d5' : '#403728';
        const gridColor = isDark ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.06)';
        const cd = structuredClone(result.chart.data);
        if (cd.datasets?.[0]) {
          const ds = cd.datasets[0];
          const t = result.chart.type;
          if (t === 'bar') { ds.backgroundColor = 'rgba(198,167,107,0.75)'; ds.borderColor = '#C6A76B'; ds.borderWidth = 1; ds.borderRadius = 6; }
          else if (t === 'line') { ds.borderColor = '#C6A76B'; ds.backgroundColor = 'rgba(198,167,107,0.15)'; ds.fill = true; ds.tension = 0.3; }
          else if (t === 'doughnut' || t === 'pie') { ds.backgroundColor = ['#C6A76B','#7FA58C','#CBD5E1','#B99A62','#8E97A0']; ds.borderColor = isDark ? '#0B0D0F' : '#fff'; }
        }
        chartInstanceRef.current = new Chart(ctx, {
          type: result.chart.type,
          data: cd,
          options: {
            responsive: true, maintainAspectRatio: false,
            animation: { duration: matchMedia('(prefers-reduced-motion: reduce)').matches?0:180 },
            plugins: { legend: { labels: { color: textColor, font: { family: 'DM Sans', size: 11 } } } },
            scales: result.chart.type === 'doughnut' || result.chart.type === 'pie' ? {} : {
              x: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 11 } } },
              y: { grid: { color: gridColor }, ticks: { color: textColor, font: { size: 11 } } }
            }
          }
        });
      } catch (err) { console.error('Chart error:', err); }
    }
    return () => { if (chartInstanceRef.current) { chartInstanceRef.current.destroy(); chartInstanceRef.current = null; } };
  }, [showChart, result, theme]);

  if (!result) return null;

  const { question, natural_answer, verification, columns, rows, row_count, sanitized_sql,
          execution_time_ms, database_id, intent, trust_pipeline, chart,
          integrity_lints = [], receipt_hash, receipt_timestamp } = result;

  const exportTrustReceipt = () => {
    if (result.evidence_dna) {
      saveEvidenceFile(result.evidence_dna, 'neura-x-'+JSON.parse(result.evidence_dna.payload).header.receipt_id+'.json');
      return;
    }
    if(!confirm('Unsigned export contains readable questions, SQL and results. Save in a trusted location?'))return
    const receipt = {
      question: displayQuestion,
      database: database_id,
      generated_sql: sanitized_sql,
      claims: result.claims ?? verification?.claims ?? [],
      integrity_lints,
      rows,
      timestamp: receipt_timestamp || new Date().toISOString(),
      receipt_hash: receipt_hash || null
    };
    const blob = new Blob([JSON.stringify(receipt, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `neura-x-trust-receipt-${(receipt_hash || 'audit').slice(0, 12)}.json`;
    a.click();
    if (showToast) showToast('Trust Receipt downloaded.');
  };

  // The question displayed is always the activeQuery (the one that was submitted)
  const displayQuestion = activeQuery || question;

  const isEmpty = row_count === 0;

  return h('div', { className: 'space-y-0 animate-entrance' },

    // ── CARD ─────────────────────────────────────────────────────────────────
    h('div', { className: 'rounded-2xl luxury-card overflow-hidden border border-[var(--border-subtle)]' },

      h('div', { className: 'answer-main' },
        h(MarkdownEditorial,{text:natural_answer,rows,columns}),
        h(VerificationBadge,{verification,security:result.security}),
        h('small',null,'Execution '+execution_time_ms+' ms · Verification '+result.verification_latency_ms+' ms · '+(result.provider_used||'Provider unavailable').replaceAll('_',' ')),
        result.repair_status==='REPAIRED'&&badge('REPAIRED'),
        result.semantic_verdict!=='ALIGNED'&&badge(result.semantic_verdict),
        result.counterfactual?.status==='COUNTEREXAMPLE'&&badge('COUNTEREXAMPLE'),
        children,
        SHOW_CLAIMS && h(ClaimReceipts, {
          receipt: result.evidence_dna,
          claims: result.claims ?? verification?.claims,
          onSelectClaim: handleSelectProofClaim,
          activeClaimIdx: activeProofClaim ? activeProofClaim.idx : null
        })
      ),

      // ── SECTION 3: VERIFICATION STATUS & INTEGRITY LINTS ───────────────
      h('div', { className: 'px-5 py-3.5 border-b border-[var(--border-subtle)] bg-[var(--bg-surface-soft)] space-y-2.5' },
        h('details',{onToggle:e=>{const open=e.currentTarget.open;setOpenDrawers(old=>({...old,trace:open}))}},h('summary',null,'Inspect verification trace'),openDrawers.trace&&h(Trace,{r:result}),openDrawers.trace&&h(IntentPanel, { data: result })),
        result.evidence_dna && h(EvidenceDNA,{key:result.evidence_dna.signature,receipt:result.evidence_dna}),
        integrity_lints && integrity_lints.length > 0 && h('div', { className: 'flex flex-wrap items-center gap-2 pt-1' },
          integrity_lints.map((lint, lIdx) =>
            h('span', {
              key: lIdx,
              className: 'inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-lg text-[11px] font-mono font-semibold bg-[var(--warning-bg)] border border-[var(--warning-border)] text-[var(--warning)]'
            },
              h(Icon, { name: 'alertTriangle', className: 'w-3.5 h-3.5 shrink-0' }),
              h('span', null, lint)
            )
          )
        )
      ),

      // ── SECTION 4: EVIDENCE TABLE ───────────────────────────────────────
      !isEmpty && h('div', { ref: evidenceSectionRef, className: 'px-5 py-4 border-b border-[var(--border-subtle)]' },
        h('div', { className: 'flex flex-wrap items-center justify-between gap-2 mb-3' },
          h('div', { className: 'flex items-center space-x-2 flex-wrap' },
            h('span', { className: 'text-[10px] font-mono tracking-widest text-[var(--champagne-light,var(--champagne))] uppercase font-semibold' }, 'EVIDENCE'),
            h('span', { className: 'text-[10px] font-mono bg-[var(--bg-surface-soft)] text-[var(--text-secondary)] border border-[var(--border-subtle)] px-2 py-0.5 rounded font-semibold' },
              `${row_count} row${row_count !== 1 ? 's' : ''}`
            ),
            receipt_hash && h('span', {
              title: `SHA-256: ${receipt_hash}`,
              className: 'text-[10px] font-mono bg-[var(--champagne-dim)] text-[var(--champagne-light,var(--champagne))] border border-[var(--champagne-border)] px-2 py-0.5 rounded font-semibold'
            }, `SHA-256: ${receipt_hash.slice(0, 16)}…`)
          ),
          h('div', { className: 'flex items-center space-x-1.5' },
            h('button', {
              onClick: exportCSV,
              className: 'flex items-center space-x-1 btn-ghost-luxury px-2.5 py-1.5 rounded-lg text-[11px] font-semibold'
            },
              h(Icon, { name: 'download', className: 'w-3 h-3' }),
              h('span', null, 'CSV')
            ),
            h('button', {
              onClick: exportJSON,
              className: 'btn-ghost-luxury px-2.5 py-1.5 rounded-lg text-[11px] font-semibold'
            }, 'JSON'),
            h('button', {
              'aria-label':'Download trust receipt',
              onClick: exportTrustReceipt,
              className: 'flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-[var(--champagne-dim)] border border-[var(--champagne-border)] text-[var(--champagne-light,var(--champagne))] hover:bg-[rgba(226,194,117,0.2)] transition',
              title: 'Download SHA-256 Tamper-Evident Trust Receipt'
            },
              h(Icon, { name: 'shieldCheck', className: 'w-3 h-3' }),
              h('span', null, 'Trust Receipt')
            ),
            chart && h('button', {
              onClick: () => setShowChart(v => !v),
              className: `flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold transition ${showChart ? 'bg-[var(--champagne)] text-[#0F172A]' : 'btn-ghost-luxury'}`
            },
              h(Icon, { name: 'chart', className: 'w-3 h-3' }),
              h('span', null, 'Chart')
            )
          )
        ),

        // Chart (optional)
        showChart && chart && h('div', { className: 'mb-3 w-full h-56 relative p-3 bg-[var(--bg-surface-soft)] rounded-xl border border-[var(--border-subtle)]' },
          h('canvas', { ref: chartCanvasRef })
        ),

        h(DataTable, {
          columns,
          rows,
          highlightFirst: verification?.grounded,
          activeProofClaim
        })
      ),

      // ── SECTION 5: EXPANDABLE TECHNICAL DRAWERS ─────────────────────────
      h('div', { className: 'px-5 py-3 space-y-2' },
        h(SQLDrawer, {
          sql: sanitized_sql,
          intent,
          executionTimeMs: execution_time_ms,
          isOpen: openDrawers.sql,
          onToggle: () => toggleDrawer('sql'),
          showToast
        }),
        h(VerificationDetailDrawer, {
          verification,
          isOpen: openDrawers.verification,
          onToggle: () => toggleDrawer('verification')
        }),
        h(TrustPipelineDrawer, {
          trustPipeline: trust_pipeline,
          isOpen: openDrawers.trust,
          onToggle: () => toggleDrawer('trust')
        })
      )
    )
  );
}

// =============================================================================
// Errors remain attached to their original conversation turn.
function ErrorPanel({ message, onRetry }) {
  const [showDetail, setShowDetail] = useState(false);
  return h('div', { className: 'rounded-2xl luxury-card p-6 space-y-3 border-l-4 border-l-[var(--danger)] animate-entrance' },
    h('div', { className: 'flex items-center space-x-3' },
      h(Icon, { name: 'xCircle', className: 'w-5 h-5 text-[var(--danger)]' }),
      h('h3', { className: 'font-semibold text-sm text-[var(--text-primary)]' }, 'Unable to process this question')
    ),
    h('p', { className: 'text-xs text-[var(--text-secondary)] leading-relaxed' }, 'The system could not generate or execute a safe query for your question. Try rephrasing it.'),
    h('div', { className: 'flex items-center space-x-2' },
      onRetry && h('button', {
        onClick: onRetry,
        className: 'btn-champagne px-3.5 py-1.5 rounded-lg text-xs font-bold'
      }, 'Try Again'),
      h('button', {
        onClick: () => setShowDetail(v => !v),
        className: 'btn-ghost-luxury px-3 py-1.5 rounded-lg text-xs font-semibold'
      }, showDetail ? 'Hide detail' : 'View technical detail')
    ),
    showDetail && message && h('pre', { className: 'sql-luxury-box p-3 text-[11px] font-mono overflow-x-auto text-[var(--danger)] rounded-xl' }, message)
  );
}

// =============================================================================
// DEMO LAB — collapsible, dynamically updates based on active database
// =============================================================================
function HallucinationLabWorkspace({ changeDb, activeDb, databases, showToast }) {
  const [benchmarks, setBenchmarks] = useState([]);
  const [telemetry, setTelemetry] = useState(null);
  const [selectedBenchmark, setSelectedBenchmark] = useState(null);
  const [testQuestion, setTestQuestion] = useState("Who has the highest attendance?");
  const [testAnswer, setTestAnswer] = useState("Arun has 96% attendance and is the best student in the college with 100% scholarship.");
  const testDb = activeDb;
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/hallucination/benchmarks`).then(r => r.ok ? r.json() : null).then(d => {
      if (d?.scenarios) { setBenchmarks(d.scenarios);  }
    }).catch(() => {});
    fetch(`${API_BASE}/api/hallucination/telemetry`).then(r => r.ok ? r.json() : null).then(d => { if (d) setTelemetry(d); }).catch(() => {});
  }, []);

  useEffect(()=>{
    const first=benchmarks.find(s=>s.database_id===activeDb);
    if(selectedBenchmark?.database_id===activeDb)return;
    setSelectedBenchmark(first||null);setTestQuestion(first?.question||'');setTestAnswer(first?.hallucinated_answer||'');setEvaluationResult(null);
  },[activeDb,benchmarks])
  const loadBenchmark = (sc) => { setSelectedBenchmark(sc); setTestQuestion(sc.question); setTestAnswer(sc.hallucinated_answer); if(sc.database_id!==activeDb) changeDb(sc.database_id); setEvaluationResult(null); };

  const handleEvaluate = async () => {
    setIsEvaluating(true); setEvaluationResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/hallucination/test-candidate`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: testQuestion, database_id: testDb, candidate_answer: testAnswer })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Evaluation failed");
      setEvaluationResult({...data,db:testDb,question:testQuestion,answer:testAnswer});
    } catch (err) { showToast(`Error: ${err.message}`); } finally { setIsEvaluating(false); }
  };

  return h('div', { className: 'space-y-6 animate-entrance' },
    h('div', { className: 'p-5 rounded-2xl luxury-card border-l-4 border-l-[var(--champagne)] space-y-1' },
      h('h2', { className: 'font-serif-luxury text-2xl font-normal text-[var(--text-primary)]' }, 'Hallucination Lab'),
      h('p', { className: 'text-xs text-[var(--text-secondary)]' }, 'Test answers against database evidence.')
    ),

    h('div', { className: 'grid grid-cols-1 lg:grid-cols-5 gap-6' },

      // Left: form
      h('div', { className: 'lg:col-span-2 space-y-4' },
        benchmarks.length > 0 && h('div', { className: 'luxury-card rounded-2xl p-4 space-y-2' },
          h('span', { className: 'text-[10px] font-mono text-[var(--champagne)] uppercase font-bold' }, `${benchmarks.length} Examples`),
          h('div', { className: 'space-y-1.5 max-h-52 overflow-y-auto' },
            benchmarks.map(sc =>
              h('button', {
                key: sc.id,
                onClick: () => loadBenchmark(sc),
                className: `w-full text-left p-2.5 rounded-xl border transition text-xs ${selectedBenchmark?.id === sc.id ? 'bg-[var(--champagne-dim)] border-[var(--champagne-border)]' : 'bg-[var(--bg-surface-soft)] border-[var(--border-subtle)] hover:border-[var(--border-medium)]'}`
              },
                h('div', { className: 'flex items-center justify-between' },
                  h('span', { className: 'font-semibold text-[var(--text-primary)]' }, sc.title),
                  h('span', { className: `text-[9px] font-mono font-bold px-1.5 rounded ${sc.severity === 'CRITICAL' ? 'bg-[var(--danger-bg)] text-[var(--danger)]' : 'bg-[var(--warning-bg)] text-[var(--warning)]'}` }, sc.severity)
                )
              )
            )
          )
        ),

        h('div', { className: 'luxury-card rounded-2xl p-4 space-y-3' },
          h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Test Input'),
          h('div', { className: 'space-y-1' },
            h('label', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Database'),
            h('select', { 'aria-label':'Scenario database',value: testDb, onChange: e => changeDb(e.target.value), className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-xs font-medium text-[var(--text-primary)] outline-none' },
              databases.map(d => h('option', { key: d.id, value: d.id }, d.name))
            )
          ),
          h('div', { className: 'space-y-1' },
            h('label', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Question'),
            h('input', { type: 'text', value: testQuestion, onChange: e => setTestQuestion(e.target.value), className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] outline-none' })
          ),
          h('div', { className: 'space-y-1' },
            h('label', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Candidate answer'),
            h('textarea', { rows: 3, value: testAnswer, onChange: e => setTestAnswer(e.target.value), className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl p-3 text-xs text-[var(--text-primary)] outline-none font-mono leading-relaxed resize-none' })
          ),
          h('button', { onClick: handleEvaluate, disabled: isEvaluating || !testQuestion.trim() || !testAnswer.trim(), className: 'btn-champagne w-full py-2.5 rounded-xl text-xs font-bold disabled:opacity-40' },
            isEvaluating ? 'Checking…' : 'Check answer'
          )
        )
      ),

      // Right: result
      h('div', { className: 'lg:col-span-3' },
        evaluationResult?.db===testDb && evaluationResult.question===testQuestion && evaluationResult.answer===testAnswer ? h('div', { className: 'luxury-card rounded-2xl p-5 space-y-4 animate-entrance' },
          h('div', { className: `flex items-center space-x-3 p-3 rounded-xl border ${evaluationResult.hallucination_detected ? 'bg-[var(--danger-bg)] border-[var(--danger-border)]' : 'bg-[var(--verified-bg)] border-[var(--verified-border)]'}` },
            h(Icon, { name: evaluationResult.hallucination_detected ? 'shieldAlert' : 'shieldCheck', className: `w-5 h-5 ${evaluationResult.hallucination_detected ? 'text-[var(--danger)]' : 'text-[var(--verified)]'}` }),
            h('div', null,
              h('p', { className: 'text-sm font-bold text-[var(--text-primary)]' }, evaluationResult.hallucination_detected ? 'Hallucination Detected' : 'Supported by evidence'),
              h('p', { className: 'text-[11px] font-mono text-[var(--text-muted)]' }, `Risk heuristic ${evaluationResult.hallucination_risk_pct}/100 • ${evaluationResult.execution_time_ms}ms`)
            )
          ),
          h('p', { className: 'text-xs text-[var(--text-primary)] leading-relaxed' }, evaluationResult.reason),
          evaluationResult.claims_breakdown?.length > 0 && h('div', { className: 'space-y-1.5' },
            h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Claim Analysis'),
            evaluationResult.claims_breakdown.map((cl, i) => {
              const ok = cl.status === 'GROUNDED';
              return h('div', { key: i, className: `p-2.5 rounded-xl border text-xs flex items-center justify-between ${ok ? 'bg-[var(--verified-bg)] border-[var(--verified-border)]' : 'bg-[var(--danger-bg)] border-[var(--danger-border)]'}` },
                h('span', { className: 'font-medium text-[var(--text-primary)] truncate mr-2' }, `"${cl.claim}"`),
                h('span', { className: `text-[10px] font-mono font-bold px-2 rounded ${ok ? 'bg-[var(--verified)] text-white' : 'bg-[var(--danger)] text-white'}` }, cl.status)
              );
            })
          )
        ) : isEvaluating ? h('div', { className: 'luxury-card rounded-2xl p-12 text-center space-y-3 flex flex-col items-center' },
          h('div', { className: 'w-10 h-10 rounded-full bg-[var(--champagne-dim)] border border-[var(--champagne-border)] flex items-center justify-center' },
            h('span', { className: 'w-3 h-3 rounded-full bg-[var(--champagne)] animate-ping' })
          ),
          h('p', { className: 'text-sm font-semibold text-[var(--text-primary)]' }, 'Checking claims…')
        ) : h('div', { className: 'luxury-card rounded-2xl p-8 space-y-4 text-center' },
          h(Icon, { name: 'shieldZap', className: 'w-8 h-8 text-[var(--champagne)] mx-auto' }),
          h('h3', { className: 'font-serif-luxury text-lg text-[var(--text-primary)]' }, 'What gets checked'),
          h('div', { className: 'grid grid-cols-2 gap-2 text-left' },
            [
              { num: '01', title: 'Zero-Row Guard', desc: 'Blocks invented records when DB returns 0 rows' },
              { num: '02', title: 'Entity Grounding', desc: 'Verifies names against actual DB entries' },
              { num: '03', title: 'Numeric Consistency', desc: 'Validates all numbers against SQL columns' },
              { num: '04', title: 'Superlative Filter', desc: 'Flags unproven qualitative claims' },
              { num: '05', title: 'Aggregation Check', desc: 'Validates COUNT, SUM, AVG computations' },
              { num: '06', title: 'Semantic Auditor', desc: 'LLM-hybrid check for complex queries' },
            ].map(l =>
              h('div', { key: l.num, className: 'p-2.5 rounded-lg bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] space-y-0.5' },
                h('span', { className: 'text-[10px] font-mono text-[var(--champagne)] font-bold' }, `LAYER ${l.num}`),
                h('p', { className: 'text-[11px] font-semibold text-[var(--text-primary)]' }, l.title),
                h('p', { className: 'text-[10px] text-[var(--text-muted)]' }, l.desc)
              )
            )
          )
        )
      )
    )
  );
}

// =============================================================================
// AUDIT AN ANSWER — verify pasted LLM answers against POST /api/query/verify
// =============================================================================
function AuditAnswerWorkspace({ activeDb, databases, showToast }) {
  const [auditDb, setAuditDb] = useState(activeDb || 'college_records');
  const [question, setQuestion] = useState('');
  const [pastedAnswer, setPastedAnswer] = useState('');
  const [isAuditing, setIsAuditing] = useState(false);
  const [auditError, setAuditError] = useState(null);
  const [auditResult, setAuditResult] = useState(null);

  useEffect(() => {
    if (activeDb) setAuditDb(activeDb);
  }, [activeDb]);

  const handleAudit = async () => {
    if (!pastedAnswer.trim()) return;
    setIsAuditing(true);
    setAuditError(null);
    setAuditResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/query/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: question.trim() || pastedAnswer.trim(),
          generated_answer: pastedAnswer,
          database_id: auditDb
        })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Audit request failed');
      setAuditResult(data);
    } catch (err) {
      setAuditError(err.message || 'Failed to audit answer');
      if (showToast) showToast(`Error: ${err.message}`);
    } finally {
      setIsAuditing(false);
    }
  };

  return h('div', { className: 'space-y-6 animate-entrance' },
    h('div', { className: 'p-5 rounded-2xl luxury-card border-l-4 border-l-[var(--champagne)] space-y-1' },
      h('div', { className: 'inline-flex items-center space-x-2 px-2.5 py-1 rounded-full bg-[var(--champagne-dim)] text-[var(--champagne)] text-[10px] font-mono font-semibold uppercase tracking-widest' },
        h(Icon, { name: 'shieldCheck', className: 'w-3 h-3' }),
        h('span', null, 'AUDIT AN ANSWER')
      ),
      h('h2', { className: 'font-serif-luxury text-2xl font-normal text-[var(--text-primary)]' }, 'Audit an External AI Answer'),
      h('p', { className: 'text-xs text-[var(--text-secondary)]' }, 'Paste an answer from ChatGPT, Gemini, or another assistant to verify every claim directly against your selected database.')
    ),

    h('div', { className: 'grid grid-cols-1 lg:grid-cols-5 gap-6' },
      h('div', { className: 'lg:col-span-2 space-y-4' },
        h('div', { className: 'luxury-card rounded-2xl p-4 space-y-3' },
          h('div', { className: 'space-y-1' },
            h('label', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Database'),
            h('select', {
              value: auditDb,
              onChange: e => setAuditDb(e.target.value),
              className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-xs font-medium text-[var(--text-primary)] outline-none'
            }, databases.map(d => h('option', { key: d.id, value: d.id }, d.name)))
          ),
          h('div', { className: 'space-y-1' },
            h('label', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Question (optional)'),
            h('input', {
              type: 'text',
              value: question,
              onChange: e => setQuestion(e.target.value),
              placeholder: 'e.g. Who has the highest attendance?',
              className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-xs text-[var(--text-primary)] outline-none'
            })
          ),
          h('div', { className: 'space-y-1' },
            h('label', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase font-semibold' }, 'Pasted Answer (ChatGPT / Gemini)'),
            h('textarea', {
              rows: 6,
              value: pastedAnswer,
              onChange: e => setPastedAnswer(e.target.value),
              placeholder: 'Paste the AI-generated answer here...',
              className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl p-3 text-xs text-[var(--text-primary)] outline-none font-mono leading-relaxed resize-y'
            })
          ),
          h('button', {
            type: 'button',
            onClick: handleAudit,
            disabled: isAuditing || !pastedAnswer.trim(),
            className: 'btn-champagne w-full py-2.5 rounded-xl text-xs font-bold disabled:opacity-40'
          }, isAuditing ? 'Auditing...' : 'Audit')
        )
      ),

      h('div', { className: 'lg:col-span-3 space-y-4' },
        isAuditing && h('div', { className: 'luxury-card rounded-2xl p-12 text-center space-y-3 flex flex-col items-center' },
          h('div', { className: 'w-10 h-10 rounded-full bg-[var(--champagne-dim)] border border-[var(--champagne-border)] flex items-center justify-center' },
            h('span', { className: 'w-3 h-3 rounded-full bg-[var(--champagne)] animate-ping' })
          ),
          h('p', { className: 'text-sm font-semibold text-[var(--text-primary)]' }, 'Auditing answer against database...')
        ),

        !isAuditing && auditError && h('div', { className: 'luxury-card rounded-2xl p-5 border border-[var(--danger-border)] bg-[var(--danger-bg)] space-y-3 animate-entrance' },
          h('div', { className: 'flex items-center space-x-2 text-[var(--danger)]' },
            h(Icon, { name: 'shieldAlert', className: 'w-5 h-5 shrink-0' }),
            h('span', { className: 'text-sm font-semibold' }, 'Audit Failed')
          ),
          h('p', { className: 'text-xs text-[var(--text-primary)]' }, auditError),
          h('button', {
            type: 'button',
            onClick: handleAudit,
            className: 'btn-ghost-luxury px-3 py-1.5 rounded-lg text-xs font-semibold'
          }, 'Retry')
        ),

        !isAuditing && !auditError && auditResult && h('div', { className: 'space-y-0 animate-entrance' },
          h('div', { className: 'luxury-card rounded-2xl p-5 border border-[var(--border-subtle)] space-y-3' },
            h('span', { className: 'text-[10px] font-mono tracking-widest text-[var(--champagne)] uppercase font-semibold' }, 'VERIFICATION RESULT'),
            h(VerificationBadge, { verification: auditResult })
          ),
          h(ClaimReceipts, { claims: auditResult.claims ?? auditResult.verification?.claims })
        ),

        !isAuditing && !auditError && !auditResult && h('div', { className: 'luxury-card rounded-2xl p-8 text-center space-y-2' },
          h(Icon, { name: 'shieldCheck', className: 'w-8 h-8 text-[var(--champagne)] mx-auto' }),
          h('h3', { className: 'font-serif-luxury text-lg text-[var(--text-primary)]' }, 'READY TO AUDIT'),
          h('p', { className: 'text-xs text-[var(--text-secondary)] max-w-md mx-auto' }, 'Select a database, paste an answer from ChatGPT or Gemini, and click Audit to verify its claims.')
        )
      )
    )
  );
}

// =============================================================================
// MAIN APP
// =============================================================================
function App() {
  const archive=useConversations()
  const [theme,setTheme]=useState(()=>document.documentElement.className==='light'?'light':'dark')
  const [compact,shrink]=useState(()=>preference('nx.compact')==='1')
  const [mobile,narrow]=useState(()=>matchMedia('(max-width: 900px)').matches)
  const [drawer,showDrawer]=useState(false)
  const [library,showLibrary]=useState('')
  const [help,showHelp]=useState(false)
  const [databases,setDatabases]=useState([])
  const [activeDb,setActiveDb]=useState('college_records')
  const [schemasByDb,setSchemasByDb]=useState({})
  const [expandedTables,setExpandedTables]=useState({})
  const [exploreFilterDb,setExploreFilterDb]=useState('all')
  const [catalogText,searchCatalog]=useState('')
  const [activeTab,setActiveTab]=useState('overview')
  const [toastMessage,setToastMessage]=useState('')
  const [inputQuery,setInputQuery]=useState('')
  const [directSqlMode,setDirectSqlMode]=useState(false)
  const [pending,setPending]=useState('')
  const request=useRef(null)
  const [queryHistory,setQueryHistory]=useState(null)
  const [settingsData,setSettingsData]=useState({llm_provider:'offline',model_name:'gemini-2.5-flash',gemini_key_input:'',openai_key_input:''})
  const [draft,setDraft]=useState(null)
  const isSettingsOpen=!!draft
  const setIsSettingsOpen=open=>setDraft(open?{...settingsData}:null)
  const [uploadStatus,setUploadStatus]=useState(null)
  const [guided,guide]=useState(false)
  const [legacy,updateLegacy]=useState(()=>{
    try{return JSON.parse(preference('neura_pinned_queries','[]')).filter(p=>p?.question)}catch{return []}
  })
  const visibleDatabases=databases
  const navItems=Object.fromEntries(Object.entries(destinations).map(([k,[label]])=>[k,label]))
  const thread=archive.thread
  const last=thread?.messages.at(-1)
  const currentResult = !pending && thread?.db === activeDb && last?.result?.database_id === activeDb
    ? last.result : null
  const queryId = currentResult && last.receiptId
  const [lab, setLab] = useState(null)
  const scope = JSON.stringify([activeDb, thread?.id, queryId, pending])
  const session = lab?.scope === scope ? lab : null
  const demo = !!session?.demo
  const scenario = session?.index ?? 1
  const labResult = session?.result
  const workflowId = demo ? session?.id : queryId
  const receiptResult = session?.demo ? labResult : currentResult
  const labView = ['lab','repair','dna','arena'].includes(activeTab)
  const selectedDb = labView && session?.demo ? semanticCases[scenario][1] : activeDb
  function updateLab(change) {
    setLab(previous => ({ ...(previous?.scope === scope ? previous : { scope, demo, index: scenario }), ...change }))
  }
  const schemaData=schemasByDb[activeDb]
  const toastTimer=useRef(null)
  function showToast(msg){
    clearTimeout(toastTimer.current)
    setToastMessage(msg)
    toastTimer.current=setTimeout(()=>setToastMessage(''),3200)
  }
  function toggleTheme(){
    const next=theme==='dark'?'light':'dark'
    document.documentElement.className=next
    setTheme(next)
    if(!remember('neura_theme',next))showToast('Theme change lasts for this tab only.')
  }
  async function api(path){
    const r=await fetch('/api/'+path,{cache:'no-store'})
    if(!r.ok)throw Error('Service unavailable')
    return r.json()
  }
  const fetchDatabases=()=>api('databases').then(setDatabases).catch(()=>showToast('Database catalog unavailable.'))
  const fetchSettings=()=>api('settings').then(data=>setSettingsData(old=>({...old,...data}))).catch(()=>showToast('Settings unavailable.'))
  const fetchHistory=()=>api('history').then(setQueryHistory).catch(()=>setQueryHistory(null))
  useEffect(()=>{
    fetchDatabases();fetchSettings();fetchHistory()
    const media=matchMedia('(max-width: 900px)')
    const resize=()=>{narrow(media.matches);showDrawer(false)}
    media.addEventListener('change',resize)
    return ()=>media.removeEventListener('change',resize)
  },[])
  useEffect(()=>{
    if(!archive.ready)return
    if(thread){setActiveDb(thread.db);setActiveTab('ask')}
  },[archive.ready])
  useEffect(()=>{
    if(!databases.length)return
    const ids=activeTab==='explore'?databases.map(d=>d.id):[activeDb]
    let live=true
    for(const id of ids){
      if(!databases.some(d=>d.id===id))continue
      api('databases/'+encodeURIComponent(id)+'/schema').catch(()=>null).then(data=>{
        if(live)setSchemasByDb(prev=>({...prev,[id]:data}))
      })
    }
    return ()=>{live=false}
  },[activeDb,databases,activeTab==='explore'])
  useEffect(()=>{
    document.querySelector('main')?.scrollTo(0,0)
    if(['history','overview'].includes(activeTab))fetchHistory()
  },[activeTab])
  function go(id){
    showDrawer(false)
    if(id==='ask') setLab(null)
    if(id==='settings')setIsSettingsOpen(true)
    else setActiveTab(id)
  }
  function stop(){
    request.current?.abort()
    request.current=null
    if(pending){setInputQuery(pending);showToast('Stopped waiting. Server checks may still finish.')}
    setPending('')
  }
  function switchChat(db,chat=null,view='ask'){
    stop()
    setLab(null)
    archive.focus(chat?.id||'')
    setActiveDb(db)
    setInputQuery('')
    setDirectSqlMode(false)
    showLibrary('')
    go(view)
  }
  const choose=id=>switchChat(id)
  const open=t=>switchChat(t.db,t)
  async function send(question,{sqlMode=false,expanded=null,demo=false}={}){
    if(!question.trim()||request.current||!archive.ready)return
    const db=demo?'college_records':activeDb
    if(!databases.some(d=>d.id===db)){showToast('Database unavailable. Choose another database.');return}
    const ctrl=request.current=new AbortController()
    const submitted=(expanded||question).trim()
    const provider=demo?'offline':settingsData.llm_provider
    const message={question:question.trim(),expanded,sqlMode,at:Date.now()}
    setLab(null)
    setPending(question);setInputQuery('')
    try{
      const r=await fetch('/api/query',{method:'POST',signal:ctrl.signal,headers:{'Content-Type':'application/json'},
        body:JSON.stringify({question:submitted,database_id:db,custom_sql:sqlMode?submitted:null,provider,
          api_key:provider==='gemini'?settingsData.gemini_key_input:provider==='openai'?settingsData.openai_key_input:undefined,model_name:settingsData.model_name})})
      const data=await r.json()
      if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Query unavailable.')
      if(data.database_id!==db)throw Error('Response database does not match this conversation.')
      if(data.evidence_dna)message.receiptId=JSON.parse(data.evidence_dna.payload).header.receipt_id
      message.result=data
    }catch(e){message.error=e.message}
    if(request.current!==ctrl)return
    request.current=null
    archive.append(db,message,demo)
    setPending('')
    fetchHistory()
  }
  function startDemo(){
    switchChat('college_records')
    guide(true)
    setSettingsData(s=>({...s,llm_provider:'offline'}))
    send('Who has the highest attendance?',{demo:true})
  }
  const receipts=useMemo(()=>{
    const map=new Map()
    for(const t of archive.items)for(const m of t.messages)if(m.receiptId)map.set(m.receiptId,m.result.evidence_dna)
    return map
  },[archive.items])
  function showChats(filter){
    if(pending){showToast('Wait for the query or stop it before editing conversations.');return}
    if(mobile)showDrawer(true);else shrink(false);showLibrary(filter)
  }
  const handleCSVUpload = async (e) => {
    const file = e.target.files[0]; if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    setUploadStatus("Importing dataset...");
    try {
      const r = await fetch(`${API_BASE}/api/databases/upload-csv`, { method: "POST", body: fd });
      const d = await r.json().catch(() => null);
      if (!r.ok) throw new Error(typeof d?.detail === "string" ? d.detail : "CSV upload failed (HTTP " + r.status + ").");
      if (!d?.database_id) throw new Error("The server did not confirm the CSV import.");
      setUploadStatus(`Imported '${d.table_name}' (${d.row_count} rows)`);
      await fetchDatabases(); switchChat(d.database_id); setIsSettingsOpen(false);showToast("Loaded: "+file.name);
    } catch (err) { setUploadStatus(`${err.message}`); showToast(`Error: ${err.message}`); }
    finally { e.target.value = ""; }
  };

  const sidebar=h(Sidebar,{filter:library, legacy,
      restorePrompt:p=>{switchChat(p.database_id||activeDb);setInputQuery(p.question)},
      forgetPrompt:p=>{const next=legacy.filter(a=>a!==p);updateLegacy(next);remember('neura_pinned_queries',JSON.stringify(next))},tab:activeTab,go,archive,newChat:()=>choose(activeDb),open,library:showChats,theme,toggle:toggleTheme,
    compact:!mobile&&compact,collapse:()=>{remember('nx.compact',compact?'0':'1');shrink(!compact)},mobile,close:()=>showDrawer(false)})
  if(!archive.ready)return h('p',{role:'status'},'Opening workspace…')
  return h('div',{'data-saving':archive.writes>0,className:'royal'+(compact&&!mobile?' compact':'')},
    !mobile?sidebar:drawer&&h(Modal,{title:'Navigation',styleName:'drawer',close:()=>showDrawer(false)},sidebar),
    h('div',{className:'desk'},
      h(RoyalHeader,{tab:activeTab,db:selectedDb,choose:id=>switchChat(id,null,activeTab),databases,provider:settingsData.llm_provider,
        menu:()=>showDrawer(true),help:()=>showHelp(true),busy:!!pending}),
      guided&&h('div',{className:'guide'},
        h('strong',null,'Grand Finale'),
        ['1 · Ask','2 · Challenge','3 · Repair','4 · Receipt','5 · Evaluate'].map((label,i)=>{
          const id=['ask','lab','repair','dna','arena'][i]
          return h('button',{key:id,onClick:()=>{if(id==='ask')setLab(null);go(id)},'aria-current':activeTab===id?'step':undefined},label)
        }),h('button',{onClick:()=>guide(false)},'Exit guide')),
      archive.problem&&h('p',{role:'alert'},archive.problem),
      h('main',{className:activeTab==='ask'?'chat-view':'page'},
        h('div',{className:activeTab==='ask'?'conversation':'page-inner'},
      activeTab==='overview'&&h(Overview,{startDemo,logs:queryHistory,dbs:visibleDatabases,go,open,archive}),
      activeTab==='ask'&&h(Chat,{db:activeDb,dbName:databases.find(d=>d.id===activeDb)?.name||activeDb,schema:schemaData,archive,
        send,loading:!!pending,pending,stop,text:inputQuery,edit:setInputQuery,sqlMode:directSqlMode,mode:setDirectSqlMode,
        upload:settingsData.public_demo?null:handleCSVUpload,theme,toast:showToast,library:showChats}),

      activeTab==='trust'&&h('div',{className:'overview'},h('div',{className:'between'},h('h1',null,'Trust Intelligence'),h('div',{className:'actions'},
        SHOW_CLAIMS&&h('button',{onClick:()=>go('audit')},'Audit an answer'),
        h('button',{onClick:()=>go('hallucination')},'Hallucination Lab'))),
        h(Trace,{r:currentResult}),currentResult?.intent_contract&&h(IntentPanel,{data:currentResult})),
      ['lab','repair'].includes(activeTab)&&h(SemanticLab,{
        key:scope, current:currentResult, queryId:workflowId, pending, demo, session, updateLab,
        scenario, scope,
        repair:activeTab==='repair',onRepair:()=>go('repair')}),
      activeTab==='dna'&&h('div',{className:'box proof'},h('h1',null,'Evidence DNA'),
        session?.demo && h('p',null,'Demo Scenarios · Synthetic only · '+semanticCases[scenario][1]+' · '+semanticCases[scenario][2]),
        workflowId && h('small',null,'Query ID · '+workflowId),
        receiptResult?.evidence_dna
          ? h(React.Fragment,null,
              !session?.demo && h('p',null,activeDb+' · '+receiptResult.question),
              h(EvidenceDNA,{key:receiptResult.evidence_dna.signature,receipt:receiptResult.evidence_dna,expanded:true}))
          : session?.demo?'Audit this scenario to issue its receipt.':'Run a query to issue a receipt.',
        session?.demo && session.challenge && session.challenge.signature !== labResult?.evidence_dna?.signature &&
          h('details',null,h('summary',null,'Original challenge receipt'),
            h('pre',null,session.challenge.payload),h('button',{onClick:()=>saveEvidenceFile(session.challenge,'challenge.json')},'Save challenge receipt')),
        !session?.demo && labResult?.evidence_dna && h('details',null,
          h('summary',null,'Signed synthetic recheck · '+labResult.repair_status),
          h('pre',null,labResult.evidence_dna.payload),h('button',{onClick:()=>saveEvidenceFile(labResult.evidence_dna,'recheck.json')},'Save recheck receipt')),
        h(PinnedCheck)),
      activeTab==='arena'&&h(Arena),
      activeTab === 'explore' && h('div', { className: 'space-y-6 animate-entrance pb-8' },
        h('div',{className:'between catalog-top'},
          h('input',{className:'catalog-search',type:'search','aria-label':'Find database',placeholder:'Find database, table or column…',value:catalogText,onChange:e=>searchCatalog(e.target.value)}),
          h('small',null,'UTF-8 CSV · up to 10 MiB · stored locally'),
          !settingsData.public_demo&&h('label',{className:'gold-btn'},glyph('upload',16),'Import CSV',h('input',{className:'sr-only',type:'file',accept:'.csv',onChange:handleCSVUpload}))),
        h('div', { className: 'flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border-subtle)] pb-4' },
          h('div', { className: 'space-y-1' },
            h('div', { className: 'flex items-center space-x-2' },
              h(Icon, { name: 'database', className: 'w-5 h-5 text-[var(--champagne)]' }),
              h('h2', { className: 'font-serif-luxury text-2xl font-normal text-[var(--text-primary)]' }, 'Database Manager')
            ),
            h('p', { className: 'text-xs font-mono text-[var(--text-secondary)]' },
              `${visibleDatabases.length} databases · ${Object.values(schemasByDb).reduce((acc, s) => acc + (s?.tables?.length || 0), 0)} tables indexed`
            )
          ),
          h('div', { className: 'flex flex-wrap items-center gap-2' },
            h('button', {
              type: 'button',
              onClick: () => setExploreFilterDb('all'),
              className: `px-3 py-1.5 rounded-xl text-xs font-semibold transition border ${
                exploreFilterDb === 'all'
                  ? 'bg-[var(--champagne-dim)] text-[var(--champagne-light,var(--champagne))] border-[var(--champagne-border)]'
                  : 'bg-[var(--bg-surface-soft)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] border-[var(--border-subtle)] hover:border-[rgba(212,175,55,0.32)]'
              }`
            }, `All (${visibleDatabases.length})`),
            visibleDatabases.map(db =>
              h('button', {
                key: db.id,
                type: 'button',
                onClick: () => { setExploreFilterDb(db.id); },
                className: `px-3 py-1.5 rounded-xl text-xs font-semibold transition border ${
                  exploreFilterDb === db.id
                    ? 'bg-[var(--champagne-dim)] text-[var(--champagne-light,var(--champagne))] border-[var(--champagne-border)]'
                    : 'bg-[var(--bg-surface-soft)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] border-[var(--border-subtle)] hover:border-[rgba(212,175,55,0.32)]'
                }`
              }, db.name)
            )
          )
        ),
        h('div', { className: 'catalog-grid grid grid-cols-1 lg:grid-cols-2 gap-5' },
          visibleDatabases
            .filter(db => (exploreFilterDb === 'all' || db.id === exploreFilterDb)&&[db.name,db.id,...(schemasByDb[db.id]?.tables||[]).flatMap(t=>[t.name,...t.columns.map(c=>c.name)])].join(' ').toLowerCase().includes(catalogText.toLowerCase()))
            .map(db => {
              const dbSchema = schemasByDb[db.id] || (activeDb === db.id ? schemaData : null);
              const tables = dbSchema?.tables || [];
              const totalRows = tables.reduce((sum, t) => sum + (Number(t.row_count) || 0), 0);
              const isSelected = activeDb === db.id;

              return h('div', {
                key: db.id,
                className: `luxury-card rounded-2xl p-5 space-y-4 ${isSelected ? 'ring-1 ring-[rgba(212,175,55,0.3)]' : ''}`
              },
                // Database Header
                h('div', { className: 'flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] pb-3.5' },
                  h('div', { className: 'flex items-start space-x-3 min-w-0' },
                    h('div', { className: 'p-2.5 rounded-xl bg-[var(--champagne-dim)] border border-[var(--champagne-border)] shrink-0' },
                      h(Icon, { name: 'database', className: 'w-4 h-4 text-[var(--champagne)]' })
                    ),
                    h('div', { className: 'min-w-0 space-y-1' },
                      h('div', { className: 'flex items-center space-x-2 flex-wrap' },
                        h('h3', { className: 'font-semibold text-sm text-[var(--text-primary)] truncate' }, db.name),
                        isSelected && h('span', { className: 'text-[9px] font-mono uppercase px-2 py-0.5 rounded-full bg-[var(--champagne-dim)] text-[var(--champagne-light,var(--champagne))] border border-[var(--champagne-border)] font-bold' }, 'Active')
                      ),
                      h('div', { className: 'flex flex-wrap items-center gap-1 text-[11px] font-mono text-[var(--text-muted)]' },
                        h('span', { className: 'text-[var(--champagne-light,var(--champagne))]' }, db.type+' · '+(db.id.startsWith('csv_')?'CSV import':db.id)),
                        h('span', null, '·'),
                        h('span', null, dbSchema ? `${tables.length} tables` : schemasByDb[db.id]===null?'Unavailable':'Loading…'),
                        dbSchema && h('span', null, '·'),
                        dbSchema && h('span', null, `${totalRows.toLocaleString()} rows`)
                      )
                    )
                  ),
                  h('button', {
                    type: 'button',
                    onClick: () => { choose(db.id) },
                    className: 'btn-ghost-luxury px-3 py-1.5 rounded-lg text-[11px] font-semibold shrink-0 flex items-center space-x-1'
                  },
                    h('span', null, 'Query'),
                    h(Icon, { name: 'arrowUpRight', className: 'w-3 h-3 text-[var(--champagne)]' })
                  )
                ),

                // Expandable Table & Column Schemas
                !dbSchema
                  ? h('div', { className: 'py-6 text-center text-xs font-mono text-[var(--text-muted)]' }, schemasByDb[db.id]===null?'Schema unavailable':'Loading schema…')
                  : h('div', { className: 'space-y-2' },
                      tables.map(table => {
                        const tKey = `${db.id}:${table.name}`;
                        const isExpanded = !!expandedTables[tKey];
                        return h('div', {
                          key: table.name,
                          className: 'rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface-soft)] overflow-hidden accordion-gold-hover'
                        },
                          h('button', {
                            type: 'button',
                            'aria-expanded': isExpanded,onClick: () => setExpandedTables(prev => ({ ...prev, [tKey]: !prev[tKey] })),
                            className: 'w-full px-3.5 py-2.5 flex items-center justify-between text-left hover:bg-[var(--bg-surface-hover)] transition'
                          },
                            h('div', { className: 'flex items-center space-x-2 min-w-0' },
                              h(Icon, { name: 'table', className: 'w-3.5 h-3.5 text-[var(--champagne)] shrink-0' }),
                              h('span', { className: 'font-mono text-xs font-semibold text-[var(--text-primary)] truncate' }, table.name),
                              h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)]' }, `(${table.columns.length} cols)`)
                            ),
                            h('div', { className: 'flex items-center space-x-2 shrink-0' },
                              h('span', { className: 'text-[10px] font-mono bg-[var(--bg-surface)] text-[var(--champagne-light,var(--champagne))] px-2 py-0.5 rounded border border-[var(--border-subtle)]' }, `${Number(table.row_count || 0).toLocaleString()} rows`),
                              h(Icon, { name: isExpanded ? 'chevronDown' : 'chevronRight', className: 'w-3.5 h-3.5 text-[var(--text-muted)]' })
                            )
                          ),
                          isExpanded && h('div', { className: 'border-t border-[var(--border-subtle)] bg-[var(--bg-surface)] overflow-x-auto' },
                            table.sample_rows?.length>0&&h('details',{className:'sample'},h('summary',null,'Preview '+table.sample_rows.length+' source rows'),h(DataTable,{columns:table.columns.map(c=>c.name),rows:table.sample_rows})),
                            h('table', { className: 'w-full text-left text-[11px] font-mono' },
                              h('thead', { className: 'gold-table-head uppercase tracking-wider' },
                                h('tr', null,
                                  h('th', { className: 'px-3 py-1.5 font-semibold text-[9px]' }, 'Column'),
                                  h('th', { className: 'px-3 py-1.5 font-semibold text-[9px]' }, 'Type'),
                                  h('th', { className: 'px-3 py-1.5 font-semibold text-[9px] text-right' }, 'Key')
                                )
                              ),
                              h('tbody', { className: 'divide-y divide-[var(--border-subtle)]' },
                                table.columns.map(col =>
                                  h('tr', { key: col.name, className: 'hover:bg-[var(--bg-surface-soft)] transition' },
                                    h('td', { className: 'px-3 py-1.5 text-[var(--text-primary)]' }, col.name),
                                    h('td', { className: 'px-3 py-1.5 text-[var(--text-muted)] text-[10px]' }, col.type),
                                    h('td', { className: 'px-3 py-1.5 text-right space-x-1' },
                                      col.is_primary_key && h('span', { className: 'badge-ps7 text-[9px] px-1.5 py-0.5 rounded' }, 'PK'),
                                      col.foreign_key && h('span', { className: 'badge-ps2 text-[9px] px-1.5 py-0.5 rounded' }, '→ '+col.foreign_key)
                                    )
                                  )
                                )
                              )
                            ),
                            table.sample_rows?.length > 0 && h('div', { className: 'p-2.5 border-t border-[var(--border-subtle)]' },
                              h('span', { className: 'text-[9px] font-mono text-[var(--champagne-light,var(--champagne))] uppercase font-semibold tracking-wider' }, 'SAMPLE ROW'),
                              h('pre', { className: 'mt-1 text-[10px] bg-[var(--bg-surface-soft)] p-2 rounded-lg text-[var(--text-secondary)] overflow-x-auto border border-[var(--border-subtle)] font-mono' },
                                JSON.stringify(table.sample_rows[0], null, 2)
                              )
                            )
                          )
                        );
                      })
                    )
              );
            })
        )
      ),

      // =======================================================================
      activeTab==='history'&&h('div',{className:'stack'},
        h('div',{className:'between'},h('h1',null,'Audit history'),!settingsData.public_demo&&h('button',{className:'outline-btn',onClick:async()=>{
          if(!confirm('Clear server audit history? Your saved conversations will remain on this device.'))return
          try{const res=await fetch('/api/history',{method:'DELETE'});if(!res.ok)throw Error();fetchHistory();showToast('Audit history cleared.')}catch{showToast('Unable to clear history.')}
        }},'Clear History')),
        settingsData.public_demo?'Server history is disabled in the public demo.':queryHistory?h(Activity,{logs:queryHistory,receipts}):'History unavailable.'),
      activeTab === 'hallucination' && h(HallucinationLabWorkspace, { changeDb:id=>switchChat(id,null,"hallucination"),
        activeDb,
        databases,
        showToast,
      }),

      SHOW_CLAIMS && activeTab === 'audit' && h(AuditAnswerWorkspace, {
        activeDb,
        databases: visibleDatabases,
        showToast,
      })

        )
      )
    ),
    toastMessage&&h('div',{className:'toast',role:'status'},toastMessage),
    help&&h(Modal,{title:'Using '+navItems[activeTab],close:()=>showHelp(false)},
      h('p',null,'Start with a sample question. Each conversation belongs to one database. Switching databases opens a new chat. Shift + Enter adds a line.'),
      h('p',null,'Use Refine question to edit a previous turn. For a supported ranking, type “top 3 instead” and check the preview. Other questions are independent.'),
      h('p',null,'Chat results are saved locally unless you select temporary mode. Local mode keeps up to 100 audit entries. Public demo history is disabled. Voice recognition may require network access.'),
      h('button',{className:'gold-btn',onClick:()=>{showHelp(false);startDemo()}},'Start offline guide')),
    isSettingsOpen && h(ConfigDialog,{close:()=>setIsSettingsOpen(false)},
      h('div', { className: 'luxury-card rounded-2xl max-w-md w-full p-6 space-y-5 max-h-[90vh] overflow-y-auto border border-[var(--border-medium)] shadow-2xl' },
        h('div', { className: 'flex items-center justify-between border-b border-[var(--border-subtle)] pb-4' },
          h('div', null,
            h('h3', { className: 'font-serif-luxury text-lg text-[var(--text-primary)]' }, 'CONFIGURATION'),
            h('p', { className: 'text-xs text-[var(--text-secondary)] mt-0.5' }, 'Engine settings, theme, verification tools')
          ),
          h('button', { 'aria-label':'Close settings',onClick: () => setIsSettingsOpen(false), className: 'text-[var(--text-muted)] hover:text-[var(--text-primary)] p-2 rounded-lg bg-[var(--bg-surface-soft)] text-lg leading-none' }, '✕')
        ),

        settingsData.public_demo ? h('p',null,'Public demo · Synthetic data and offline engine. Provider settings and uploads are available in the desktop app.') : h('form', {
          onSubmit: async (e) => {
            e.preventDefault();
            try {
              const r = await fetch(`${API_BASE}/api/settings`, {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ llm_provider: draft.llm_provider, gemini_api_key: draft.gemini_key_input || undefined, openai_api_key: draft.openai_key_input || undefined, model_name: draft.model_name })
              });
              if (!r.ok)throw Error('Unable to save settings.')
              showToast("Configuration saved."); fetchSettings(); setIsSettingsOpen(false);
            } catch (err) { showToast(`Error: ${err.message}`); }
          },
          className: 'space-y-4 text-xs'
        },

          h('div', null,
            h('label', { className: 'block text-[var(--text-muted)] font-mono uppercase tracking-wider mb-2 font-semibold text-[10px]' }, 'Theme'),
            h('div', { className: 'grid grid-cols-2 gap-2' },
              [{ v: 'dark', icon: 'moon', label: 'Dark' }, { v: 'light', icon: 'sun', label: 'Light' }].map(t =>
                h('button', { key: t.v, type: 'button', onClick: () => {if(t.v!==theme)toggleTheme()}, className: `p-2.5 rounded-xl border flex items-center justify-center space-x-2 text-xs font-semibold ${theme === t.v ? 'bg-[var(--champagne-dim)] border-[var(--champagne-border)] text-[var(--champagne)]' : 'bg-[var(--bg-surface-soft)] border-[var(--border-subtle)] text-[var(--text-secondary)]'}` },
                  h(Icon, { name: t.icon, className: 'w-3.5 h-3.5' }),
                  h('span', null, t.label)
                )
              )
            )
          ),

          h('div', null,
            h('label', { className: 'block text-[var(--text-muted)] font-mono uppercase tracking-wider mb-2 font-semibold text-[10px]' }, 'AI Engine'),
            h('select', { 'aria-label':'AI engine',value: draft.llm_provider, onChange: e => setDraft({ ...draft, llm_provider: e.target.value }), className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-[var(--text-primary)] outline-none focus:border-[var(--champagne)] font-medium' },
              h('option', { value: 'offline' }, 'Offline · local rules'),
              h('option', { value: 'gemini' }, 'Google Gemini API'),
              h('option', { value: 'openai' }, 'OpenAI API'),
              h('option', { value: 'ollama' }, 'Local Ollama')
            )
          ),

          draft.llm_provider === 'offline' && h('div', { className: 'p-3 rounded-xl bg-[var(--verified-bg)] border border-[var(--verified-border)] text-xs text-[var(--verified)] flex items-center space-x-2' },
            h(Icon, { name: 'shieldCheck', className: 'w-4 h-4 shrink-0' }),
            h('span', null, 'Typed queries use local rules. Browser speech may need internet.')
          ),

          draft.llm_provider === 'gemini' && h('div', null,
            h('label', { className: 'block text-[var(--text-muted)] font-mono uppercase tracking-wider mb-2 font-semibold text-[10px]' }, 'Gemini API Key'),
            h('input', { type: 'password','aria-label':'Gemini API key',placeholder: 'Gemini API key', value: draft.gemini_key_input, onChange: e => setDraft({ ...draft, gemini_key_input: e.target.value }), className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-[var(--text-primary)] outline-none focus:border-[var(--champagne)] font-mono' })
          ),

          draft.llm_provider === 'openai' && h('div', null,
            h('label', { className: 'block text-[var(--text-muted)] font-mono uppercase tracking-wider mb-2 font-semibold text-[10px]' }, 'OpenAI API Key'),
            h('input', { type: 'password','aria-label':'OpenAI API key',placeholder: 'OpenAI API key', value: draft.openai_key_input, onChange: e => setDraft({ ...draft, openai_key_input: e.target.value }), className: 'w-full bg-[var(--bg-surface-soft)] border border-[var(--border-subtle)] rounded-xl px-3 py-2 text-[var(--text-primary)] outline-none focus:border-[var(--champagne)] font-mono' })
          ),

          h('button', { type: 'submit', className: 'btn-champagne w-full py-2.5 rounded-xl font-bold' }, 'Save Configuration'),

        ),

        // CSV upload
        !settingsData.public_demo && h('div', { className: 'pt-4 border-t border-[var(--border-subtle)] space-y-3' },
          h('span', { className: 'text-[10px] font-mono text-[var(--text-muted)] uppercase block font-semibold' }, 'IMPORT CSV DATASET'),
          h('div', { className: 'border border-dashed border-[var(--border-medium)] rounded-xl p-5 text-center space-y-2 bg-[var(--bg-surface-soft)]' },
            h(Icon, { name: 'upload', className: 'w-6 h-6 text-[var(--champagne)] mx-auto' }),
            h('p', { className: 'text-xs text-[var(--text-primary)] font-medium' }, 'Upload any CSV file as a queryable table'),
            h('input', { type: 'file', accept: '.csv', onChange: handleCSVUpload, className: 'text-xs text-[var(--text-muted)] file:mr-2 file:py-1 file:px-3 file:rounded-lg file:border-0 file:text-xs file:bg-[var(--bg-surface)] file:text-[var(--champagne)] cursor-pointer' })
          ),
          uploadStatus && h('p', { className: 'text-xs bg-[var(--bg-surface-soft)] p-3 rounded-xl text-[var(--champagne)] font-mono' }, uploadStatus)
        )
      )
    )
  );
}

// Bootstrap
const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(h(App));
