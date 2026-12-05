import { useMemo, useState, type KeyboardEvent } from 'react';

import { config } from '@/config/env';

import { useRejectAttempt, useReviewQueue, useValidateAttempt } from './api';
import { formatDateTime, formatResult, modeLabel } from './format';
import { ReviewPanel } from './ReviewPanel';
import type { PendingAttempt, QueueFilters } from './types';

const MODES = [
  { key: null, label: 'Todos' },
  { key: 'league', label: 'Liga' },
  { key: 'free', label: 'Libre' },
] as const;

/** Retos presentes en la cola, para el filtro (la API no expone un catálogo de staff aparte). */
function challengeOptions(items: PendingAttempt[]) {
  const seen = new Map<string, string>();
  for (const item of items) seen.set(item.challenge_id, item.challenge_title);
  return [...seen].map(([id, title]) => ({ id, title }));
}

/**
 * Cola de intentos pendientes (más antiguos primero). Tras cada decisión se pasa al siguiente.
 * Atajos: `j`/`k` siguiente/anterior.
 */
export function QueueScreen() {
  const [filters, setFilters] = useState<QueueFilters>({ mode: null, challengeId: null });
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const queue = useReviewQueue(filters);
  const validate = useValidateAttempt();
  const reject = useRejectAttempt();
  const items = useMemo(() => queue.data?.items ?? [], [queue.data]);
  const [knownChallenges, setKnownChallenges] = useState<{ id: string; title: string }[]>([]);

  // Las opciones del filtro se acumulan: filtrar por un reto no hace desaparecer los demás.
  const options = useMemo(() => {
    const merged = new Map(knownChallenges.map((c) => [c.id, c.title]));
    for (const c of challengeOptions(items)) merged.set(c.id, c.title);
    return [...merged].map(([id, title]) => ({ id, title }));
  }, [items, knownChallenges]);
  if (options.length !== knownChallenges.length) setKnownChallenges(options);

  const index = Math.max(
    items.findIndex((item) => item.attempt_id === selectedId),
    0,
  );
  const selected = items[index] ?? null;
  const mutation = validate.isPending || reject.isPending;
  const mutationError = validate.error ?? reject.error;

  const goTo = (next: number) => {
    const target = items[Math.min(Math.max(next, 0), items.length - 1)];
    if (target) setSelectedId(target.attempt_id);
  };
  const afterDecision = () => {
    const next = items[index + 1] ?? items[index - 1] ?? null;
    setSelectedId(next?.attempt_id ?? null);
    validate.reset();
    reject.reset();
  };

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
      return;
    }
    if (event.key === 'j') goTo(index + 1);
    if (event.key === 'k') goTo(index - 1);
  };

  return (
    <div className="queue" onKeyDown={onKeyDown} tabIndex={-1}>
      <aside className="queue-list" aria-label="Intentos pendientes">
        <div className="filters">
          <div className="segmented" role="group" aria-label="Modo">
            {MODES.map((mode) => (
              <button
                key={mode.label}
                type="button"
                className={`segment${filters.mode === mode.key ? ' active' : ''}`}
                aria-pressed={filters.mode === mode.key}
                onClick={() => setFilters((current) => ({ ...current, mode: mode.key }))}
              >
                {mode.label}
              </button>
            ))}
          </div>
          <select
            aria-label="Reto"
            value={filters.challengeId ?? ''}
            onChange={(event) =>
              setFilters((current) => ({ ...current, challengeId: event.target.value || null }))
            }
          >
            <option value="">Todos los retos</option>
            {options.map((option) => (
              <option key={option.id} value={option.id}>
                {option.title}
              </option>
            ))}
          </select>
          {queue.data ? (
            <p className="label muted" role="status">
              {queue.data.total_pending === 1
                ? '1 pendiente'
                : `${queue.data.total_pending} pendientes`}
              {queue.data.total_pending > items.length ? ` (se muestran ${items.length})` : ''}
            </p>
          ) : null}
        </div>

        {queue.isPending ? <p className="muted">Cargando cola…</p> : null}
        {queue.isError ? (
          <div>
            <p className="error" role="alert">
              {queue.error.message}
            </p>
            <button className="btn ghost small" type="button" onClick={() => void queue.refetch()}>
              Reintentar
            </button>
          </div>
        ) : null}
        {queue.data && items.length === 0 ? (
          <p className="muted">No hay intentos pendientes. Buen trabajo.</p>
        ) : null}
        <ol className="items">
          {items.map((item) => (
            <li key={item.attempt_id}>
              <button
                type="button"
                className={`item${item.attempt_id === selected?.attempt_id ? ' active' : ''}`}
                aria-current={item.attempt_id === selected?.attempt_id}
                onClick={() => setSelectedId(item.attempt_id)}
              >
                <span className="body-strong">{item.challenge_title}</span>
                <span className="label muted">
                  @{item.username} · {modeLabel(item.mode)} ·{' '}
                  {formatResult(item.declared_value, item.metric_kind, item.unit_label)}
                </span>
                <span className="caption muted">{formatDateTime(item.submitted_at)}</span>
              </button>
            </li>
          ))}
        </ol>
      </aside>

      {selected ? (
        <ReviewPanel
          key={selected.attempt_id}
          attempt={selected}
          supabaseUrl={config().supabaseUrl}
          busy={mutation}
          error={mutationError?.message ?? null}
          onValidate={(value) =>
            validate.mutate({ attemptId: selected.attempt_id, value }, { onSuccess: afterDecision })
          }
          onReject={(reason) =>
            reject.mutate({ attemptId: selected.attempt_id, reason }, { onSuccess: afterDecision })
          }
          onVideoError={() => void queue.refetch()}
        />
      ) : null}
    </div>
  );
}
