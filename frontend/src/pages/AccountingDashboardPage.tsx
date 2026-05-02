import { Fragment, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getAccountPlanSummary } from "../lib/api";
import { formatCurrency, formatDate, formatDateTime, formatInteger } from "../lib/format";
import type { AccountPlanSummary } from "../lib/types";

type AccountPlanItem = AccountPlanSummary["items"][number];
type AccountDocument = AccountPlanItem["documents"][number];
type NormalizedAccountDocument = Omit<AccountDocument, "grand_total" | "line_debit" | "line_credit"> & {
  grand_total: number;
  line_debit: number;
  line_credit: number;
};
type NormalizedAccountPlanItem = Omit<
  AccountPlanItem,
  "total_debit" | "total_credit" | "income_total" | "expense_total" | "net_balance" | "documents"
> & {
  total_debit: number;
  total_credit: number;
  income_total: number;
  expense_total: number;
  net_balance: number;
  documents: NormalizedAccountDocument[];
};
type AccountPlanRow = NormalizedAccountPlanItem & {
  children: NormalizedAccountPlanItem[];
  isGroup: boolean;
  level: number;
};

function amount(value: number | string | null | undefined): number {
  const numericValue = typeof value === "number" ? value : Number(value);
  return Number.isFinite(numericValue) ? numericValue : 0;
}

function normalizeDocument(document: AccountDocument): NormalizedAccountDocument {
  return {
    ...document,
    grand_total: amount(document.grand_total),
    line_debit: amount(document.line_debit),
    line_credit: amount(document.line_credit),
  };
}

function normalizeItem(item: AccountPlanItem): NormalizedAccountPlanItem {
  return {
    ...item,
    total_debit: amount(item.total_debit),
    total_credit: amount(item.total_credit),
    income_total: amount(item.income_total),
    expense_total: amount(item.expense_total),
    net_balance: amount(item.net_balance),
    document_count: amount(item.document_count),
    documents: item.documents.map(normalizeDocument),
  };
}

function normalBalanceLabel(value: string): string {
  return value === "credit" ? "Alacak" : "Borç";
}

function groupKeyFor(code: string): string | null {
  if (code.startsWith("120.")) {
    return "120";
  }
  if (code.startsWith("320.")) {
    return "320";
  }
  return null;
}

