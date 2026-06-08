import { Trash2 } from 'lucide-react';
import type { NetworkAction } from '../types/network';
import { formatDate } from '../utils/formatting';

export function OperationLog({ actions, onClear }: { actions: NetworkAction[]; onClear: () => void }) {
  return (
    <section className="operation-log">
      <header>
        <strong>Last Operation Log</strong>
        <span>Manual actions only</span>
        <button className="button secondary small" onClick={onClear} disabled={actions.length === 0}>
          <Trash2 size={15} />
          Clear
        </button>
      </header>
      <div className="log-list">
        {actions.length === 0 ? <p>No network actions have been run.</p> : null}
        {actions.slice(0, 8).map((action) => (
          <article key={action.id}>
            <b>{action.action_type.replace(/_/g, ' ')}</b>
            <span>{action.summary || action.status}</span>
            <time>{formatDate(action.started_at)}</time>
          </article>
        ))}
      </div>
    </section>
  );
}
