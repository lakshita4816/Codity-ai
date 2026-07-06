export const formatIST = (dateString) => {
  if (!dateString) return '-';
  // Ensure "Z" is appended if missing so it treats it as UTC from the backend
  let ds = dateString;
  if (!ds.endsWith('Z') && !ds.includes('+')) {
    ds += 'Z';
  }
  const date = new Date(ds);
  if (isNaN(date.getTime())) return dateString;
  
  return date.toLocaleString('en-IN', { 
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  }) + ' IST';
};
