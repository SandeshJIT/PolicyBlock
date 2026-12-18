// Step 3: who the approved rule affects. Tiles filter the table; click a person to see
// their trace: each condition, their actual value, and whether it was met.

import { Fragment, useState } from 'react'

import { describeCondition } from './describeCondition.js'
import Groups from './Groups.jsx'
import Item from './Item.jsx'

const VERDICTS = [
  { key: 'affected', label: 'Affected' },
  { key: 'not_affected', label: 'Not affected' },
  { key: 'cant_tell', label: "Can't tell" },
]
const VERDICT_LABELS = Object.fromEntries(VERDICTS.map(({ key, label }) => [key, label]))
const RESULT_LABELS = { true: 'met', false: 'not met', unknown: 'unknown' }

// A trace line is a condition plus the person's actual value; "expected" is the rule's value.
const describeLine = (line) => describeCondition({ ...line, value: line.expected })

function formatActual(actual) {
  if (actual === 'unknown') return 'not recorded'
  if (actual === null) return 'none'
  if (typeof actual === 'number') return Number.isInteger(actual) ? actual : actual.toFixed(1)
  if (typeof actual === 'boolean') return actual ? 'yes' : 'no'
  return String(actual)
}

// The lines of one part ("applies_if" or "exceptions"), one list per group (groups are ORed).
function groupsOf(trace, part) {
  const groups = Object.groupBy(
    trace.filter((line) => line.part === part),
    (line) => line.group,
  )
  return Object.values(groups)
}

const allMet = (lines) => lines.every((line) => line.result === 'true')

function shortReason(finding) {
  if (finding.verdict === 'cant_tell') return `Missing data: ${finding.missing_fields.join(', ')}`
  if (finding.verdict === 'affected') return 'Meets the rule'
  // Not affected: either an applies-if group was met and an exception group too,
  // or no applies-if group was met (then name the first unmet condition of each group).
  if (groupsOf(finding.trace, 'applies_if').some(allMet)) {
    const exception = groupsOf(finding.trace, 'exceptions').find(allMet)
    return `Exception applies: ${exception.map(describeLine).join(' and ')}`
  }
  const unmet = groupsOf(finding.trace, 'applies_if').map(
    (lines) => lines.find((line) => line.result === 'false'),
  )
  return `Doesn't meet: ${unmet.map(describeLine).join(', or ')}`
}

const PARTS = [
  { part: 'applies_if', title: 'Applies if' },
  { part: 'exceptions', title: 'Except if' },
]

function TraceLine({ line }) {
  return (
    <Item
      quote={line.quote}
      summary={describeLine(line)}
      actions={
        <>
          <span className="trace-actual">{formatActual(line.actual)}</span>
          <span className={`badge result-${line.result}`}>{RESULT_LABELS[line.result]}</span>
        </>
      }
    />
  )
}

function Trace({ trace }) {
  return (
    <div className="trace">
      {PARTS.map(({ part, title }) => {
        const groups = groupsOf(trace, part)
        if (groups.length === 0) return null
        return (
          <Fragment key={part}>
            <h3>{title}</h3>
            <Groups groups={groups} renderItem={(line) => <TraceLine line={line} />} />
          </Fragment>
        )
      })}
    </div>
  )
}

export default function Results({ run }) {
  const [filter, setFilter] = useState('all')
  const [openPerson, setOpenPerson] = useState(null)
  const { counts, findings } = run.result
  const shown = filter === 'all' ? findings : findings.filter((f) => f.verdict === filter)

  const tiles = [{ key: 'all', label: 'Everyone', count: findings.length }].concat(
    VERDICTS.map((verdict) => ({ ...verdict, count: counts[verdict.key] })),
  )

  return (
    <section className="card">
      <h2 className="card-title">
        <span className="step">3</span> Results
      </h2>

      <div className="tiles">
        {tiles.map((tile) => (
          <button
            key={tile.key}
            className={`tile ${tile.key} ${filter === tile.key ? 'selected' : ''}`}
            onClick={() => setFilter(tile.key)}
          >
            <span className="tile-count">{tile.count}</span>
            {tile.label}
          </button>
        ))}
      </div>

      <table className="people">
        <thead>
          <tr>
            <th>Person</th>
            <th>Verdict</th>
            <th>Deadline</th>
            <th>Reason</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((finding) => {
            const open = openPerson === finding.person_id
            return (
              <Fragment key={finding.person_id}>
                <tr
                  className={open ? 'open' : ''}
                  onClick={() => setOpenPerson(open ? null : finding.person_id)}
                >
                  <td>
                    <span className="chevron">›</span>
                    <b>{finding.person_id}</b> {finding.name}
                  </td>
                  <td>
                    <span className={`badge verdict-${finding.verdict}`}>
                      {VERDICT_LABELS[finding.verdict]}
                    </span>
                  </td>
                  <td>{finding.verdict === 'affected' ? run.rule.deadline : '—'}</td>
                  <td className="reason">{shortReason(finding)}</td>
                </tr>
                {open && (
                  <tr className="trace-row">
                    <td colSpan={4}>
                      <Trace trace={finding.trace} />
                    </td>
                  </tr>
                )}
              </Fragment>
            )
          })}
        </tbody>
      </table>
    </section>
  )
}
