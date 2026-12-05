import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { createQueryClient } from '@/shared/api/queryClient';

import {
  preferenceKeys,
  useNotificationPreferences,
  useUpdateNotificationPreferences,
} from './api';
import type { NotificationPreferences } from './types';

const mockGet = jest.fn();
const mockPut = jest.fn();

jest.mock('@/shared/api/client', () => ({
  ...jest.requireActual('@/shared/api/client'),
  api: () => ({ GET: mockGet, PUT: mockPut }),
}));

const ALL_ON: NotificationPreferences = {
  social: true,
  validations: true,
  reminders: true,
  ranking: true,
  achievements: true,
  quiet_hours: true,
};
const reply = (data: unknown, status = 200) => ({
  data: status < 400 ? data : undefined,
  error: status < 400 ? undefined : data,
  response: new Response(JSON.stringify(data), { status }),
});

let queryClient: QueryClient;
const wrapper = ({ children }: { children: ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
);

beforeEach(() => {
  mockGet.mockReset();
  mockPut.mockReset();
  queryClient = createQueryClient();
});
afterEach(() => queryClient.clear());

it('lee las preferencias', async () => {
  mockGet.mockResolvedValue(reply(ALL_ON));

  const { result } = await renderHook(() => useNotificationPreferences(), { wrapper });
  await waitFor(() => expect(result.current.isSuccess).toBe(true));

  expect(mockGet).toHaveBeenCalledWith('/me/notification-preferences');
  expect(result.current.data).toEqual(ALL_ON);
});

it('guarda de forma optimista y envía las preferencias completas', async () => {
  queryClient.setQueryData(preferenceKeys.all, ALL_ON);
  const body = { ...ALL_ON, social: false };
  let resolve: (value: unknown) => void = () => undefined;
  mockPut.mockReturnValue(new Promise((r) => (resolve = r)));

  const { result } = await renderHook(() => useUpdateNotificationPreferences(), { wrapper });
  await act(async () => result.current.mutate(body));

  await waitFor(() => expect(queryClient.getQueryData(preferenceKeys.all)).toEqual(body));
  expect(mockPut).toHaveBeenCalledWith('/me/notification-preferences', { body });
  await act(async () => resolve(reply(body)));
  await waitFor(() => expect(result.current.isSuccess).toBe(true));
});

it('vuelve atrás si no se puede guardar', async () => {
  queryClient.setQueryData(preferenceKeys.all, ALL_ON);
  mockPut.mockResolvedValue(reply({ code: 'internal_error', message: 'x' }, 500));

  const { result } = await renderHook(() => useUpdateNotificationPreferences(), { wrapper });
  await act(async () => result.current.mutate({ ...ALL_ON, quiet_hours: false }));

  await waitFor(() => expect(result.current.isError).toBe(true));
  expect(queryClient.getQueryData(preferenceKeys.all)).toEqual(ALL_ON);
});
