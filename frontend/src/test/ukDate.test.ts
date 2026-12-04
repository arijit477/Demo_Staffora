import { describe, it, expect } from 'vitest';
import { londonInstant, shiftDay } from '@/utils/ukDate';

describe('London shift times', () => {
  it('converts summer and winter wall times independently of the browser timezone', () => {
    expect(londonInstant('2026-07-01T09:00')).toBe('2026-07-01T08:00:00.000Z');
    expect(londonInstant('2026-12-01T09:00')).toBe('2026-12-01T09:00:00.000Z');
    expect(shiftDay('2026-12-31', 1)).toBe('2027-01-01');
  });
  it('rejects skipped times and distinguishes repeated times', () => {
    expect(() => londonInstant('2026-03-29T01:30')).toThrow();
    expect(() => londonInstant('2026-10-25T01:30')).toThrow();
    expect(londonInstant('2026-10-25T01:30', undefined, 'BST')).toBe(
      '2026-10-25T00:30:00.000Z'
    );
    expect(londonInstant('2026-10-25T01:30', undefined, 'GMT')).toBe(
      '2026-10-25T01:30:00.000Z'
    );
  });
});