function uniqueDocuments(documents: NormalizedAccountDocument[]): NormalizedAccountDocument[] {
  const seen = new Set<string>();
  return documents.filter((document) => {
    const key = `${document.id}:${document.line_debit}:${document.line_credit}`;
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
}

function buildGroupedRows(items: AccountPlanItem[]): AccountPlanRow[] {
  const normalizedItems = items.map(normalizeItem);
  const itemByCode = new Map(normalizedItems.map((item) => [item.code, item]));
  const groupedChildren = new Map<string, NormalizedAccountPlanItem[]>();
  normalizedItems.forEach((item) => {
    const key = groupKeyFor(item.code);
    if (key) {
      groupedChildren.set(key, [...(groupedChildren.get(key) ?? []), item]);
    }
  });

  const consumed = new Set<string>();
  const rows: AccountPlanRow[] = [];

  normalizedItems.forEach((item) => {
    if (consumed.has(item.code)) {
      return;
    }
    const children = groupedChildren.get(item.code) ?? [];
    if (children.length) {
      children.forEach((child) => consumed.add(child.code));
      const aggregate = children.reduce(
        (accumulator, child) => ({
          total_debit: accumulator.total_debit + child.total_debit,
          total_credit: accumulator.total_credit + child.total_credit,
          income_total: accumulator.income_total + child.income_total,
          expense_total: accumulator.expense_total + child.expense_total,
          net_balance: accumulator.net_balance + child.net_balance,
          document_count: accumulator.document_count + child.document_count,
          documents: [...accumulator.documents, ...child.documents],
        }),
        {
          total_debit: item.total_debit,
          total_credit: item.total_credit,
          income_total: item.income_total,
          expense_total: item.expense_total,
          net_balance: item.net_balance,
          document_count: item.document_count,
          documents: [...item.documents],
        },
      );
      rows.push({
        ...item,
        total_debit: aggregate.total_debit,
        total_credit: aggregate.total_credit,
        income_total: aggregate.income_total,
        expense_total: aggregate.expense_total,
        net_balance: aggregate.net_balance,
        document_count: aggregate.document_count,
        documents: uniqueDocuments(aggregate.documents),
        children,
        isGroup: true,
        level: 0,
      });
      return;
    }

    if (groupKeyFor(item.code)) {
      return;
    }

    rows.push({ ...item, children: [], isGroup: false, level: 0 });
  });

  for (const [parentCode, children] of groupedChildren.entries()) {
    if (!itemByCode.has(parentCode)) {
      const firstChild = children[0];
      rows.push({
        ...firstChild,
        code: parentCode,
        name: parentCode === "120" ? "Alıcılar" : "Satıcılar",
        meaning:
          parentCode === "120"
            ? "Müşteri muavinlerinin toplandığı ana hesap. Satıra tıklayınca alt cari hesaplar görünür."
            : "Tedarikçi muavinlerinin toplandığı ana hesap. Satıra tıklayınca alt cari hesaplar görünür.",
        account_group: parentCode === "120" ? "Ticari Alacaklar" : "Ticari Borçlar",
        total_debit: children.reduce((sum, child) => sum + child.total_debit, 0),
        total_credit: children.reduce((sum, child) => sum + child.total_credit, 0),
        income_total: children.reduce((sum, child) => sum + child.income_total, 0),
        expense_total: children.reduce((sum, child) => sum + child.expense_total, 0),
        net_balance: children.reduce((sum, child) => sum + child.net_balance, 0),
        document_count: children.reduce((sum, child) => sum + child.document_count, 0),
        documents: uniqueDocuments(children.flatMap((child) => child.documents)),
        children,
        isGroup: true,
        level: 0,
      });
    }
  }

  return rows.sort((left, right) => left.code.localeCompare(right.code, "tr"));
}

export function AccountingDashboardPage() {
  const [draftStartDate, setDraftStartDate] = useState("");
  const [draftEndDate, setDraftEndDate] = useState("");
  const [dateBasis, setDateBasis] = useState("uploaded");
  const [appliedStartDate, setAppliedStartDate] = useState("");
  const [appliedEndDate, setAppliedEndDate] = useState("");
  const [expandedCodes, setExpandedCodes] = useState<Set<string>>(new Set(["120", "320"]));
  const [selectedCode, setSelectedCode] = useState<string | null>(null);

  const { data } = useQuery({
    queryKey: ["account-plan-summary", appliedStartDate, appliedEndDate, dateBasis],
    queryFn: () =>
      getAccountPlanSummary({
        start_date: appliedStartDate || undefined,
        end_date: appliedEndDate || undefined,
        date_basis: dateBasis,
      }),
  });

  const activeItems = useMemo(
    () =>
      data?.items.filter(
        (item) => item.document_count > 0 || amount(item.total_debit) > 0 || amount(item.total_credit) > 0,
      ) ?? [],
    [data],
  );
  const groupedRows = useMemo(() => buildGroupedRows(activeItems.length ? activeItems : data?.items ?? []), [activeItems, data]);

  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  const maxAmount = Math.max(...groupedRows.map((item) => Math.max(item.income_total, item.expense_total, 1)), 1);
  const usingDefaultRange = !appliedStartDate && !appliedEndDate;

  const toggleExpanded = (code: string) => {
    setExpandedCodes((current) => {
      const next = new Set(current);
      if (next.has(code)) {
        next.delete(code);
      } else {
        next.add(code);
      }
      return next;
    });
  };

  const toggleSelected = (code: string) => {
    setSelectedCode((current) => (current === code ? null : code));
  };

  const applyRange = () => {
    setAppliedStartDate(draftStartDate);
    setAppliedEndDate(draftEndDate);
  };

  const clearRange = () => {
    setDraftStartDate("");
    setDraftEndDate("");
    setAppliedStartDate("");
    setAppliedEndDate("");
  };

  const renderDetailRow = (item: AccountPlanRow | NormalizedAccountPlanItem, code: string, colSpan: number) => (
    <tr className="account-detail-row">
      <td colSpan={colSpan}>
        <div className="account-detail-panel">
          <div>
            <span className="detail-label">Hesap açıklaması</span>
            <p>{item.meaning}</p>
          </div>
          <div className="account-detail-grid">
            <div>
              <span className="detail-label">Kod</span>
              <strong>{code}</strong>
            </div>
            <div>
              <span className="detail-label">Borç</span>
              <strong>{formatCurrency(item.total_debit)}</strong>
            </div>
            <div>
              <span className="detail-label">Alacak</span>
              <strong>{formatCurrency(item.total_credit)}</strong>
            </div>
            <div>
              <span className="detail-label">Net bakiye</span>
              <strong>{formatCurrency(item.net_balance)}</strong>
            </div>
          </div>
          <div>
            <span className="detail-label">İlgili belgeler</span>
            {item.documents.length ? (
              <div className="account-document-list">
                {item.documents.map((document) => (
                  <Link key={`${code}-${document.id}-${document.line_debit}-${document.line_credit}`} to={`/documents/${document.id}`} className="account-document-card">
                    <div>
                      <strong>{document.document_number ?? `Belge #${document.id}`}</strong>
                      <p className="muted">
                        {document.counterparty_name ?? "Cari eşleşmesi yok"} · Belge: {formatDate(document.issue_date)} · Yükleme:{" "}
                        {formatDateTime(document.created_at)}
                      </p>
                    </div>
                    <div className="counterparty-card-meta">
                      <span>Borç {formatCurrency(document.line_debit)}</span>
                      <span>Alacak {formatCurrency(document.line_credit)}</span>
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="muted">Bu dönem için bu hesaba bağlı belge hareketi yok.</p>
            )}
          </div>
        </div>
      </td>
    </tr>
  );

  return (
    <div className="page-grid dashboard-grid">
      <section className="hero-card account-plan-hero">
        <div className="hero-copy">
          <p className="eyebrow">Hesap planı dashboard</p>
          <h2>Hesap kodlarının anlamı ve dönem hareketleri.</h2>
          <p className="muted">
            Ana hesapları tek satırda takip edin; 120 ve 320 gibi cari ana hesaplara tıklayıp alt muavin hesapları ve
            bağlı belgeleri açın.
          </p>
        </div>
        <div className="hero-spotlight">
          <span className="eyebrow">{usingDefaultRange ? "Varsayılan dönem" : "Seçili dönem"}</span>
          <strong>{data.period_label}</strong>
          <p className="muted">
            {data.date_basis_label} baz alınır. Tarih seçilmezse son 1 aylık dönem otomatik hesaplanır.
          </p>
        </div>
      </section>

      <section className="filter-shell account-plan-filter-shell">
        <label className="filter-card">
          <span>Başlangıç tarihi</span>
          <input
            type="date"
            value={draftStartDate}
            onChange={(event) => setDraftStartDate(event.target.value)}
          />
        </label>
        <label className="filter-card">
          <span>Bitiş tarihi</span>
          <input type="date" value={draftEndDate} onChange={(event) => setDraftEndDate(event.target.value)} />
        </label>
        <label className="filter-card">
          <span>Tarih kriteri</span>
          <select value={dateBasis} onChange={(event) => setDateBasis(event.target.value)}>
            <option value="uploaded">Yükleme tarihi</option>
            <option value="document">Belge/fiş tarihi</option>
          </select>
        </label>
        <div className="filter-card filter-action-card">
          <span>Dönem</span>
          <strong>
            {formatDate(data.start_date)} - {formatDate(data.end_date)}
          </strong>
          <div className="button-row">
            <button type="button" className="primary-button inline-button" onClick={applyRange}>
              Uygula
            </button>
            <button type="button" className="ghost-button inline-button" onClick={clearRange}>
              Son 1 ay
            </button>
          </div>
        </div>
      </section>

      <section className="metric-grid">
        <article className="metric-card income">
          <span className="metric-label">Hesap planı geliri</span>
          <strong>{formatCurrency(data.total_income)}</strong>
          <p className="muted">6 ile başlayan gelir hesaplarının alacak ağırlıklı net toplamı.</p>
        </article>
        <article className="metric-card expense">
          <span className="metric-label">Hesap planı gideri</span>
          <strong>{formatCurrency(data.total_expense)}</strong>
          <p className="muted">7 ile başlayan gider hesaplarının borç ağırlıklı net toplamı.</p>
        </article>
        <article className="metric-card highlight">
          <span className="metric-label">Net sonuç</span>
          <strong>{formatCurrency(data.net_result)}</strong>
          <p className="muted">Gelir hesapları eksi gider hesapları.</p>
        </article>
        <article className="metric-card neutral">
          <span className="metric-label">Hareketli hesap</span>
          <strong>
            {formatInteger(data.active_account_count)} / {formatInteger(data.account_count)}
          </strong>
          <p className="muted">Seçili dönemde borç, alacak veya belge hareketi olan hesaplar.</p>
        </article>
      </section>

      <section className="panel data-panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Hesap planı tablosu</p>
            <h3>Kod, anlam ve gelir/gider dağılımı</h3>
          </div>
          <div className="counterparty-card-meta">
            <span className="detail-label">Toplam borç / alacak</span>
            <strong>
              {formatCurrency(data.total_debit)} / {formatCurrency(data.total_credit)}
            </strong>
          </div>
        </div>
        <div className="table-shell account-plan-table-shell">
          <table>
            <thead>
              <tr>
                <th>Kod</th>
                <th>Hesap planı</th>
                <th>Anlamı</th>
                <th>Gelir</th>
                <th>Gider</th>
                <th>Borç</th>
                <th>Alacak</th>
                <th>Belge</th>
              </tr>
            </thead>
            <tbody>
              {groupedRows.map((item) => {
                const incomeWidth = item.income_total > 0 ? `${Math.max((item.income_total / maxAmount) * 100, 8)}%` : "0%";
                const expenseWidth =
                  item.expense_total > 0 ? `${Math.max((item.expense_total / maxAmount) * 100, 8)}%` : "0%";
                const isExpanded = expandedCodes.has(item.code);
                const isSelected = selectedCode === item.code;

                return (
                  <Fragment key={item.code}>
                    <tr
                      className={`account-plan-row ${item.isGroup ? "account-group-row" : ""} ${isSelected ? "selected" : ""}`}
                      onClick={() => toggleSelected(item.code)}
                    >
                      <td>
                        <button
                          type="button"
                          className="account-row-button"
                          onClick={(event) => {
                            event.stopPropagation();
                            if (item.isGroup) {
                              toggleExpanded(item.code);
                            } else {
                              toggleSelected(item.code);
                            }
                          }}
                        >
                          {item.isGroup ? (isExpanded ? "−" : "+") : "›"}
                        </button>
                        <strong>{item.code}</strong>
                      </td>
                      <td>
                        <strong>{item.name}</strong>
                        <p className="muted">
                          {item.account_group} · {normalBalanceLabel(item.normal_balance)}
                        </p>
                      </td>
                      <td className="account-meaning-cell">{item.meaning}</td>
                      <td>
                        <strong>{formatCurrency(item.income_total)}</strong>
                        <div className="mini-meter">
                          <div className="mini-meter-fill income-bar" style={{ width: incomeWidth }} />
                        </div>
                      </td>
                      <td>
                        <strong>{formatCurrency(item.expense_total)}</strong>
                        <div className="mini-meter">
                          <div className="mini-meter-fill expense-bar" style={{ width: expenseWidth }} />
                        </div>
                      </td>
                      <td>{formatCurrency(item.total_debit)}</td>
                      <td>{formatCurrency(item.total_credit)}</td>
                      <td>{formatInteger(item.document_count)}</td>
                    </tr>
                    {isSelected ? renderDetailRow(item, item.code, 8) : null}
                    {item.isGroup && isExpanded
                      ? item.children.map((child) => {
                          const childIncomeWidth =
                            child.income_total > 0 ? `${Math.max((child.income_total / maxAmount) * 100, 8)}%` : "0%";
                          const childExpenseWidth =
                            child.expense_total > 0 ? `${Math.max((child.expense_total / maxAmount) * 100, 8)}%` : "0%";
                          const childSelected = selectedCode === child.code;
                          return (
                            <Fragment key={child.code}>
                              <tr
                                className={`account-plan-row account-child-row ${childSelected ? "selected" : ""}`}
                                onClick={() => toggleSelected(child.code)}
                              >
                                <td>
                                  <span className="account-child-indent">↳</span>
                                  <strong>{child.code}</strong>
                                </td>
                                <td>
                                  <strong>{child.name}</strong>
                                  <p className="muted">
                                    {child.account_group} · {normalBalanceLabel(child.normal_balance)}
                                  </p>
                                </td>
                                <td className="account-meaning-cell">{child.meaning}</td>
                                <td>
                                  <strong>{formatCurrency(child.income_total)}</strong>
                                  <div className="mini-meter">
                                    <div className="mini-meter-fill income-bar" style={{ width: childIncomeWidth }} />
                                  </div>
                                </td>
                                <td>
                                  <strong>{formatCurrency(child.expense_total)}</strong>
                                  <div className="mini-meter">
                                    <div className="mini-meter-fill expense-bar" style={{ width: childExpenseWidth }} />
                                  </div>
                                </td>
                                <td>{formatCurrency(child.total_debit)}</td>
                                <td>{formatCurrency(child.total_credit)}</td>
                                <td>{formatInteger(child.document_count)}</td>
                              </tr>
                              {childSelected ? renderDetailRow(child, child.code, 8) : null}
                            </Fragment>
                          );
                        })
                      : null}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
