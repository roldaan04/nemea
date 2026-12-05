import { APP_NAME, APP_SCHEME } from '@/shared/brand';

import { appLink, formatCode, friendInviteMessage, groupInviteMessage, safeAppPath } from './links';

describe('appLink', () => {
  it('añade el esquema de la marca a una ruta de la app', () => {
    expect(appLink('/invite/ABCD2345')).toBe(`${APP_SCHEME}://invite/ABCD2345`);
    expect(appLink('join/XYZ')).toBe(`${APP_SCHEME}://join/XYZ`);
  });
});

describe('formatCode', () => {
  it('parte los códigos de 8 en dos bloques legibles', () => {
    expect(formatCode('ABCD2345')).toBe('ABCD-2345');
  });

  it('deja tal cual cualquier otra longitud', () => {
    expect(formatCode('ABC')).toBe('ABC');
  });
});

describe('mensajes de invitación (R29: enlace + código para WhatsApp)', () => {
  it('amigo: lleva la marca, el enlace y el código', () => {
    const message = friendInviteMessage('ABCD2345', '/invite/ABCD2345');

    expect(message).toContain(APP_NAME);
    expect(message).toContain(`${APP_SCHEME}://invite/ABCD2345`);
    expect(message).toContain('ABCD-2345');
  });

  it('grupo: lleva el nombre del grupo, el enlace y el código', () => {
    const message = groupInviteMessage('Los del barrio', 'WXYZ6789', '/join/WXYZ6789');

    expect(message).toContain('«Los del barrio»');
    expect(message).toContain(`${APP_SCHEME}://join/WXYZ6789`);
    expect(message).toContain('WXYZ-6789');
  });
});

describe('safeAppPath', () => {
  it.each([
    '/friends',
    '/friends?tab=requests',
    '/users/1',
    '/groups/2',
    '/ranking?tab=friends',
    '/challenges/3',
    '/challenges?tab=league',
    '/participations/4',
    '/profile',
    '/join/ABCD2345',
    '/invite/ABCD2345',
  ])('acepta la ruta propia %s', (path) => {
    expect(safeAppPath(path)).toBe(path);
  });

  it.each([
    ['URL externa', 'https://evil.example'],
    ['protocolo relativo', '//evil.example/friends'],
    ['ruta desconocida', '/admin'],
    ['sin barra inicial', 'friends'],
    ['no es texto', 42],
    ['nulo', null],
  ])('rechaza %s', (_, link) => {
    expect(safeAppPath(link)).toBeNull();
  });
});
