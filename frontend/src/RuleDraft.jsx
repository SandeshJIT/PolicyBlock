// The AI's draft rule as short lines. Click a line to see the policy quote it came from.

import { describeCondition, factLabel } from './describeCondition.js'

// One line that expands to show where it came from.
function Item({ summary, quote, warn, children }) {
  return (
    <details className={warn ? 'item warn' : 'item'}>
      <summary>{summary}</summary>
      <blockquote>“{quote}”</blockquote>
      {children}
    </details>
  )
}

function Condition({ condition }) {
  const others = condition.candidate_facts.filter((fact) => fact !== condition.fact).map(factLabel)
  return (
    <Item
      warn={condition.ambiguous}
      quote={condition.quote}
      summary={
        <>
          {condition.ambiguous && <span className="badge warn">Ambiguous</span>}
          {describeCondition(condition)}
        </>
      }
    >
      {condition.ambiguous && (
        <p className="assumption">
          Could also mean: {others.join(', ')}. <em>{condition.assumption}</em>
        </p>
      )}
    </Item>
  )
}

// Blocks are ORed; the conditions inside one block are ANDed.
function Blocks({ title, blocks }) {
  return (
    <>
      <h3>{title}</h3>
      {blocks.map((block, index) => (
        <div key={index}>
          {index > 0 && <p className="or">or</p>}
          {block.conditions.map((condition, i) => (
            <Condition key={i} condition={condition} />
          ))}
        </div>
      ))}
    </>
  )
}

export default function RuleDraft({ draft }) {
  const { rule, unmapped, source } = draft
  return (
    <section className="card">
      <h2>
        2. Draft rules <span className="badge">{source === 'cached' ? 'cached' : 'live AI'}</span>
      </h2>

      <Item summary={<><b>Effective</b> {rule.effective_date}</>} quote={rule.effective_date_quote} />
      <Item summary={<><b>Deadline</b> {rule.deadline}</>} quote={rule.deadline_quote} />
      <Item summary={<><b>Action</b> {rule.action}</>} quote={rule.action_quote} />

      <Blocks title="Applies if (all in a group)" blocks={rule.applies_if} />
      {rule.exceptions.length > 0 && <Blocks title="Except" blocks={rule.exceptions} />}

      {unmapped.length > 0 && (
        <details className="unmapped">
          <summary>{unmapped.length} requirement(s) the rules can't check</summary>
          {unmapped.map((item, index) => (
            <Item key={index} summary={item.reason} quote={item.quote} />
          ))}
        </details>
      )}
    </section>
  )
}
