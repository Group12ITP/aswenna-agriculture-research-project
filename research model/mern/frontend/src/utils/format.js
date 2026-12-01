export function fmtRs(num, decimals = 2) {
  if (num === null || num === undefined || isNaN(num)) return 'Rs. 0.00';
  return (
    'Rs. ' +
    Number(num).toLocaleString('en-US', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })
  );
}

export function fmtKg(num, decimals = 1) {
  if (num === null || num === undefined || isNaN(num)) return '0 kg';
  return (
    Number(num).toLocaleString('en-US', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }) + ' kg'
  );
}

export function fmtNum(num, decimals = 0) {
  if (num === null || num === undefined || isNaN(num)) return '0';
  return Number(num).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}
