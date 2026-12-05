import { useReviewHistory } from './api';
import { formatDateTime, formatResult, modeLabel } from './format';

/** Últimas decisiones: las propias para un revisor, todas para administración. */
export function HistoryScreen() {
  const history = useReviewHistory();

  if (history.isPending) return <p className="muted">Cargando historial…</p>;
  if (history.isError) {
    return (
      <div>
        <p className="error" role="alert">
          {history.error.message}
        </p>
        <button className="btn ghost small" type="button" onClick={() => void history.refetch()}>
          Reintentar
        </button>
      </div>
    );
  }
  if (history.data.items.length === 0) {
    return <p className="muted">Aún no hay decisiones registradas.</p>;
  }

  return (
    <table className="table">
      <caption className="h3">Historial de revisiones</caption>
      <thead>
        <tr>
          <th scope="col">Fecha</th>
          <th scope="col">Reto</th>
          <th scope="col">Jugador</th>
          <th scope="col">Declarado</th>
          <th scope="col">Decisión</th>
          <th scope="col">Revisor</th>
        </tr>
      </thead>
      <tbody>
        {history.data.items.map((item) => {
          const fmt = (value: number) => formatResult(value, item.metric_kind, item.unit_label);
          return (
            <tr key={item.attempt_id}>
              <td>{formatDateTime(item.reviewed_at)}</td>
              <td>
                {item.challenge_title} <span className="muted">· {modeLabel(item.mode)}</span>
              </td>
              <td>@{item.username}</td>
              <td className="num">{fmt(item.declared_value)}</td>
              <td>
                {item.validation_status === 'validated' ? (
                  <span className="ok">
                    Validado
                    {item.validated_value !== null && item.validated_value !== item.declared_value
                      ? ` · corregido a ${fmt(item.validated_value)}`
                      : ''}
                  </span>
                ) : (
                  <span className="ko">Rechazado · {item.rejection_reason}</span>
                )}
              </td>
              <td>{item.reviewer_username ? `@${item.reviewer_username}` : '—'}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
