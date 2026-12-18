// Turns any rule condition into a readable line, with no knowledge of specific facts:
// { fact: "status_held_on", op: "in", value: ["F-1 OPT"] } -> "status held on is one of F-1 OPT"

const OP_LABELS = {
  eq: 'is',
  ne: 'is not',
  gte: '≥',
  lte: '≤',
  in: 'is one of',
  exists: 'has a value',
}

export function factLabel(fact) {
  return fact.replaceAll('_', ' ')
}

function formatValue(value) {
  return Array.isArray(value) ? value.join(', ') : String(value)
}

function formatArgs(args) {
  const parts = Object.entries(args).map(([name, value]) => `${name}: ${formatValue(value)}`)
  return parts.length ? ` (${parts.join('; ')})` : ''
}

export function describeCondition({ fact, args, op, value }) {
  const subject = factLabel(fact) + formatArgs(args)
  return op === 'exists' ? `${subject} ${OP_LABELS.exists}` : `${subject} ${OP_LABELS[op]} ${formatValue(value)}`
}
