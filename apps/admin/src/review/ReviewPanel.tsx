import { useEffect, useRef, useState } from 'react';

import { formatDateTime, formatDuration, formatResult, modeLabel } from './format';
import { parseReviewValue, reviewInputValue } from './format';
import { REASON_MAX, REASON_MIN, REJECT_REASONS } from './rejectReasons';
import type { PendingAttempt } from './types';
import { safeVideoUrl } from './video';

export type ReviewPanelProps = {
  attempt: PendingAttempt;
  supabaseUrl: string;
  busy: boolean;
  error: string | null;
  onValidate: (value: number | null) => void;
  onReject: (reason: string) => void;
  /** El enlace firmado caducó o falló: pide una cola nueva. */
  onVideoError: () => void;
};

const isTyping = (target: EventTarget | null) =>
  target instanceof HTMLElement &&
  (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName));

/**
 * Revisión de un intento: vídeo, criterios del reto y decisión. El valor validado parte del
 * declarado; si el revisor lo corrige, se avisa (la API registra la corrección en la auditoría).
 * Atajos: `v` valida, `r` abre el rechazo (no se aplican mientras se escribe).
 */
export function ReviewPanel({
  attempt,
  supabaseUrl,
  busy,
  error,
  onValidate,
  onReject,
  onVideoError,
}: ReviewPanelProps) {
  const { metric_kind: metric, unit_label: unit } = attempt;
  const [valueInput, setValueInput] = useState(reviewInputValue(attempt.declared_value, metric));
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState('');
  const reasonRef = useRef<HTMLTextAreaElement>(null);

  const parsed = parseReviewValue(valueInput, metric);
  const corrected = parsed !== null && parsed !== attempt.declared_value;
  const reasonValid = reason.trim().length >= REASON_MIN && reason.trim().length <= REASON_MAX;
  const videoUrl = safeVideoUrl(attempt.video_url, supabaseUrl);

  const validate = () => {
    if (busy || parsed === null) return;
    onValidate(corrected ? parsed : null);
  };

  useEffect(() => {
    if (rejecting) reasonRef.current?.focus();
  }, [rejecting]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey || isTyping(event.target)) return;
      if (event.key === 'v') validate();
      if (event.key === 'r') {
        event.preventDefault();
        setRejecting(true);
      }
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  return (
    <section className="card review" aria-label={`Intento de @${attempt.username}`}>
      <header className="review-head">
        <div>
          <h2 className="h2">{attempt.challenge_title}</h2>
          <p className="muted">
            @{attempt.username} · intento {attempt.number} · {modeLabel(attempt.mode)} · enviado{' '}
            {formatDateTime(attempt.submitted_at)}
          </p>
        </div>
        <div className="declared">
          <span className="label muted">Declara</span>
          <span className="stat">{formatResult(attempt.declared_value, metric, unit)}</span>
        </div>
      </header>

      {videoUrl ? (
        <video
          key={videoUrl}
          className="video"
          src={videoUrl}
          controls
          preload="metadata"
          controlsList="nodownload noremoteplayback"
          disablePictureInPicture
          onContextMenu={(event) => event.preventDefault()}
          onError={onVideoError}
        />
      ) : (
        <p className="error" role="alert">
          El vídeo no está disponible o no viene del almacenamiento del proyecto. No lo valides.
        </p>
      )}

      <dl className="criteria">
        <div>
          <dt className="label muted">Qué cuenta</dt>
          <dd>{attempt.scoring ?? '—'}</dd>
        </div>
        <div>
          <dt className="label muted">Cómo debe grabarse</dt>
          <dd>{attempt.validation ?? '—'}</dd>
        </div>
        <div>
          <dt className="label muted">Mejor resultado</dt>
          <dd>{attempt.better === 'lower' ? 'Menor (tiempo)' : 'Mayor'}</dd>
        </div>
        <div>
          <dt className="label muted">Tiempo límite · duración del vídeo</dt>
          <dd>
            {attempt.time_limit_seconds ? `${attempt.time_limit_seconds} s` : 'Sin límite'} ·{' '}
            {formatDuration(attempt.video_duration_ms)}
          </dd>
        </div>
      </dl>

      <div className="decision">
        <label className="field">
          <span className="label">
            Resultado validado {metric === 'time' ? '(segundos)' : unit ? `(${unit})` : ''}
          </span>
          <input
            inputMode="decimal"
            value={valueInput}
            onChange={(event) => setValueInput(event.target.value)}
            aria-invalid={parsed === null}
          />
        </label>
        {parsed === null ? (
          <p className="error">Escribe un número válido.</p>
        ) : corrected ? (
          <p className="warning" role="status">
            Vas a corregir el resultado: {formatResult(attempt.declared_value, metric, unit)} →{' '}
            {formatResult(parsed, metric, unit)}.
          </p>
        ) : null}
        <div className="actions">
          <button
            className="btn primary"
            type="button"
            disabled={busy || parsed === null || !videoUrl}
            onClick={validate}
          >
            {corrected ? 'Validar con corrección (v)' : 'Validar (v)'}
          </button>
          <button
            className="btn danger"
            type="button"
            disabled={busy}
            onClick={() => setRejecting(true)}
          >
            Rechazar (r)
          </button>
        </div>
      </div>

      {rejecting ? (
        <form
          className="reject"
          onSubmit={(event) => {
            event.preventDefault();
            if (reasonValid && !busy) onReject(reason.trim());
          }}
        >
          <span className="label">Motivo (lo verá el jugador)</span>
          <div className="chips">
            {REJECT_REASONS.map((preset) => (
              <button
                key={preset}
                type="button"
                className={`chip${reason === preset ? ' active' : ''}`}
                onClick={() => setReason(preset)}
              >
                {preset}
              </button>
            ))}
          </div>
          <textarea
            ref={reasonRef}
            aria-label="Motivo del rechazo"
            value={reason}
            maxLength={REASON_MAX}
            rows={3}
            onChange={(event) => setReason(event.target.value)}
          />
          <span className="caption muted">
            {reason.trim().length}/{REASON_MAX}
          </span>
          <div className="actions">
            <button className="btn danger" type="submit" disabled={busy || !reasonValid}>
              Confirmar rechazo
            </button>
            <button className="btn ghost" type="button" onClick={() => setRejecting(false)}>
              Cancelar
            </button>
          </div>
        </form>
      ) : null}

      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
    </section>
  );
}
