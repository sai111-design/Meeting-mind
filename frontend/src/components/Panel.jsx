/**
 * Panel — section card with optional icon, title, count, and callout treatment.
 */

export default function Panel({
  icon,
  title,
  count,
  callout = false,
  className,
  children,
}) {
  const classes = ['panel'];
  if (callout) classes.push('callout');
  if (className) classes.push(className);
  return (
    <section className={classes.join(' ')}>
      <div className="panel-header">
        {icon ? <span className="panel-icon">{icon}</span> : null}
        <h2 className="panel-title">{title}</h2>
        {count != null ? <span className="panel-count">{count}</span> : null}
      </div>
      <div className="panel-body">{children}</div>
    </section>
  );
}
