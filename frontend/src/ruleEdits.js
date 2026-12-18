// The admin's edits to a draft rule. Each function returns a new rule and leaves the old one as is,
// which is what React state needs. A condition is found by where it sits:
// { part: "applies_if" | "exceptions", block: group index, index: condition index in the group }.

export function allConditions(rule) {
  return [...rule.applies_if, ...rule.exceptions].flatMap((block) => block.conditions)
}

export function updateCondition(rule, { part, block, index }, changes) {
  const blocks = rule[part].map((group, groupIndex) =>
    groupIndex !== block
      ? group
      : {
          ...group,
          conditions: group.conditions.map((condition, i) =>
            i === index ? { ...condition, ...changes } : condition,
          ),
        },
  )
  return { ...rule, [part]: blocks }
}

// Ambiguous conditions are skipped: the admin must pick a reading and approve each one.
export function approveAllClear(rule) {
  const approve = (blocks) =>
    blocks.map((group) => ({
      ...group,
      conditions: group.conditions.map((condition) =>
        condition.ambiguous ? condition : { ...condition, manually_approved: true },
      ),
    }))
  return { ...rule, applies_if: approve(rule.applies_if), exceptions: approve(rule.exceptions) }
}
