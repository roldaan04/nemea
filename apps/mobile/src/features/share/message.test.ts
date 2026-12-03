import { APP_SCHEME } from '@/shared/brand';

import { resultShareMessage } from './message';

describe('resultShareMessage (R29)', () => {
  it('cuenta el resultado validado y enlaza al reto para que otro lo intente', () => {
    const message = resultShareMessage({
      username: 'javi',
      challengeId: 'c1',
      challengeTitle: 'Toques de balón',
      result: '217 toques',
    });

    expect(message).toBe(
      `@javi ha conseguido 217 toques en «Toques de balón». ¿Te atreves a superarlo? ` +
        `${APP_SCHEME}://challenges/c1`,
    );
  });
});
