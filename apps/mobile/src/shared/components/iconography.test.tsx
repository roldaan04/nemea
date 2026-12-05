import { render, screen } from '@testing-library/react-native';

import { ICONS } from '@/shared/icons/registry';

import { AppIcon } from './AppIcon';
import { LeagueBadge } from './LeagueBadge';
import { RewardIcon } from './RewardIcon';
import { StatBadge } from './StatBadge';

describe('registro de iconos', () => {
  it.each(Object.entries(ICONS))('«%s» apunta a un icono de Phosphor', (_name, Glyph) => {
    expect(Glyph).toBeDefined();
  });
});

describe('AppIcon', () => {
  it('es decorativo por defecto: no aparece para el lector de pantalla', async () => {
    await render(<AppIcon name="coins" testID="icon" />);

    expect(screen.queryByRole('image')).toBeNull();
    expect(screen.getByTestId('icon', { includeHiddenElements: true })).toBeTruthy();
  });

  it('con etiqueta se anuncia como imagen', async () => {
    await render(<AppIcon name="locked" accessibilityLabel="Bloqueado" />);

    expect(screen.getByRole('image', { name: 'Bloqueado' })).toBeOnTheScreen();
  });

  it('con contenedor aplica el tinte del sistema', async () => {
    await render(<AppIcon name="diamond" container="diamonds" testID="icon" />);

    expect(screen.getByTestId('icon', { includeHiddenElements: true })).toHaveStyle({
      borderRadius: 999,
    });
  });
});

describe('RewardIcon', () => {
  it('sin asset propio usa el icono duotono de Phosphor', async () => {
    await render(<RewardIcon kind="trophy" accessibilityLabel="Trofeo" />);

    expect(screen.getByTestId('reward-icon-trophy')).toBeOnTheScreen();
    expect(screen.queryByTestId('reward-asset-trophy')).toBeNull();
  });

  it('con asset registrado muestra la imagen transparente', async () => {
    await render(<RewardIcon kind="trophy" accessibilityLabel="Trofeo" assets={{ trophy: 1 }} />);

    expect(screen.getByTestId('reward-asset-trophy')).toBeOnTheScreen();
    expect(screen.queryByTestId('reward-icon-trophy')).toBeNull();
  });
});

describe('StatBadge', () => {
  it('se lee como una sola frase con cifra y unidad', async () => {
    await render(<StatBadge icon="xp" tint="xp" value="1.240" label="XP" />);

    expect(screen.getByLabelText('1.240 XP')).toBeOnTheScreen();
  });

  it('admite una lectura explícita', async () => {
    await render(
      <StatBadge icon="coins" tint="coins" value="1.320" accessibilityLabel="1.320 monedas" />,
    );

    expect(screen.getByLabelText('1.320 monedas')).toBeOnTheScreen();
  });
});

describe('LeagueBadge', () => {
  it.each([
    ['league', 'Liga', 'Reto de Liga'],
    ['free', 'Libre', 'Reto Libre'],
    ['soloFree', 'Solo libre', 'Reto solo libre'],
  ] as const)(
    'modo %s: texto visible y lectura completa (nunca solo color)',
    async (mode, text, label) => {
      await render(<LeagueBadge mode={mode} />);

      expect(screen.getByText(text)).toBeOnTheScreen();
      expect(screen.getByLabelText(label)).toBeOnTheScreen();
    },
  );
});
