// Groups of conditions with the logic spelled out: "and" between the items of a group,
// "or" between groups. Used by the rule review and the per-person trace.

import { Fragment } from 'react'

export default function Groups({ groups, renderItem }) {
  return groups.map((items, group) => (
    <div key={group}>
      {group > 0 && <p className="or">or</p>}
      {items.map((item, index) => (
        <Fragment key={index}>
          {index > 0 && <p className="and">and</p>}
          {renderItem(item, group, index)}
        </Fragment>
      ))}
    </div>
  ))
}
