export function normalizeSearchText(text: string) {
  return text
    .toLocaleLowerCase('vi')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replaceAll('đ', 'd');
}

export function matchSearchText(text: string, query: string) {
  const normalizedQuery = normalizeSearchText(query).trim();
  return normalizeSearchText(text).includes(normalizedQuery);
}
