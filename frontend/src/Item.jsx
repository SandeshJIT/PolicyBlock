// One line that expands to show where it came from, with optional buttons on the right.
export default function Item({ summary, quote, className = '', actions, below, children }) {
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
