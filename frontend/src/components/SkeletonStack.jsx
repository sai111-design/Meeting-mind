/**
 * SkeletonStack — shimmering placeholder rows for loading panels.
 */

const ROW_WIDTHS = ['100%', '100%', '60%', '85%', '70%'];

export default function SkeletonStack({ rows = 3 }) {
  return (
    <div className="skeleton-stack">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="skeleton row"
          style={{ width: ROW_WIDTHS[i % ROW_WIDTHS.length] }}
        />
      ))}
    </div>
  );
}
