const currencyFormatter = new Intl.NumberFormat("tr-TR", {
  style: "currency",
  currency: "TRY",
  maximumFractionDigits: 2,
});

const compactNumberFormatter = new Intl.NumberFormat("tr-TR", {
  notation: "compact",
  maximumFractionDigits: 1,
});

function toFiniteNumber(value: number | string | null | undefined): number | null {
  if (value == null || value === "") {
    return null;
  }
  const numericValue = typeof value === "number" ? value : Number(value);
  return Number.isFinite(numericValue) ? numericValue : null;
}

export function formatCurrency(value: number | string | null | undefined, currency = "TL"): string {
  const numericValue = toFiniteNumber(value);
  if (numericValue == null) {
    return "-";
  }
  if (currency === "TL" || currency === "TRY") {
    return currencyFormatter.format(numericValue);
  }
  return `${new Intl.NumberFormat("tr-TR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(numericValue)} ${currency}`;
}

export function formatCompactNumber(value: number | string | null | undefined): string {
  const numericValue = toFiniteNumber(value);
  if (numericValue == null) {
    return "-";
  }
  return compactNumberFormatter.format(numericValue);
}

export function formatInteger(value: number | string | null | undefined): string {
  const numericValue = toFiniteNumber(value);
  if (numericValue == null) {
    return "-";
  }
  return new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 }).format(numericValue);
}

export function formatPercent(value: number | string | null | undefined, digits = 0): string {
  const numericValue = toFiniteNumber(value);
  if (numericValue == null) {
    return "-";
  }
  return `%${new Intl.NumberFormat("tr-TR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(numericValue)}`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "-";
  }
  return new Intl.DateTimeFormat("tr-TR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return "-";
  }
  return new Intl.DateTimeFormat("tr-TR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
