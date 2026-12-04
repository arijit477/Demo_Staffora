const londonDate = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Europe/London',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});
export function londonDay(date: Date): string {
  return londonDate.format(date).split('/').reverse().join('-');
}
export function displayDate(value: string): string {
  return value.slice(0, 10).split('-').reverse().join('/');
}
export function shiftDay(value: string, days: number): string {
  const date = new Date(value + 'T12:00:00Z');
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}
export const londonTime = new Intl.DateTimeFormat('en-GB', {
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'Europe/London',
});

export function londonInput(value: string): string {
  const date = new Date(value);
  return londonDay(date) + 'T' + londonTime.format(date);
}

// UK civil time has either GMT or BST offset. Reject gaps and require an explicit
// choice for repeated times, unless editing an already resolved instant.
export function londonInstant(
  value: string,
  original?: string,
  repeatedHour?: string
): string {
  if (original && londonInput(original) === value) return original;
  const utc = Date.parse(value + ':00Z');
  if (!Number.isFinite(utc)) throw new Error('Enter a valid date and time.');
  const options = [utc - 3600000, utc]
    .map((ms) => new Date(ms).toISOString())
    .filter((iso) => londonInput(iso) === value);
  if (!options.length)
    throw new Error(
      'This time falls in the UK spring clock change. Choose another time.'
    );
  if (options.length > 1 && !repeatedHour)
    throw new Error('Choose BST or GMT for the repeated hour.');
  return options[options.length === 2 && repeatedHour === 'GMT' ? 1 : 0];
}
