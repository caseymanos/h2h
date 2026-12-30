export interface Selection {
  a: number | null;
  b: number | null;
  d: string | null;
  year: string | null;
}

export function readSelection(hash: string): Selection {
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  const athlete = (key: string) => {
    const value = params.get(key);
    return value && /^[1-9]\d{0,8}$/.test(value) ? Number(value) : null;
  };
  const year = params.get('year');
  return {
    a: athlete('a'),
    b: athlete('b'),
    d: params.get('d') || null,
    year: year && /^\d{4}$/.test(year) ? year : null,
  };
}

export function selectionHash({ a, b, d, year }: Selection) {
  const params = new URLSearchParams();
  if (a) params.set('a', String(a));
  if (b) params.set('b', String(b));
  if (d) params.set('d', d);
  if (year) params.set('year', year);
  return params.toString();
}
