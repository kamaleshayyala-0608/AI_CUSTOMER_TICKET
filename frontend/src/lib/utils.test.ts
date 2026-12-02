import { describe, it, expect } from 'vitest';
import { cn } from '@/lib/utils';

describe('cn utility', () => {
  it('merges classes', () => {
    expect(cn('a', 'b')).toBe('a b');
  });
  it('omits falsy values', () => {
    expect(cn('a', false, null, undefined, 'c')).toBe('a c');
  });
});
