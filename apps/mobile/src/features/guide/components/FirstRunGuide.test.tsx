import { fireEvent, render, screen } from '@testing-library/react-native';

import { FirstRunGuide } from './FirstRunGuide';

describe('FirstRunGuide', () => {
  it('tres pasos, un CTA a la Liga y la guía completa', async () => {
    const props = { onStart: jest.fn(), onOpenGuide: jest.fn(), onDismiss: jest.fn() };
    await render(<FirstRunGuide leagueSlots={3} {...props} />);
    expect(screen.getByText(/tienes 3.retos de Liga/)).toBeOnTheScreen();
    fireEvent.press(screen.getByText('Elige tu primer reto de Liga'));
    fireEvent.press(screen.getByText('Ver la guía completa'));
    fireEvent.press(screen.getByText('Saltar'));
    expect(props.onStart).toHaveBeenCalled();
    expect(props.onOpenGuide).toHaveBeenCalled();
    expect(props.onDismiss).toHaveBeenCalled();
  });
});
