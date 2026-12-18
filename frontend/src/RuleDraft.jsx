// Step 2: the AI's draft rule, which the admin reviews. Click a line to see its policy quote.
// Clear conditions are approved already; for each ambiguous one the admin picks a reading
// and approves it, and only then can matching run.

import { describeCondition, factLabel } from './describeCondition.js'
import { allConditions, updateCondition } from './ruleEdits.js'

// One line that expands to show where it came from, with optional buttons on the right.
function Item({ summary, quote, className = '', actions, below, children }) {
  return (
    <div className={`item ${className}`}>
      <details>
        <summary>{summary}</summary>
        <blockquote>“{quote}”</blockquote>
        {children}
      </details>
      {actions && <div className="actions">{actions}</div>}
      {below && <div className="below">{below}</div>}
    </div>
  )
}

// A key fact of the rule as a small tile: label on top, value below, quote on click.
function Meta({ label, value, quote }) {
  return (
    <div>
      <span className="meta-label">{label}</span>
      <Item summary={value} quote={quote} />
    </div>
  )
}

function Condition({ condition, onChange }) {
  if (!condition.ambiguous) {
    return <Item summary={describeCondition(condition)} quote={condition.quote} />
  }
  const approved = condition.manually_approved
  return (
    <Item
      className={approved ? 'approved' : 'warn'}
      quote={condition.quote}
      summary={
        <>
          <span className="badge warn">Ambiguous</span>
          {describeCondition(condition)}
        </>
      }
      below={
        <label>
          Reading:{' '}
          <select
            value={condition.fact}
            // A new reading needs its own approval.
            onChange={(event) => onChange({ fact: event.target.value, manually_approved: false })}
          >
            {condition.candidate_facts.map((fact) => (
              <option key={fact} value={fact}>
                {factLabel(fact)}
              </option>
            ))}
          </select>
        </label>
      }
      actions={
        <button
          className={approved ? 'small approved' : 'small'}
          onClick={() => onChange({ manually_approved: !approved })}
        >
          {approved ? '✓ Approved' : 'Approve'}
        </button>
      }
    >
      <p className="assumption">
        AI's reasoning: <em>{condition.assumption}</em>
      </p>
    </Item>
  )
}

// Blocks are ORed; the conditions inside one block are ANDed.
function Blocks({ title, part, rule, onRuleChange }) {
  return (
    <>
      <h3>{title}</h3>
      {rule[part].map((group, block) => (
        <div key={block}>
          {block > 0 && <p className="or">or</p>}
          {group.conditions.map((condition, index) => {
            const where = { part, block, index }
            return (
              <Condition
                key={`${block}-${index}-${condition.fact}`}
                condition={condition}
                onChange={(changes) => onRuleChange(updateCondition(rule, where, changes))}
              />
            )
          })}
        </div>
      ))}
    </>
  )
}

function runLabel(waiting, running) {
  if (running) return 'Running…'
  if (waiting > 0) return `Approve ${waiting} ambiguous condition(s) to run`
  return 'Run matching'
}

export default function RuleDraft({ rule, unmapped, source, onRuleChange, onRun, running }) {
  const waiting = allConditions(rule).filter((condition) => !condition.manually_approved).length
  const canRun = waiting === 0 && !running

  return (
    <section className="card">
      <h2 className="card-title">
        <span className="step">2</span> Review rules
        <span className="badge muted">{source === 'cached' ? 'cached' : 'live AI'}</span>
      </h2>

      <div className="meta">
        <Meta label="Effective" value={rule.effective_date} quote={rule.effective_date_quote} />
        <Meta label="Deadline" value={rule.deadline} quote={rule.deadline_quote} />
        <Meta label="Action" value={rule.action} quote={rule.action_quote} />
      </div>

      <Blocks
        title="Applies if (all in a group)"
        part="applies_if"
        rule={rule}
        onRuleChange={onRuleChange}
      />
      {rule.exceptions.length > 0 && (
        <Blocks title="Except" part="exceptions" rule={rule} onRuleChange={onRuleChange} />
      )}

      {unmapped.length > 0 && (
        <details className="unmapped">
          <summary>{unmapped.length} requirement(s) the rules can't check</summary>
          {unmapped.map((item, index) => (
            <Item key={index} summary={item.reason} quote={item.quote} />
          ))}
        </details>
      )}

      <div className="run">
        <button onClick={onRun} disabled={!canRun}>
          {runLabel(waiting, running)}
        </button>
      </div>
    </section>
  )
}
