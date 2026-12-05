import type { components } from '@/api/schema';

export type StaffProfile = components['schemas']['StaffProfile'];
export type PendingAttempt = components['schemas']['PendingAttempt'];
export type ReviewQueue = components['schemas']['ReviewQueue'];
export type ReviewHistoryItem = components['schemas']['ReviewHistoryItem'];
export type ReviewResult = components['schemas']['ReviewResult'];
export type QueueFilters = { mode: 'league' | 'free' | null; challengeId: string | null };
